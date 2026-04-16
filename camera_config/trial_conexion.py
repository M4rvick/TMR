import cv2
import time
import concurrent.futures
import socket
import json
import numpy as np

from trial_receptor import ReceptorVideo
from trial_elements import DetectorObjetos
from trial_lanes import DetectorCarriles
from trial_pid import PIDController
from trial_pid_tuner import PIDTuner
from trial_birdseye import VistaPajaro   # ← descomentar si se usa vista de pajaro

# ── Configuración de red ──────────────────────────────────────────────────────
RASPBERRY_IP    = "192.168.100.10"
PUERTO_COMANDOS = 5001
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# ── PID y Tuner ───────────────────────────────────────────────────────────────
# Empieza con todo en 0 y ajusta desde los sliders en pista
pid   = PIDController(kp=0.0, ki=0.0, kd=0.0,
                      servo_centro=95, servo_min=50, servo_max=130)
tuner = PIDTuner(pid, vel_crucero=0, vel_curva=0, vel_brusco=0)
tuner.iniciar()

# ── Vista de pajaro (opcional) ────────────────────────────────────────────────
USAR_BIRDSEYE = True
if USAR_BIRDSEYE:
    birdseye = VistaPajaro()
    birdseye.calibrar(np.float32([
        [150, 400], [490, 400],   # puntos superiores izq/der en frame real
        [580, 480], [ 60, 480],   # puntos inferiores der/izq en frame real
    ]))

# ─────────────────────────────────────────────────────────────────────────────
def enviar_comando(angulo_servo, velocidad):
    """Envía comando JSON a la Raspberry Pi."""
    comando = {"servo": angulo_servo, "velocidad": velocidad}
    sock.sendto(json.dumps(comando).encode(), (RASPBERRY_IP, PUERTO_COMANDOS))

def calcular_velocidad(error, vel_crucero, vel_curva, vel_brusco):
    """
    Velocidad adaptativa según magnitud del error lateral:
      |error| < 0.2  → vel_crucero (recta)
      |error| < 0.5  → vel_curva   (curva suave)
      |error| >= 0.5 → vel_brusco  (curva cerrada)
    """
    abs_err = abs(error)
    if abs_err < 0.2:
        return vel_crucero
    elif abs_err < 0.5:
        return vel_curva
    else:
        return vel_brusco

# ─────────────────────────────────────────────────────────────────────────────
def main():
    print("=== SISTEMA DE SEGUIMIENTO - SOLO LÍNEAS SÓLIDAS ===")
    print("Sliders: Kp, Ki, Kd, velocidades y offset de carril")
    print("Tecla 'p': imprime configuración actual en consola")
    print("Tecla 'r': reinicia el integrador del PID")
    print("Tecla 'q': salir")

    receptor       = ReceptorVideo(puerto=5000)
    receptor.iniciar()

    detector_objs  = DetectorObjetos()
    detector_lanes = DetectorCarriles()

    executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)

    while True:
        ret, frame = receptor.leer()

        # Sin frame: mantener ventana responsiva
        if not ret or frame is None:
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            time.sleep(0.01)
            continue

        # ── Vista de pájaro (opcional) ────────────────────────────────────────
        # frame_proc = birdseye.transformar(frame) if USAR_BIRDSEYE else frame
        frame_proc = frame

        # ── Percepción en paralelo ────────────────────────────────────────────
        f_objs  = executor.submit(detector_objs.procesar,  frame_proc)
        f_lanes = executor.submit(detector_lanes.procesar, frame_proc)
        detecciones_objs = f_objs.result()
        estado_carriles  = f_lanes.result()

        # ── Leer sliders del tuner ────────────────────────────────────────────
        vels = tuner.leer_sliders()
        VEL_CRUCERO = vels["vel_crucero"]
        VEL_CURVA   = vels["vel_curva"]
        VEL_BRUSCO  = vels["vel_brusco"]

        # Propagar offset al detector (ajustable en vivo desde el tuner)
        if "offset_carril" in vels:
            detector_lanes.OFFSET_CARRIL = vels["offset_carril"]

        # ── Control PID ───────────────────────────────────────────────────────
        error  = estado_carriles.get("lateral_error", 0.0)
        angulo = pid.calcular(-error)   # servo_centro + salida_pid, saturado a [50,130]

        # ── Velocidad adaptativa ──────────────────────────────────────────────
        vel = calcular_velocidad(error, VEL_CRUCERO, VEL_CURVA, VEL_BRUSCO)

        # ── Guardar estado para HUD ───────────────────────────────────────────
        est = pid.estado()
        tuner.guardar_estado(error, angulo, vel,
                             p=est.get("P", 0.0),
                             i=est.get("I", 0.0),
                             d=est.get("D", 0.0))

        # ── Enviar comando ────────────────────────────────────────────────────
        enviar_comando(angulo, vel)

        # ── Visualización ─────────────────────────────────────────────────────
        # Siempre anotamos sobre el frame original (no el transformado)
        frame_anotado = detector_objs.dibujar_debug(frame, detecciones_objs)
        frame_anotado = detector_lanes.dibujar_debug(frame_anotado, estado_carriles)
        frame_anotado = tuner.dibujar_hud(frame_anotado)

        cv2.putText(frame_anotado, f"Error: {error:+.3f}",
                    (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.putText(frame_anotado, f"Kp={pid.kp:.1f} Ki={pid.ki:.2f} Kd={pid.kd:.1f}"
                                   f"  ->  Servo: {angulo} deg",
                    (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        cv2.imshow("Vision Vehiculo - Lineas Solidas", frame_anotado)

        # ── Teclado ───────────────────────────────────────────────────────────
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            print("[SISTEMA] Salida solicitada.")
            break
        elif key == ord('p'):
            tuner.imprimir_config()
        elif key == ord('r'):
            pid.reset()
            print("[PID] Integrador reiniciado.")

    # ── Limpieza ──────────────────────────────────────────────────────────────
    enviar_comando(95, 0)   # dejar servo centrado y motor parado al salir
    receptor.detener()
    executor.shutdown(wait=False)
    cv2.destroyAllWindows()
    sock.close()
    print("[SISTEMA] Apagado limpio.")

if __name__ == "__main__":
    main()