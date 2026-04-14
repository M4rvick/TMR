from ultralytics import YOLO
import cv2

model = YOLO("runs/detect/tmr_cruces/weights/best.pt")

cap = cv2.VideoCapture(0)  

while True:
    ret, frame = cap.read()
    if not ret:
        break

    results = model(frame, verbose=False, conf=0.45)[0]

    for box in results.boxes:
        conf = float(box.conf[0])
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        cv2.rectangle(frame, (x1,y1), (x2,y2), (0,255,255), 2)
        cv2.putText(frame, f"Cruce {conf:.0%}",
                    (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX,
                    0.8, (0,255,255), 2)

    cv2.imshow("Cruces TMR", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()