# receptor_video.py
import cv2
import os
import threading
import time

class ReceptorVideo:
    """
    Módulo de recepción de video de ultra-baja latencia.
    Utiliza un hilo en segundo plano para vaciar el buffer de UDP
    y garantizar que la IA siempre analice el fotograma más reciente.
    """
    def __init__(self, puerto=5000):
        # 1. Optimizaciones extremas de FFMPEG para "Zero-Lag"
        # Le decimos a OpenCV que no almacene nada en búfer y lea el UDP crudo
        os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "protocol_whitelist;file,rtp,udp|fflags;nobuffer|analyzeduration;1|probesize;32"
        
        self.url = f"udp://@0.0.0.0:{puerto}"
        self.puerto = puerto
        print(f"[RECEPTOR] Preparado para conectar telemetría en {self.url}...")
        
        self.cap = None
        self.frame_actual = None
        self.ret = False
        self.activo = False
        self.lock = threading.Lock() # Protege la memoria entre los dos hilos

    def iniciar(self):
        """Arranca el motor de captura en un hilo paralelo."""
        self.activo = True
        hilo = threading.Thread(target=self._bucle_captura, daemon=True)
        hilo.start()
        print("[RECEPTOR] Motor asíncrono iniciado. Buscando feed de video...")
        return self

    def _bucle_captura(self):
        """
        [HILO SECUNDARIO] 
        Este bucle pelea con la tarjeta de red constantemente.
        Su único trabajo es mantener self.frame_actual actualizado.
        """
        print(f"[RECEPTOR] (Hilo Secundario) Abriendo conexión en {self.url}...")
        self.cap = cv2.VideoCapture(self.url, cv2.CAP_FFMPEG)
        if not self.cap.isOpened():
           print(f"[RECEPTOR-ERROR] Falló la apertura en el puerto {self.puerto}.")
        else:
           print("[RECEPTOR] ¡Enlace de video en vivo establecido!")

        while self.activo:
            if self.cap and self.cap.isOpened():
                ret, frame = self.cap.read()
                
                # Usamos el Lock para evitar que el hilo principal lea 
                # la imagen exactamente en el milisegundo que la estamos sobrescribiendo
                with self.lock:
                    self.ret = ret
                    if ret:
                        self.frame_actual = frame
            else:
                # Si hay un micro-corte, pausamos un milisegundo para no quemar el CPU
                time.sleep(0.001)

    def leer(self):
        """
        [HILO PRINCIPAL]
        Extrae el fotograma más fresco, descartando cualquier historia pasada.
        Devuelve (Booleano, Matriz_Imagen).
        """
        with self.lock:
            if self.ret and self.frame_actual is not None:
                # Devolvemos una copia exacta. Así YOLO puede rayar y dibujar
                # cajas sobre ella sin destruir la imagen original en memoria.
                return True, self.frame_actual.copy()
            else:
                return False, None

    def detener(self):
        """Apaga los motores de red de forma segura."""
        self.activo = False
        time.sleep(0.1)  # Le damos un respiro al hilo para que termine su ciclo
        if self.cap and self.cap.isOpened():
            self.cap.release()
        print("[RECEPTOR] Enlace de video cerrado limpiamente.")