import cv2
import os
import threading
import time
import numpy as np
from ultralytics import YOLO

# Eliminar la latencia del video de la cámara UDP
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "fflags;nobuffer|analyzeduration;1|probesize;32"

base_dir = os.path.dirname(os.path.abspath(__file__))

# ══════════════════════════════════════════════════════════
# 1. INICIALIZACIÓN DE MODELOS
# ══════════════════════════════════════════════════════════
print("[INFO] Cargando modelos...")

# Modelo 1: Objetos (Personas, Autos, Stop)
model_objetos = YOLO(os.path.join(base_dir, "../yolov8s.pt")) 
CLASES_INTERES = {
    0:  ("Person",        (0, 255, 0)),    
    2:  ("Auto",          (255, 165, 0)),  
    11: ("Stop",          (0, 0, 255)),    
}

# Modelo 2: Carriles (Líneas)
path_carriles = os.path.join(base_dir, "../line_network/runs/segment/runs/lane/v752/weights/best_int8_openvino_model")
model_carriles = YOLO(path_carriles)

# Modelo 3: Cruces Peatonales
path_cruces = os.path.join(base_dir, "../runs/detect/tmr_cruces/weights/best_int8_openvino_model/")
model_cruces = YOLO(path_cruces)

print("[INFO] Modelos listos.")


# ══════════════════════════════════════════════════════════
# 2. RECEPCIÓN UDP (Raspberry Pi a tiempo real)
# ══════════════════════════════════════════════════════════
class ReceptorVideoUDP:
    def __init__(self, src):
        self.src = src
        self.cap = cv2.VideoCapture(self.src, cv2.CAP_FFMPEG)
        self.ret, self.frame = self.cap.read()
        self.detenido = False
        self.conectado = self.cap.isOpened()

    def iniciar(self):
        hilo = threading.Thread(target=self._actualizar, args=(), daemon=True)
        hilo.start()
        return self

    def _actualizar(self):
        while not self.detenido:
            if self.cap.isOpened():
                ret, frame = self.cap.read()
                if ret:
                    self.ret = ret
                    self.frame = frame
                else:
                    time.sleep(0.01)
            else:
                time.sleep(0.1)

    def leer(self):
        return self.ret, self.frame

    def detener(self):
        self.detenido = True
        self.cap.release()


# ══════════════════════════════════════════════════════════
# 3. BUCLE PRINCIPAL DE PROCESAMIENTO
# ══════════════════════════════════════════════════════════
def main():
    puerto = 5000
    url_stream = f"udp://@0.0.0.0:{puerto}"
    
    print(f"[INFO] Iniciando conexión a cámara Raspberry en {url_stream}")
    receptor = ReceptorVideoUDP(url_stream)
    
    if not receptor.conectado:
        print("[ERROR] No se pudo conectar al stream.")
        return

    receptor.iniciar()
    print("[INFO] ¡Conexión de video establecida!")
    print("[INFO] Presiona la letra 'q' en el video para salir.")
    
    # Pool de hilos para inferencia paralela
    import concurrent.futures
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=3)
    
    try:
        while True:
            ret, frame = receptor.leer()
            
            if not ret or frame is None:
                continue
            
            frame_actual = frame.copy()
            frame_actual = cv2.resize(frame_actual, (640, 480)) # Estandarizamos tamaño
            h, w = frame_actual.shape[:2]

            # -------------------------------------------------
            # INFERENCIA PARALELA DE LOS 3 MODELOS
            # -------------------------------------------------
            # Enviamos el mismo frame a los 3 al mismo tiempo
            f_obj = executor.submit(model_objetos, frame_actual, verbose=False)
            f_cru = executor.submit(model_cruces, frame_actual, device="intel:NPU", verbose=False)
            f_car = executor.submit(model_carriles, frame_actual, device="intel:NPU", verbose=False)
            
            # Esperamos a que los tres terminen su trabajo
            res_objetos  = f_obj.result()[0]
            res_cruces   = f_cru.result()[0]
            res_carriles = f_car.result()[0]

            # -------------------------------------------------
            # A) PROCESAR RESULTADOS: OBJETOS
            # -------------------------------------------------
            for box in res_objetos.boxes:
                cls_id = int(box.cls[0])
                conf   = float(box.conf[0])

                if cls_id in CLASES_INTERES and conf > 0.5:
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    nombre_clase, color = CLASES_INTERES[cls_id]
                    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                    
                    cv2.rectangle(frame_actual, (x1, y1), (x2, y2), color, 2)
                    cv2.circle(frame_actual, (cx, cy), 5, color, -1)
                    cv2.putText(frame_actual, f"{nombre_clase} {conf:.2f}", (x1, max(y1 - 10, 20)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

            # -------------------------------------------------
            # B) PROCESAR RESULTADOS: CRUCES PEATONALES
            # -------------------------------------------------
            for box in res_cruces.boxes:
                conf = float(box.conf[0])
                if conf > 0.45:
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                    cv2.rectangle(frame_actual, (x1, y1), (x2, y2), (0, 255, 255), 2)
                    cv2.putText(frame_actual, f"Cruce {conf:.2f}", (x1, max(y1 - 10, 20)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

            # -------------------------------------------------
            # C) PROCESAR RESULTADOS: CARRILES
            # -------------------------------------------------
            candidatos_izq = []
            candidatos_der = []

            if res_carriles.masks is not None:
                for mask_data, cls, conf in zip(res_carriles.masks.data,
                                                res_carriles.boxes.cls,
                                                res_carriles.boxes.conf):
                    if conf < 0.4:
                        continue
                    
                    m = mask_data.cpu().numpy()
                    m = cv2.resize(m, (w, h))
                    m_bin = (m > 0.5).astype(np.uint8)
                    
                    color_carril = (100, 100, 255) if int(cls) == 0 else (0, 255, 100)
                    
                    # Pintar la máscara del carril
                    overlay = frame_actual.copy()
                    overlay[m_bin > 0] = color_carril
                    cv2.addWeighted(overlay, 0.4, frame_actual, 0.6, 0, frame_actual)
                    
                    momentos = cv2.moments(m_bin)
                    if momentos["m00"] > 0:
                        cx = int(momentos["m10"] / momentos["m00"])
                        cy = int(momentos["m01"] / momentos["m00"])
                        cv2.circle(frame_actual, (cx, cy), 8, color_carril, -1)
                        
                        if cx < w // 2:
                            candidatos_izq.append(cx)
                        else:
                            candidatos_der.append(cx)
            
            # Evaluación del centro del carril
            left_cx  = max(candidatos_izq) if candidatos_izq else None
            right_cx = min(candidatos_der) if candidatos_der else None
            lateral_error = 0.0
            
            if left_cx and right_cx:
                centro_carril = (left_cx + right_cx) // 2
                lateral_error = (centro_carril - w // 2) / (w / 2)
                cv2.circle(frame_actual, (centro_carril, h - 40), 10, (0, 0, 255), -1)
                cv2.line(frame_actual, (left_cx, h - 40), (right_cx, h - 40), (255, 100, 0), 2)
            elif left_cx:
                lateral_error = -0.5
            elif right_cx:
                lateral_error = 0.5

            color_err = (0, 255, 0) if abs(lateral_error) < 0.2 else (0, 165, 255) if abs(lateral_error) < 0.5 else (0, 0, 255)
            cv2.line(frame_actual, (w//2, 0), (w//2, h), (255, 255, 0), 1)
            cv2.putText(frame_actual, f"Error: {lateral_error:+.3f}", (10, 35),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, color_err, 2)

            # -------------------------------------------------
            # MOSTRAR RESULTADO FINAL
            # -------------------------------------------------
            cv2.imshow("Vision Completa TMR", frame_actual)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                print("[INFO] Cerrando transmisión a petición del usuario.")
                break
                
    except KeyboardInterrupt:
        print("\n[INFO] Apagado de emergencia (Ctrl+C).")
        
    finally:
        receptor.detener()
        executor.shutdown(wait=False)
        cv2.destroyAllWindows()
        print("[INFO] Recursos liberados.")

if __name__ == '__main__':
    main()
