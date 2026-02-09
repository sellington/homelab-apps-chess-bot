import cv2
import numpy as np
import urllib.request

STREAM_URL = "http://10.1.1.203:8080/stream"

def test_vision():
    print(f"Connecting to {STREAM_URL}...")
    cap = cv2.VideoCapture(STREAM_URL)
    ret, frame = cap.read()
    cap.release()
    
    if not ret:
        print("Failed to capture frame")
        return

    print(f"Captured frame: {frame.shape}")
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Test combinations
    patterns = [(7,7), (6,6), (8,8), (9,6)] # 7x7 is standard for 8x8 squares
    flags = [
        0,
        cv2.CALIB_CB_ADAPTIVE_THRESH,
        cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE,
        cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_FAST_CHECK + cv2.CALIB_CB_NORMALIZE_IMAGE
    ]

    for pat in patterns:
        for flag in flags:
            print(f"Testing pattern {pat} with flags {flag}...", end="")
            ret, corners = cv2.findChessboardCorners(gray, pat, flags=flag)
            print(f" Found: {ret}")
            if ret:
                print(f"SUCCESS! Pattern {pat} detected with flags {flag}")
                # Save debug image
                debug_img = frame.copy()
                cv2.drawChessboardCorners(debug_img, pat, corners, ret)
                cv2.imwrite(f"debug_success_{pat}_{flag}.jpg", debug_img)
                return

    print("All standard attempts failed.")

if __name__ == "__main__":
    test_vision()
