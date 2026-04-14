# demo_lanes.py
import os
import cv2
import numpy as np
from ultralytics import YOLO

# Obtener directorio actual del script y apuntar a la carpeta vecina line_network
base_dir = os.path.dirname(os.path.abspath(__file__))
line_network_dir = os.path.abspath(os.path.join(base_dir, "..", "line_network"))

model_path = os.path.join(line_network_dir, r"runs\segment\runs\lane\v752\weights\best_int8_openvino_model")    
model = YOLO(model_path)

video_path = os.path.join(line_network_dir, "pista4.mp4")
cap = cv2.VideoCapture(video_path)

if not cap.isOpened():
    print(f"Error: No se pudo abrir el video en la ruta {video_path}")
    exit()

while True:
    ret, frame = cap.read()
    if not ret:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        ret, frame = cap.read()
        if not ret:
            print("Error al leer el video, finalizando...")
            break

    frame = cv2.resize(frame, (640, 480))
    h, w = frame.shape[:2]

    #results = model(frame, verbose=False)[0]
    results = model(frame, device="intel:NPU", verbose=False)[0]
    debug = frame.copy()

    candidatos_izq = []
    candidatos_der = []

    if results.masks is not None:
        for mask_data, cls, conf in zip(results.masks.data,
                                        results.boxes.cls,
                                        results.boxes.conf):
            if conf < 0.4:
                continue

            clase = int(cls)
            m = mask_data.cpu().numpy()
            m = cv2.resize(m, (w, h))
            m_bin = (m > 0.5).astype(np.uint8)

            color = (100, 100, 255) if clase == 0 else (0, 255, 100)
            overlay = debug.copy()
            overlay[m_bin > 0] = color
            cv2.addWeighted(overlay, 0.4, debug, 0.6, 0, debug)

            momentos = cv2.moments(m_bin)
            if momentos["m00"] == 0:
                continue

            cx = int(momentos["m10"] / momentos["m00"])
            cy = int(momentos["m01"] / momentos["m00"])
            nombre = "punteada" if clase == 0 else "solida"
            cv2.circle(debug, (cx, cy), 8, color, -1)
            cv2.putText(debug, nombre, (cx - 30, cy - 12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

            # Clasificar por posicion no por tipo de linea
            if cx < w // 2:
                candidatos_izq.append(cx)
            else:
                candidatos_der.append(cx)

    # Linea más cercana al centro de cada lado
    left_cx  = max(candidatos_izq) if candidatos_izq else None
    right_cx = min(candidatos_der) if candidatos_der else None

    # Error lateral
    lateral_error = 0.0
    if left_cx and right_cx:
        centro_carril = (left_cx + right_cx) // 2
        lateral_error = (centro_carril - w // 2) / (w / 2)
        cv2.circle(debug, (centro_carril, h - 40), 10, (0, 0, 255), -1)
        cv2.line(debug, (left_cx,  h - 40),
                        (right_cx, h - 40), (255, 100, 0), 2)
    elif left_cx:
        lateral_error = -0.5
    elif right_cx:
        lateral_error =  0.5

    color_err = (0, 255, 0) if abs(lateral_error) < 0.2 else \
                (0, 165, 255) if abs(lateral_error) < 0.5 else (0, 0, 255)
    cv2.line(debug, (w//2, 0), (w//2, h), (255, 255, 0), 1)
    cv2.putText(debug, f"Error: {lateral_error:+.3f}", (10, 35),
                cv2.FONT_HERSHEY_SIMPLEX, 0.9, color_err, 2)

    cv2.imshow("Lane Detection", debug)
    if cv2.waitKey(30) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()