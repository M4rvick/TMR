import cv2
import time
import concurrent.futures
import socket
import json

from trial_receptor import ReceptorVideo
from trial_elements import DetectorObjetos 
from trial_lanes import DetectorCarriles
from trial_pid import PIDController
from trial_pid_tuner import PIDTuner

# Configuración de red
RASPBERRY_IP = "172.26.163.250"
PUERTO_COMANDOS = 5001
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# Inicializar PID y tuner (aunque usaremos solo la ganancia KP del PID)
pid = PIDController(kp=25.0, ki=0.5, kd=8.0)
tuner = PIDTuner(pid, vel_crucero=18, vel_curva=18, vel_brusco=20)
tuner.iniciar()

def enviar_comando(angulo_servo, velocidad):
    """Envía comando JSON a la Raspberry Pi"""
    comando = {"servo": angulo_servo, "velocidad": velocidad}
    mensaje = json.dumps(comando).encode()
    sock.sendto(mensaje, (RASPBERRY_IP, PUERTO_COMANDOS))
    print(f"[ENVÍO] servo={angulo_servo}°, vel={velocidad}%")

def main():
    print("=== SISTEMA CON CONTROL PROPORCIONAL ===")
    print("Ajusta KP en los trackbars para cambiar la sensibilidad del volante")
    print("Tecla 'p': imprime configuración actual")
    print("Tecla 'q': salir")

    receptor = ReceptorVideo(puerto=5000)
    receptor.iniciar()

    detector_objs = DetectorObjetos()
    detector_lanes = DetectorCarriles()

    executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)

    while True:
        ret, frame = receptor.leer()
        if not ret or frame is None:
            time.sleep(0.01)
            continue

        # Percepción en paralelo
        f_objs = executor.submit(detector_objs.procesar, frame)
        f_lanes = executor.submit(detector_lanes.procesar, frame)
        detecciones_objs = f_objs.result()
        estado_carriles = f_lanes.result()

        # --- Leer sliders del tuner (velocidades y KP) ---
        vels = tuner.leer_sliders()
        VEL_CRUCERO = vels["vel_crucero"]
        VEL_CURVA   = vels["vel_curva"]
        VEL_BRUSCO  = vels["vel_brusco"]
        kp = pid.kp   # Usamos la KP del PID, ajustable desde el tuner


        error = estado_carriles.get("lateral_error", 0.0)   # ya es [-1.0 ... +1.0]

        error = estado_carriles.get("lateral_error", 0.0)
        print(f"[DEBUG] error={error:.3f}  angulo={90 + kp * (-error):.1f}")

        angulo = 90 + kp * (-error)
        angulo = int(max(50, min(130, angulo)))

        # Velocidad adaptativa basada en el error normalizado
        # Velocidad adaptativa
        abs_err = abs(error)   # no error_norm

        # Guardar estado para HUD
        tuner.guardar_estado(error, angulo, vel,
                             p=kp * error,
                             i=0.0,
                             d=0.0)

        # HUD en pantalla
        cv2.putText(frame_anotado, f"Error: {error:.3f}", ...)
        cv2.putText(frame_anotado, f"KP: {kp:.1f} -> Angulo: {angulo} deg", ...)

        # Guardar estado para el HUD del tuner
        # (El tuner espera error, angulo, velocidad, y términos PID; pasamos 0 para I y D)
        tuner.guardar_estado(error_norm, angulo, vel,
                             p=kp * error_norm,   # simulación del término P
                             i=0.0,
                             d=0.0)

        # Enviar comando
        enviar_comando(angulo, vel)

        # --- Visualización ---
        frame_anotado = detector_objs.dibujar_debug(frame, detecciones_objs)
        frame_anotado = detector_lanes.dibujar_debug(frame_anotado, estado_carriles)
        frame_anotado = tuner.dibujar_hud(frame_anotado)

        # Mostrar error y ángulo en la imagen
        cv2.putText(frame_anotado, f"Error: {error_px:.1f} px (norm={error_norm:.2f})", 
                    (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.putText(frame_anotado, f"KP: {kp:.1f} -> Angulo: {angulo:.0f} deg", 
                    (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        cv2.imshow("Vision Vehiculo - Control P", frame_anotado)

        # --- Control de teclado ---
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            print("Salida solicitada por el usuario.")
            break
        if key == ord('p'):
            tuner.imprimir_config()

    # Limpieza
    receptor.detener()
    executor.shutdown(wait=False)
    cv2.destroyAllWindows()
    sock.close()

if __name__ == "__main__":
    main()