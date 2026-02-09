import cv2
import numpy as np
import sys

STREAM_URL = "http://10.1.1.203:8080/stream"

def test_vision_scan():
    print(f"Connecting to {STREAM_URL}...")
    cap = cv2.VideoCapture(STREAM_URL)
    ret, frame = cap.read()
    cap.release()
    
    if not ret:
        print("Failed to capture frame")
        return

    print(f"Captured frame: {frame.shape}")
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Brute force scan for ANY grid
    # We look for (rows, cols)
    found_any = False
    
    # Try somewhat large grids first, then smaller
    for rows in range(9, 2, -1):
        for cols in range(9, 2, -1):
            pattern = (rows, cols)
            # Fast check first
            ret, corners = cv2.findChessboardCorners(gray, pattern, cv2.CALIB_CB_FAST_CHECK)
            
            if ret:
                print(f"SUCCESS! Found grid size: {pattern}")
                found_any = True
                
                # Refine
                criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
                corners2 = cv2.cornerSubPix(gray, corners, (11,11), (-1,-1), criteria)
                
                # Draw
                debug_img = frame.copy()
                cv2.drawChessboardCorners(debug_img, pattern, corners2, ret)
                filename = f"debug_found_{rows}x{cols}.jpg"
                cv2.imwrite(filename, debug_img)
                print(f"Saved debug image to {filename}")
                
                # If we found a large-ish grid, we might stop, but let's see what else we find
                # heavily occluded boards might only show 3x3
                if rows > 5 and cols > 5:
                    print("Found a substantial grid, stopping scan.")
                    sys.exit(0)
    
    if not found_any:
        print("Scanned all sizes from 9x9 down to 3x3. Nothing found.")
        print("Possibilities: Lighting, Focus, Extreme Occlusion, or Not a chessboard.")

if __name__ == "__main__":
    test_vision_scan()
