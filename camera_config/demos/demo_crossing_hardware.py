from ultralytics import YOLO
import cv2
import time

# Cargar modelo OpenVINO INT8
model = YOLO("runs/detect/tmr_cruces/weights/best_int8_openvino_model/")

cap = cv2.VideoCapture(0)  # webcam o ruta de video

fps_anterior = time.time()

while True:
    ret, frame = cap.read()
    if not ret:
        break

    # Inferencia en NPU
    results = model(frame, device="intel:NPU", verbose=False, conf=0.45)[0]

    # FPS real
    ahora = time.time()
    fps = 1.0 / (ahora - fps_anterior)
    fps_anterior = ahora

    for box in results.boxes:
        conf = float(box.conf[0])
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        cv2.rectangle(frame, (x1,y1), (x2,y2), (0,255,255), 2)
        cv2.putText(frame, f"Cruce {conf:.0%}",
                    (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX,
                    0.8, (0,255,255), 2)

    # Mostrar FPS y dispositivo
    cv2.putText(frame, f"NPU | {fps:.1f} FPS",
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                0.8, (0,255,0), 2)

    cv2.imshow("Cruces TMR - NPU", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()