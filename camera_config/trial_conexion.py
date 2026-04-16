import cv2, time, socket, json, concurrent.futures
import numpy as np
from trial_receptor import ReceptorVideo
from trial_lanes import DetectorCarriles
from trial_pid import PIDController
from trial_pid_tuner import PIDTuner

# ─────────────────────────────────────────────────────────────────────
# CONFIGURACIÓN
# ─────────────────────────────────────────────────────────────────────
RASPBERRY_IP    = "192.168.100.10"
PUERTO_COMANDOS = 5001
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

pid   = PIDController(kp=0.0, ki=0.0, kd=0.0, servo_centro=95, servo_min=50, servo_max=130)
tuner = PIDTuner(pid, vel_crucero=0, vel_curva=0, vel_brusco=0)
tuner.iniciar()

# ─────────────────────────────────────────────────────────────────────
# VARIABLES DE ESTADO & TIEMPOS
# ─────────────────────────────────────────────────────────────────────
ESTADO_VEHICULO = {"fase": "NORMAL", "inicio": 0.0, "dist_frontal": 100.0}
TIMES = {"CRUCE_ESPERA": 5.0, "REBASE_GIRO": 1.5, "REBASE_AVANCE": 2.0}

def enviar_comando(angulo, velocidad, accion):
    cmd = {"servo": int(angulo), "velocidad": int(velocidad), "accion": accion}
    sock.sendto(json.dumps(cmd).encode(), (RASPBERRY_IP, PUERTO_COMANDOS))

def calcular_velocidad(error, v_c, v_crv, v_b):
    ae = abs(error)
    if ae < 0.2: return v_c
    if ae < 0.5: return v_crv
    return v_b

def main():
    print("=== SEGUIMIENTO + CROSSWALK + REBASE ===")
    print("Teclas: 'O'=Simular Rebase | 'R'=Reset PID | 'Q'=Salir")
    
    receptor = ReceptorVideo(puerto=5000)
    receptor.iniciar()
    detector = DetectorCarriles()
    executor = concurrent.futures.ThreadPoolExecutor(max_workers=2)

    while True:
        ret, frame = receptor.leer()
        if not ret or frame is None:
            if cv2.waitKey(1) & 0xFF == ord('q'): break
            time.sleep(0.01); continue

        f_obj = executor.submit(detector.procesar, frame)
        estado = f_obj.result()
        vels = tuner.leer_sliders()
        if "offset_carril" in vels: detector.OFFSET_CARRIL = vels["offset_carril"]

        # ── LÓGICA DE ESTADO ─────────────────────────────────────
        angulo, vel, accion = pid.servo_centro, 0, "NORMAL"
        ahora = time.monotonic()
        h = frame.shape[0]

        cw = estado.get("crosswalk", {})
        cw_cerca = cw.get("detected", False) and cw.get("cy", 0) > h * 0.65

        # Transiciones
        if ESTADO_VEHICULO["fase"] == "NORMAL":
            if cw_cerca:
                ESTADO_VEHICULO["fase"], ESTADO_VEHICULO["inicio"] = "CRUCE", ahora
                print("[ESTADO] Crosswalk cerca. Deteniendo e intermitentes...")
            elif ESTADO_VEHICULO["dist_frontal"] < 15.0 or cv2.waitKey(1) & 0xFF == ord('o'):
                ESTADO_VEHICULO["fase"], ESTADO_VEHICULO["inicio"] = "REBASE_IZQ", ahora
                print("[ESTADO] Obstáculo <15cm / Tecla 'O'. Iniciando rebase...")

        elif ESTADO_VEHICULO["fase"] == "CRUCE":
            accion, angulo, vel = "INTERMITENTE", pid.servo_centro, 0
            if ahora - ESTADO_VEHICULO["inicio"] >= TIMES["CRUCE_ESPERA"]:
                ESTADO_VEHICULO["fase"] = "NORMAL"
                print("[ESTADO] Cruce completado.")

        elif ESTADO_VEHICULO["fase"] == "REBASE_IZQ":
            accion = "IZQUIERDA"
            angulo = pid.servo_centro + 25
            vel = vels.get("vel_curva", 1500)
            if ahora - ESTADO_VEHICULO["inicio"] >= TIMES["REBASE_GIRO"]:
                ESTADO_VEHICULO["fase"], ESTADO_VEHICULO["inicio"] = "REBASE_AVANCE", ahora

        elif ESTADO_VEHICULO["fase"] == "REBASE_AVANCE":
            accion = "IZQUIERDA"  # Mantener direccional izquierda
            angulo = pid.servo_centro
            vel = vels.get("vel_crucero", 1800)
            if ahora - ESTADO_VEHICULO["inicio"] >= TIMES["REBASE_AVANCE"]:
                ESTADO_VEHICULO["fase"], ESTADO_VEHICULO["inicio"] = "REBASE_DER", ahora

        elif ESTADO_VEHICULO["fase"] == "REBASE_DER":
            accion = "DERECHA"
            angulo = pid.servo_centro - 25
            vel = vels.get("vel_curva", 1500)
            if ahora - ESTADO_VEHICULO["inicio"] >= TIMES["REBASE_GIRO"]:
                ESTADO_VEHICULO["fase"] = "NORMAL"
                pid.reset()
                print("[ESTADO] Rebase completado. Volviendo a carril.")

        # Modo NORMAL: PID + Velocidad
        if ESTADO_VEHICULO["fase"] == "NORMAL":
            error = estado.get("lateral_error", 0.0)
            angulo = pid.calcular(-error)
            vel = calcular_velocidad(error, vels["vel_crucero"], vels["vel_curva"], vels["vel_brusco"])

        enviar_comando(angulo, vel, accion)

        # ── HUD & TECLADO ─────────────────────────────────────────
        frame_a = detector.dibujar_debug(frame, estado)
        frame_a = tuner.dibujar_hud(frame_a)
        cv2.putText(frame_a, f"ESTADO: {ESTADO_VEHICULO['fase']}", (10, 190), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        cv2.putText(frame_a, f"Dist: {ESTADO_VEHICULO['dist_frontal']:.1f} cm", (10, 220), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.imshow("Vision Vehiculo", frame_a)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'): break
        elif key == ord('r'): pid.reset()

    enviar_comando(95, 0, "NORMAL")
    receptor.detener(); executor.shutdown(wait=False)
    cv2.destroyAllWindows(); sock.close()
    print("[SISTEMA] Apagado limpio.")

if __name__ == "__main__":
    main()