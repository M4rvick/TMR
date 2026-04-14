import cv2
import os

os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "protocol_whitelist;file,rtp,udp"

print("[PC] Esperando que la Pi dispare el video UDP...")

cap = cv2.VideoCapture("udp://@0.0.0.0:5000", cv2.CAP_FFMPEG)

while True:
    ret, frame = cap.read()
    if not ret: continue
    
    cv2.imshow("Vision Cybertruck (UDP)", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'): break

cap.release()
cv2.destroyAllWindows()