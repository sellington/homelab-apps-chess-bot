import cv2
import numpy as np
import requests
import chess
import time
import logging
import threading
import os
import json
from flask import Flask, Response, jsonify, render_template, request

# Config
RPI_STREAM_URL = "http://10.1.1.203:8080/stream"
RPI_AGENT_URL = "http://10.1.1.203:5000/api"
LOG_LEVEL = logging.INFO
CALIBRATION_FILE = "calibration.json"

# Logging
logging.basicConfig(level=LOG_LEVEL)
logger = logging.getLogger("chess-bot")

app = Flask(__name__)

# Global State
latest_frame = None
board_state = chess.Board()
vision_state = {
    "found": False,
    "corners": [],
    "calibrated": False
}
calibration_matrix = None

def load_calibration():
    global calibration_matrix, vision_state
    if os.path.exists(CALIBRATION_FILE):
        try:
            with open(CALIBRATION_FILE, 'r') as f:
                data = json.load(f)
                pts_src = np.array(data['points'], dtype=float)
                # Destination points: 640x640 square
                size = 640
                pts_dst = np.array([
                    [0, 0],       # TL
                    [size, 0],    # TR
                    [size, size], # BR
                    [0, size]     # BL
                ], dtype=float)
                calibration_matrix = cv2.getPerspectiveTransform(pts_src, pts_dst)
                vision_state['calibrated'] = True
                logger.info("Loaded calibration matrix.")
        except Exception as e:
            logger.error(f"Failed to load calibration: {e}")

load_calibration()

def process_frame(frame):
    global vision_state, calibration_matrix
    
    # If calibrated, show the warped board
    if calibration_matrix is not None:
         # Warping
         warped = cv2.warpPerspective(frame, calibration_matrix, (640, 640))
         vision_state["found"] = True # Assume valid if calibrated manually for now
         return warped

    # Otherwise just return original
    return frame

def get_video_stream():
    global latest_frame
    cap = cv2.VideoCapture(RPI_STREAM_URL)
    logger.info(f"Connecting to video stream: {RPI_STREAM_URL}")
    
    while True:
        ret, frame = cap.read()
        if ret:
            # Keep the raw frame for the video feed endpoint (so user sees raw to click on)
            # BUT we also want to process it. 
            # Actually, for the /video_feed used in calibration, we MUST send RAW frame.
            # For the robot logic, we need processed frame.
            # Let's store raw frame in latest_frame, and have a separate 'processed' access if needed.
            latest_frame = frame
        else:
            logger.warning("Failed to read frame from stream. Reconnecting...")
            cap.release()
            time.sleep(2)
            cap = cv2.VideoCapture(RPI_STREAM_URL)
        time.sleep(0.05) # 20 FPS

def robot_health_check():
    try:
        resp = requests.get(f"{RPI_AGENT_URL}/../health", timeout=2) 
        return resp.json()
    except Exception as e:
        logger.error(f"Robot health check failed: {e}")
        return {"status": "error", "error": str(e)}

@app.route('/')
def index():
    return render_template('calibration.html')

@app.route('/status')
def status():
    robot_status = robot_health_check()
    return jsonify({
        "brain": "online",
        "robot": robot_status,
        "vision": vision_state,
        "fen": board_state.fen()
    })

@app.route('/api/calibrate', methods=['POST'])
def calibrate():
    data = request.json
    points = data.get('points')
    if not points or len(points) != 4:
        return jsonify({"success": False, "error": "Invalid points"}), 400
    
    try:
        with open(CALIBRATION_FILE, 'w') as f:
            json.dump({"points": points}, f)
        
        # Reload immediately
        load_calibration()
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/snapshot')
def snapshot():
    if latest_frame is not None:
        ret, buffer = cv2.imencode('.jpg', latest_frame)
        return Response(buffer.tobytes(), mimetype='image/jpeg')
    return jsonify({"error": "No frame available"}), 503

@app.route('/video_feed')
def video_feed():
    def generate():
        while True:
            if latest_frame is not None:
                # Always send RAW frame to the web UI so they can calibrate
                ret, buffer = cv2.imencode('.jpg', latest_frame)
                frame = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            time.sleep(0.1)
    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    # Start Video Thread
    t = threading.Thread(target=get_video_stream, daemon=True)
    t.start()
    
    # Start Web Server
    port = int(os.getenv('NOMAD_PORT_http', 5000))
    app.run(host='0.0.0.0', port=port)
