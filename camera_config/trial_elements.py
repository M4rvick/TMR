# detector_yolo.py
import os
import cv2
from ultralytics import YOLO

class DetectorObjetos:
    """
    Módulo de percepción neuronal.
    Recibe fotogramas, ejecuta YOLOv8 y devuelve las posiciones de los objetos.
    """
    def __init__(self, modelo_path=None):
        if modelo_path is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            # Ahora usamos el modelo Small que exportamos
            modelo_path = os.path.join(base_dir, "..", "yolov8s_openvino_model")
            
        print(f"[INFO] Cargando modelo YOLO desde: {modelo_path}")
        self.model = YOLO(modelo_path)
        
        # Diccionario de clases que nos interesan buscar
        #0:  ("Person",  (0, 255, 0)), 
        self.clases_interes = {      
            2:  ("Auto",    (255, 165, 0)),  
            11: ("Stop",    (0, 0, 255)),    
        }
        
        # Umbral de confianza mínimo para dar por válido un objeto
        # Reducido a 0.45 porque NPU a veces disminuye ligeramente el "score" reportado
        self.umbral_confianza = 0.45

    def procesar(self, frame, device="intel:NPU"):
        """
        Analiza un frame y devuelve una lista de objetos detectados.
        Formato de salida: 
        [{'clase': 'Stop', 'cx': 150, 'cy': 200, 'box': (x1, y1, x2, y2), 'conf': 0.85}, ...]
        """
        # verbose=False evita que YOLO llene la terminal de texto en cada frame
        resultados = self.model(frame, device=device, verbose=False)[0]
        
        objetos_detectados = []

        for box in resultados.boxes:
            cls_id = int(box.cls[0])
            conf   = float(box.conf[0])

            # Solo guardamos el objeto si es de nuestro interés y supera la confianza
            if cls_id in self.clases_interes and conf > self.umbral_confianza:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                nombre_clase, color = self.clases_interes[cls_id]
                
                # Calcular el centroide geométrico (Útil para la navegación del vehículo)
                cx = (x1 + x2) // 2
                cy = (y1 + y2) // 2
                
                # Empaquetamos la información del objeto
                objeto = {
                    "clase": nombre_clase,
                    "cx": cx,
                    "cy": cy,
                    "box": (x1, y1, x2, y2),
                    "conf": conf,
                    "color": color
                }
                objetos_detectados.append(objeto)

        return objetos_detectados

    
    def dibujar_debug(self, frame, detecciones):
        """
        Método opcional de apoyo. Recibe el frame y la lista de detecciones
        y dibuja las cajas sobre la imagen para que el humano pueda ver qué pasa.
        Devuelve el frame modificado.
        """
        frame_anotado = frame.copy()
        
        for det in detecciones:
            x1, y1, x2, y2 = det["box"]
            cx, cy = det["cx"], det["cy"]
            color = det["color"]
            label = f"{det['clase']} {det['conf']:.2f}"
            texto_pos = f"X:{cx} Y:{cy}"
            
            # Cajas y punto central
            cv2.rectangle(frame_anotado, (x1, y1), (x2, y2), color, 2)
            cv2.circle(frame_anotado, (cx, cy), 5, color, -1)
            
            # Etiquetas
            cv2.putText(frame_anotado, f"{label} {texto_pos}", (x1, max(y1 - 10, 20)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
        return frame_anotado