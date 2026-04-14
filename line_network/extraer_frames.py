# extraer_frames.py
import cv2
import os

VIDEO_PATH = "pista4.mp4"
OUTPUT_DIR = "dataset/images"
CADA_N_FRAMES = 15   # toma 1 frame cada 15 (ajusta según duración del video)

os.makedirs(OUTPUT_DIR, exist_ok=True)
cap = cv2.VideoCapture(VIDEO_PATH)
frame_num = 0
guardados = 200

while True:
    ret, frame = cap.read()
    if not ret:
        break
    if frame_num % CADA_N_FRAMES == 0:
        path = f"{OUTPUT_DIR}/frame_{guardados:04d}.jpg"
        cv2.imwrite(path, frame)
        guardados += 1
    frame_num += 1

cap.release()
print(f"Guardados {guardados} frames en {OUTPUT_DIR}/")