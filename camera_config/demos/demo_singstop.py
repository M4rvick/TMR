import cv2
import os
import threading
import time
from ultralytics import YOLO

# Eliminar la latencia del video de la cámara
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "fflags;nobuffer|analyzeduration;1|probesize;32"

model = YOLO("yolov8n.pt")  

CLASES_INTERES = {
    0:  ("Person",        (0, 255, 0)),    
    2:  ("Auto",          (255, 165, 0)),  
    11: ("Stop",          (0, 0, 255)),    
}

class ReceptorVideoUDP:
    def __init__(self, src):
        self.src = src
        self.cap = cv2.VideoCapture(self.src, cv2.CAP_FFMPEG)
        self.ret, self.frame = self.cap.read()
        self.detenido = False
        self.conectado = self.cap.isOpened()

    def iniciar(self):
        # Iniciamos un hilo (thread) que se encarga exclusivamente de extraer 
        # fotogramas constantemente, evitando que se encolen.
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
                    time.sleep(0.01) # Evita consumir CPU 100% si pierde la conexión
            else:
                time.sleep(0.1)

    def leer(self):
        return self.ret, self.frame

    def detener(self):
        self.detenido = True
        self.cap.release()

def iniciar_receptor():
    puerto = 5000
    url_stream = f"udp://@0.0.0.0:{puerto}"
    
    print(f"[INFO] Iniciando cerebro de visión con YOLO en {url_stream}")
    print("[INFO] Esperando señal de video de la Raspberry Pi...")
    
    # Creamos e iniciamos el receptor en hilo paralelo (Zero-latency trick)
    receptor = ReceptorVideoUDP(url_stream)
    
    if not receptor.conectado:
        print("[ERROR] No se pudo conectar al stream.")
        return

    receptor.iniciar()
    print("[INFO] ¡Conexión de video establecida!")
    print("[INFO] Presiona la tecla 'q' en la ventana de video para salir.")
    
    try:
        while True:
            # Ahora leeremos el ULTIMO frame capturado, saltandonos los atrasados.
            ret, frame = receptor.leer()
            
            if not ret or frame is None:
                continue
            
            # Copiamos el frame para no sobreescribir la memoria en medio de un proceso
            frame_actual = frame.copy()
            
            # --- ZONA DE PROCESAMIENTO YOLO ---
            # Procesamos el cuadro actual. Como esto tarda unos milisegundos,
            # el Hilo del Receptor habrá seguido leyendo y descartando los demás cuadros automáticamente
            results = model(frame_actual, verbose=False)[0]

            for box in results.boxes:
                cls_id = int(box.cls[0])
                conf   = float(box.conf[0])

                if cls_id in CLASES_INTERES and conf > 0.5:
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    nombre_clase, color = CLASES_INTERES[cls_id]
                    
                    # Calcular el centro del objeto (posición)
                    cx = (x1 + x2) // 2
                    cy = (y1 + y2) // 2
                    
                    # Imprimir en terminal la posición
                    print(f"Detectado: {nombre_clase} | Posición Centro: (X: {cx}, Y: {cy})")

                    label = f"{nombre_clase} {conf:.2f}"
                    
                    # Dibujar bounding box y punto central
                    cv2.rectangle(frame_actual, (x1, y1), (x2, y2), color, 2)
                    cv2.circle(frame_actual, (cx, cy), 5, color, -1)
                    
                    # Poner texto (incluyendo coordenadas si se desea)
                    texto_pos = f"X:{cx} Y:{cy}"
                    cv2.putText(frame_actual, f"{label} {texto_pos}", (x1, max(y1 - 10, 20)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            # ----------------------------------
            
            # Mostramos el video
            cv2.imshow("Detection TMR", frame_actual)
            
            # Esperamos 1 ms para refrescar la ventana. 
            if cv2.waitKey(1) & 0xFF == ord('q'):
                print("[INFO] Cerrando transmisión a petición del usuario.")
                break
                
    except KeyboardInterrupt:
        print("\n[INFO] Apagado de emergencia activado (Ctrl+C).")
        
    finally:
        # Limpieza de recursos
        receptor.detener()
        cv2.destroyAllWindows()
        print("[INFO] Recursos gráficos liberados correctamente.")

if __name__ == '__main__':
    iniciar_receptor()