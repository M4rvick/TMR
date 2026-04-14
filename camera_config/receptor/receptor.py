import cv2
import os

# --- ELIMINAR LA LATENCIA (TRUCO FFMPEG) ---
# Le decimos a OpenCV que no almacene fotogramas en caché y analice el stream lo más rápido posible.
# Esto es vital para no tener retrasos en la lectura de la pista.
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "fflags;nobuffer|analyzeduration;1|probesize;32"

def iniciar_receptor():
    puerto = 5000
    # @0.0.0.0 significa "escuchar en todas las interfaces de red de mi PC"
    url_stream = f"udp://@0.0.0.0:{puerto}"
    
    print(f"[INFO] Iniciando cerebro de visión en {url_stream}")
    print("[INFO] Esperando señal de video de la Raspberry Pi...")
    
    # Abrimos el stream forzando el backend FFMPEG
    cap = cv2.VideoCapture(url_stream, cv2.CAP_FFMPEG)
    
    if not cap.isOpened():
        print("[ERROR] No se pudo conectar al stream.")
        print("Sugerencias: Revisa que la Pi esté transmitiendo y que el Firewall de Windows no esté bloqueando a Python.")
        return

    print("[INFO] ¡Conexión de video establecida!")
    print("[INFO] Presiona la tecla 'q' en la ventana de video para salir.")
    
    try:
        while True:
            # Leer el fotograma (frame) actual
            ret, frame = cap.read()
            
            if not ret:
                print("[ADVERTENCIA] Se perdió la señal de video. Intentando recuperar...")
                continue
            
            # --- ZONA DE PROCESAMIENTO FUTURO ---
            # Aquí es donde más adelante enviaremos 'frame' a tus algoritmos 
            # de detección de carril (OpenCV) y a los modelos de IA (YOLO/OpenVINO).
            # ------------------------------------
            
            # Mostramos el video en crudo por ahora
            cv2.imshow('Imagen', frame)
            
            # Esperamos 1 ms para refrescar la ventana. Si presionas 'q', se rompe el ciclo.
            if cv2.waitKey(1) & 0xFF == ord('q'):
                print("[INFO] Cerrando transmisión a petición del usuario.")
                break
                
    except KeyboardInterrupt:
        print("\n[INFO] Apagado de emergencia activado (Ctrl+C).")
        
    finally:
        # Limpieza de recursos (evita que la memoria RAM se quede colgada)
        cap.release()
        cv2.destroyAllWindows()
        print("[INFO] Recursos gráficos liberados correctamente.")

if __name__ == '__main__':
    iniciar_receptor()