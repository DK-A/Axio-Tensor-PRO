import cv2
import numpy as np
import time

screen_path = r"C:\Users\Asus\Videos\Screen Recordings\vconnectt.mp4"
cam_path    = r"F:\HACKATHONS\Vconnect\cam_v.mp4"
out_path    = r"F:\HACKATHONS\Vconnect\Axio_Tensor_PRO_Hardware_Demo.mp4"

cap_screen = cv2.VideoCapture(screen_path)
cap_cam    = cv2.VideoCapture(cam_path)

fps = 30.0
# Standard 1080p canvas: 1920 x 1080
canvas_w = 1920
canvas_h = 1080

# Video writer with mp4v codec
fourcc = cv2.VideoWriter_fourcc(*'mp4v')
out = cv2.VideoWriter(out_path, fourcc, fps, (canvas_w, canvas_h))

# PiP Camera dimensions
pip_w = 460
pip_h = 460
# Position in bottom-right with margin
margin_right  = 30
margin_bottom = 30
pip_x = canvas_w - pip_w - margin_right
pip_y = canvas_h - pip_h - margin_bottom

frame_count = 0
total_frames = 1800 # ~60 seconds

print(f"Compositing video to {out_path}...")
start_time = time.time()

while True:
    ret_screen, frame_screen = cap_screen.read()
    ret_cam, frame_cam       = cap_cam.read()
    
    if not ret_screen or not ret_cam or frame_count >= total_frames:
        break
        
    # 1. Base Canvas - deep dark navy tech background
    canvas = np.zeros((canvas_h, canvas_w, 3), dtype=np.uint8)
    canvas[:] = (18, 16, 22) # BGR
    
    # 2. Resize and center screen recording (1906x1016 -> fit nicely into canvas)
    # We will resize screen recording to fit 1920 x 1024, leaving top banner area
    screen_resized = cv2.resize(frame_screen, (1920, 1024))
    canvas[56:1080, 0:1920] = screen_resized
    
    # 3. Top Professional Header Bar
    # Header bar background
    cv2.rectangle(canvas, (0, 0), (canvas_w, 56), (28, 24, 34), -1)
    cv2.line(canvas, (0, 56), (canvas_w, 56), (80, 160, 240), 2)
    
    # Title & Subtitle
    cv2.putText(canvas, "AXIO-TENSOR PRO | Hardware-in-the-Loop Real-Time Verification", (24, 36), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.78, (255, 255, 255), 2, cv2.LINE_AA)
    
    # Status badges on top right
    cv2.rectangle(canvas, (canvas_w - 530, 12), (canvas_w - 380, 44), (40, 110, 45), -1)
    cv2.putText(canvas, "[PASS] BIT-EXACT", (canvas_w - 520, 34), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1, cv2.LINE_AA)
                
    cv2.rectangle(canvas, (canvas_w - 365, 12), (canvas_w - 180, 44), (160, 80, 20), -1)
    cv2.putText(canvas, "SPARTAN-7 FPGA", (canvas_w - 355, 34), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1, cv2.LINE_AA)

    cv2.rectangle(canvas, (canvas_w - 165, 12), (canvas_w - 20, 44), (20, 60, 150), -1)
    cv2.putText(canvas, "2 MBAUD UART", (canvas_w - 155, 34), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.50, (255, 255, 255), 1, cv2.LINE_AA)
                
    # 4. PiP Camera (Physical Hardware View) with styled container card
    # Card outer border & shadow/backdrop
    card_x1 = pip_x - 8
    card_y1 = pip_y - 34
    card_x2 = pip_x + pip_w + 8
    card_y2 = pip_y + pip_h + 8
    
    cv2.rectangle(canvas, (card_x1, card_y1), (card_x2, card_y2), (32, 28, 40), -1)
    cv2.rectangle(canvas, (card_x1, card_y1), (card_x2, card_y2), (80, 160, 240), 2)
    
    # Title badge above camera feed
    cv2.putText(canvas, "LIVE HARDWARE TESTBENCH (Arty S7)", (pip_x, pip_y - 12), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (80, 200, 255), 2, cv2.LINE_AA)
                
    # Resize camera frame and paste
    cam_resized = cv2.resize(frame_cam, (pip_w, pip_h))
    canvas[pip_y:pip_y+pip_h, pip_x:pip_x+pip_w] = cam_resized
    
    # 5. Bottom Overlay Badge inside camera feed for context
    cv2.rectangle(canvas, (pip_x + 8, pip_y + pip_h - 32), (pip_x + pip_w - 8, pip_y + pip_h - 8), (0, 0, 0), -1)
    cv2.putText(canvas, "Active Compute: 110 ns | K+2N-1 Cycles", (pip_x + 16, pip_y + pip_h - 14), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 255, 200), 1, cv2.LINE_AA)
                
    out.write(canvas)
    frame_count += 1
    if frame_count % 300 == 0:
        print(f"Processed {frame_count}/{total_frames} frames ({frame_count/30:.1f}s)...")

cap_screen.release()
cap_cam.release()
out.release()

elapsed = time.time() - start_time
print(f"[SUCCESS] Video composite complete in {elapsed:.2f}s!")
print(f"Output saved at: {out_path}")
