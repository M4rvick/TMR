import os
import cv2
import numpy as np
from ultralytics import YOLO

class DetectorCarriles:
    """
    Segmentación de carriles + detección de crosswalk (clase 2).
    Devuelve error lateral, centroides y estado del crosswalk.
    """
    OFFSET_CARRIL = 100

    def __init__(self, modelo_path=None):
        if modelo_path is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            modelo_path = os.path.join(base_dir, "line_network", "runs", "segment", "runs", "lane", "v80", "v80", "weights", "best_openvino_model")
        print(f"[INFO] Cargando modelo de Carriles/Crosswalk desde: {modelo_path}")
        self.model = YOLO(modelo_path)
        self._ultimo_error_valido = 0.0
        self._ultima_side = None

    def _centroide_inferior(self, m_bin, fraccion=0.35):
        h = m_bin.shape[0]
        corte = int(h * (1 - fraccion))
        m_inf = m_bin.copy()
        m_inf[:corte, :] = 0
        momentos = cv2.moments(m_inf)
        if momentos["m00"] > 0:
            return int(momentos["m10"] / momentos["m00"]), int(momentos["m01"] / momentos["m00"])
        return 0, 0

    def _centroide_valido(self, cx, w, margen=60):
        return margen < cx < (w - margen)

    def procesar(self, frame):
        h, w = frame.shape[:2]
        results = self.model(frame, device="intel:NPU", verbose=False)[0]

        mascaras, lineas_validas = [], []
        crosswalk_info = {"detected": False, "cy": 0, "conf": 0}

        #  Detectar crosswalk (clase 2) desde boxes
        if results.boxes is not None:
            for box in results.boxes:
                cls_id = int(box.cls[0])
                conf = float(box.conf[0])
                if cls_id == 2 and conf > 0.45:
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    crosswalk_info = {"detected": True, "cy": (y1 + y2) // 2, "conf": conf}
                    break

        # Procesar máscaras de carriles (clases 0 y 1)
        if results.masks is not None:
            for xy_points, cls, conf in zip(results.masks.xy, results.boxes.cls, results.boxes.conf):
                if conf < 0.4 or int(cls) == 2:  # Saltar crosswalk aquí
                    continue
                clase = int(cls)
                m_bin = np.zeros((h, w), dtype=np.uint8)
                if len(xy_points) > 0:
                    cv2.fillPoly(m_bin, [np.array(xy_points, dtype=np.int32)], 1)

                cx, cy = self._centroide_inferior(m_bin, fraccion=0.35)
                if cx <= 0 or not self._centroide_valido(cx, w, margen=60):
                    mascaras.append({"m_bin": m_bin, "color": (80, 80, 80), "cx": 0, "cy": 0, "clase": clase, "lado": "?"})
                    continue
                lineas_validas.append({"cx": cx, "cy": cy, "clase": clase, "m_bin": m_bin})

        # Clasificación Izq/Der
        lineas_validas.sort(key=lambda l: l["cx"])
        left_cx = right_cx = None

        if len(lineas_validas) >= 2:
            left_cx, right_cx = lineas_validas[0]["cx"], lineas_validas[-1]["cx"]
            self._ultima_side = None
        elif len(lineas_validas) == 1:
            cx = lineas_validas[0]["cx"]
            if self._ultima_side == "izq": left_cx = cx
            elif self._ultima_side == "der": right_cx = cx
            else:
                if cx < w // 2: left_cx, self._ultima_side = cx, "izq"
                else: right_cx, self._ultima_side = cx, "der"

        for l in lineas_validas:
            if l["cx"] == left_cx: l.update({"lado": "Solida Izq", "color": (100, 100, 255)})
            elif l["cx"] == right_cx: l.update({"lado": "Solida Der", "color": (0, 255, 100)})
            else: l.update({"lado": "Extra", "color": (80, 80, 80)})
            mascaras.append({**l})

        # 4️⃣ Cálculo de error
        lateral_error = centro_carril = 0.0
        if left_cx and right_cx:
            centro_carril = (left_cx + right_cx) // 2
            lateral_error = (centro_carril - w // 2) / (w / 2)
            self._ultimo_error_valido = lateral_error; self._ultima_side = None
        elif left_cx:
            centro_carril = left_cx + self.OFFSET_CARRIL
            lateral_error = (centro_carril - w // 2) / (w / 2)
            self._ultimo_error_valido = lateral_error; self._ultima_side = "izq"
        elif right_cx:
            centro_carril = right_cx - self.OFFSET_CARRIL
            lateral_error = (centro_carril - w // 2) / (w / 2)
            self._ultimo_error_valido = lateral_error; self._ultima_side = "der"
        else:
            lateral_error = self._ultimo_error_valido

        return {
            "mascaras": mascaras, "left_cx": left_cx, "right_cx": right_cx,
            "centro_carril": centro_carril, "lateral_error": np.clip(lateral_error, -1.0, 1.0),
            "crosswalk": crosswalk_info
        }

    def dibujar_debug(self, frame, estado):
        f = frame.copy()
        h, w = f.shape[:2]
        for m in estado["mascaras"]:
            overlay = f.copy()
            overlay[m["m_bin"] > 0] = m["color"]
            cv2.addWeighted(overlay, 0.4, f, 0.6, 0, f)
            if m["cx"] > 0:
                cv2.circle(f, (m["cx"], m["cy"]), 8, m["color"], -1)
                cv2.putText(f, m["lado"], (m["cx"]-40, m["cy"]-12), cv2.FONT_HERSHEY_SIMPLEX, 0.5, m["color"], 2)

        if estado["centro_carril"]:
            color = (0, 0, 255) if estado["left_cx"] and estado["right_cx"] else (0, 165, 255)
            cv2.circle(f, (estado["centro_carril"], h-40), 10, color, -1)
        cv2.line(f, (w//2, 0), (w//2, h), (255, 255, 0), 1)

        # Dibujar crosswalk si está cercano
        if estado["crosswalk"]["detected"]:
            cy = estado["crosswalk"]["cy"]
            cv2.line(f, (0, cy), (w, cy), (0, 0, 255), 2)
            cv2.putText(f, "CROSSWALK", (w-150, cy-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        err = estado["lateral_error"]
        col_err = (0, 255, 0) if abs(err) < 0.2 else (0, 165, 255) if abs(err) < 0.5 else (0, 0, 255)
        cv2.putText(f, f"Error: {err:+.3f}", (10, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.8, col_err, 2)
        return f