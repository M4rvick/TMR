# trial_lanes.py
import os
import cv2
import numpy as np
from ultralytics import YOLO

class DetectorCarriles:
    """
    Módulo de segmentación de carriles.
    Recibe fotogramas, ejecuta YOLOv8-seg y devuelve las líneas, el error lateral 
    y cuenta con una función para dibujarlos sobre el frame.
    """
    def __init__(self, modelo_path=None):
        if modelo_path is None:
            # Si no se provee ruta, autodescubrir usando la estructura del proyecto
            base_dir = os.path.dirname(os.path.abspath(__file__))
            line_network_dir = os.path.abspath(os.path.join(base_dir, "..", "line_network"))
            modelo_path = os.path.join(line_network_dir, r"runs\segment\runs\lane\v80\v80\weights\best_int8_openvino_model")
            
        print(f"[INFO] Cargando modelo de Carriles desde: {modelo_path}")
        self.model = YOLO(modelo_path)

    def procesar(self, frame):
        """
        Analiza un frame y devuelve la información calculada sobre las líneas de la pista.
        Devuelve un diccionario con las mascaras base y los cálculos de error lateral.
        """
        h, w = frame.shape[:2]
        
        # Inferencia con OpenVINO NPU
        results = self.model(frame, device="intel:NPU", verbose=False)[0]
        
        candidatos_izq = []
        candidatos_der = []
        mascaras = []

        if results.masks is not None:
            for xy_points, cls, conf in zip(results.masks.xy,
                                            results.boxes.cls,
                                            results.boxes.conf):
                if conf < 0.4:
                    continue

                clase = int(cls)
                
                # Crear máscara vacía del tamaño exacto del frame
                m_bin = np.zeros((h, w), dtype=np.uint8)
                
                if len(xy_points) > 0:
                    # Llenar el polígono escalado correctamente
                    poligono = np.array(xy_points, dtype=np.int32)
                    cv2.fillPoly(m_bin, [poligono], 1)
                
                color = (100, 100, 255) if clase == 0 else (0, 255, 100)
                
                # Cálculos de centroides geométricos (Momentos de imagen)
                momentos = cv2.moments(m_bin)
                cx, cy = 0, 0
                if momentos["m00"] > 0:
                    cx = int(momentos["m10"] / momentos["m00"])
                    cy = int(momentos["m01"] / momentos["m00"])
                    
                    # Clasificar por posición
                    if cx < w // 2:
                        candidatos_izq.append(cx)
                    else:
                        candidatos_der.append(cx)
                
                # Guardamos los datos puros para que 'dibujar_debug' no tenga que re-calcular
                mascaras.append({
                    "m_bin": m_bin,
                    "color": color,
                    "cx": cx,
                    "cy": cy,
                    "clase": clase
                })

        # Evaluación analítica de los puntos más cercanos al centro
        left_cx  = max(candidatos_izq) if candidatos_izq else None
        right_cx = min(candidatos_der) if candidatos_der else None

        lateral_error = 0.0
        centro_carril = None
        
        if left_cx and right_cx:
            centro_carril = (left_cx + right_cx) // 2
            lateral_error = (centro_carril - w // 2) / (w / 2)
        elif left_cx:
            lateral_error = -0.5
        elif right_cx:
            lateral_error =  0.5

        return {
            "mascaras": mascaras,
            "left_cx": left_cx,
            "right_cx": right_cx,
            "centro_carril": centro_carril,
            "lateral_error": lateral_error
        }

    def dibujar_debug(self, frame, estado_carriles):
        """
        Recibe el frame crudo, dibuja encima la información de segmentación y error lateral,
        y devuelve el frame modificado listo para `imshow`.
        """
        frame_anotado = frame.copy()
        h, w = frame_anotado.shape[:2]

        # 1. Dibujar polígonos de máscaras y sus centros
        for m_info in estado_carriles["mascaras"]:
            m_bin = m_info["m_bin"]
            color = m_info["color"]
            cx, cy = m_info["cx"], m_info["cy"]
            clase = m_info["clase"]
            
            # Aplicar overlay semitransparente ("Efecto vidrio")
            overlay = frame_anotado.copy()
            overlay[m_bin > 0] = color
            cv2.addWeighted(overlay, 0.4, frame_anotado, 0.6, 0, frame_anotado)
            
            # Trazador
            if cx > 0 and cy > 0:
                cv2.circle(frame_anotado, (cx, cy), 8, color, -1)
                nombre = "Punteada" if clase == 0 else "Solida"
                cv2.putText(frame_anotado, nombre, (cx - 30, cy - 12),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        # 2. Trazar líneas de corrección HUD
        left_cx = estado_carriles["left_cx"]
        right_cx = estado_carriles["right_cx"]
        centro_carril = estado_carriles["centro_carril"]
        lateral_error = estado_carriles["lateral_error"]
        
        if left_cx and right_cx and centro_carril:
            cv2.circle(frame_anotado, (centro_carril, h - 40), 10, (0, 0, 255), -1)
            cv2.line(frame_anotado, (left_cx,  h - 40), (right_cx, h - 40), (255, 100, 0), 2)
            
        color_err = (0, 255, 0) if abs(lateral_error) < 0.2 else \
                    (0, 165, 255) if abs(lateral_error) < 0.5 else (0, 0, 255)
        
        # Línea central ideal del robot (Target point)
        cv2.line(frame_anotado, (w//2, 0), (w//2, h), (255, 255, 0), 1)
        
        cv2.putText(frame_anotado, f"Error Curva: {lateral_error:+.3f}", (10, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, color_err, 2)
                    
        return frame_anotado