"""
trial_pid_tuner.py
Ventana de ajuste en vivo para el PID usando trackbars de OpenCV.

Uso:
    from trial_pid_tuner import PIDTuner
    tuner = PIDTuner(pid)          # pid = tu instancia de PIDController
    tuner.iniciar()                # crea la ventana con sliders

    # En tu loop principal:
    tuner.actualizar(pid, estado_carriles)   # lee sliders y dibuja HUD
"""

import cv2
import numpy as np


# ── Rangos de cada ganancia ──────────────────────────────────────────────────
# Los trackbars solo manejan enteros, así que escalamos:
#   Kp:  slider 0-200  →  valor real 0.0 - 20.0  (÷10)
#   Ki:  slider 0-50   →  valor real 0.00 - 5.00  (÷10 → 0.0-5.0, pero fino)  
#   Kd:  slider 0-200  →  valor real 0.0 - 20.0  (÷10)
#   Vel crucero: slider 0-100 → valor real 0-100 (entero directo)
#   Vel curva  : igual
#   Vel brusco : igual

KP_MAX   = 500    # ÷10 → 0.0 - 50.0
KI_MAX   = 100    # ÷100 → 0.00 - 1.00
KD_MAX   = 300    # ÷10 → 0.0 - 30.0
VEL_MAX  = 100

VENTANA  = "PID Tuner"


def _noop(_):
    pass


class PIDTuner:
    """
    Gestiona la ventana de trackbars y el HUD de diagnóstico.
    """

    def __init__(self, pid,
                 vel_crucero: int = 18,
                 vel_curva: int   = 18,
                 vel_brusco: int  = 20):

        self.pid         = pid
        self.vel_crucero = vel_crucero
        self.vel_curva   = vel_curva
        self.vel_brusco  = vel_brusco

        # Estado interno para el HUD
        self._ultimo_error  = 0.0
        self._ultimo_angulo = 90
        self._ultimo_vel    = vel_crucero
        self._ultimo_p      = 0.0
        self._ultimo_i      = 0.0
        self._ultimo_d      = 0.0

    # ─────────────────────────────────────────────────────────────────────────
    def iniciar(self):
        """Crea la ventana de sliders."""
        cv2.namedWindow(VENTANA, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(VENTANA, 500, 380)

        # Convertir valores actuales del PID a posición inicial del slider
        kp_init = int(self.pid.kp * 10)
        ki_init = int(self.pid.ki * 100)
        kd_init = int(self.pid.kd * 10)

        cv2.createTrackbar("Kp  (/10)",    VENTANA, kp_init,        KP_MAX,  _noop)
        cv2.createTrackbar("Ki  (/100)",   VENTANA, ki_init,        KI_MAX,  _noop)
        cv2.createTrackbar("Kd  (/10)",    VENTANA, kd_init,        KD_MAX,  _noop)
        cv2.createTrackbar("Vel crucero",  VENTANA, self.vel_crucero, VEL_MAX, _noop)
        cv2.createTrackbar("Vel curva",    VENTANA, self.vel_curva,   VEL_MAX, _noop)
        cv2.createTrackbar("Vel brusco",   VENTANA, self.vel_brusco,  VEL_MAX, _noop)
        cv2.createTrackbar("Offset carril px", VENTANA, 100, 300, _noop)

        print(f"[PID Tuner] Ventana lista. Valores iniciales: "
              f"Kp={self.pid.kp} Ki={self.pid.ki} Kd={self.pid.kd}")

    # ─────────────────────────────────────────────────────────────────────────
    def leer_sliders(self):
        """
        Lee los trackbars y actualiza el PID y las velocidades.
        Llama esto una vez por frame.

        Returns:
            dict con vel_crucero, vel_curva, vel_brusco, offset_carril actualizados.
        """
        kp_raw = cv2.getTrackbarPos("Kp  (/10)",   VENTANA)
        ki_raw = cv2.getTrackbarPos("Ki  (/100)",  VENTANA)
        kd_raw = cv2.getTrackbarPos("Kd  (/10)",   VENTANA)

        self.pid.kp = round(kp_raw / 10.0, 1)
        self.pid.ki = round(ki_raw / 100.0, 2)
        self.pid.kd = round(kd_raw / 10.0, 1)

        self.vel_crucero = cv2.getTrackbarPos("Vel crucero", VENTANA)
        self.vel_curva   = cv2.getTrackbarPos("Vel curva",   VENTANA)
        self.vel_brusco  = cv2.getTrackbarPos("Vel brusco",  VENTANA)

        # --- AGREGAR ESTA LÍNEA ---
        offset = cv2.getTrackbarPos("Offset carril px", VENTANA)

        return {
            "vel_crucero": self.vel_crucero,
            "vel_curva":   self.vel_curva,
            "vel_brusco":  self.vel_brusco,
            "offset_carril": offset,
        }

    # ─────────────────────────────────────────────────────────────────────────
    def guardar_estado(self, error: float, angulo: int, vel: int,
                       p: float = 0.0, i: float = 0.0, d: float = 0.0):
        """Guarda los valores del frame actual para el HUD."""
        self._ultimo_error  = error
        self._ultimo_angulo = angulo
        self._ultimo_vel    = vel
        self._ultimo_p      = p
        self._ultimo_i      = i
        self._ultimo_d      = d

    # ─────────────────────────────────────────────────────────────────────────
    def dibujar_hud(self, frame: np.ndarray) -> np.ndarray:
        """
        Dibuja un panel de diagnóstico en la esquina del frame de video.

        Args:
            frame: imagen BGR de OpenCV.

        Returns:
            frame con HUD superpuesto.
        """
        h, w = frame.shape[:2]

        # Fondo semitransparente
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (370, 200), (20, 20, 20), -1)
        cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)

        Y   = 22
        DY  = 24
        COL = (200, 200, 200)
        VER = (80, 220, 80)
        AMA = (40, 220, 220)
        ROJ = (80, 80, 240)
        FNT = cv2.FONT_HERSHEY_SIMPLEX
        FS  = 0.55
        LW  = 1

        def txt(label, valor, color, y):
            cv2.putText(frame, label, (10, y),  FNT, FS, COL, LW)
            cv2.putText(frame, valor, (200, y), FNT, FS, color, LW)

        txt("Kp / Ki / Kd :",
            f"{self.pid.kp:.1f}  {self.pid.ki:.2f}  {self.pid.kd:.1f}",
            VER, Y);             Y += DY
        txt("Error lateral :",
            f"{self._ultimo_error:+.3f}",
            AMA, Y);             Y += DY
        txt("P / I / D :",
            f"{self._ultimo_p:+.2f} / {self._ultimo_i:+.2f} / {self._ultimo_d:+.2f}",
            VER, Y);             Y += DY
        txt("Servo :",
            f"{self._ultimo_angulo} deg",
            AMA, Y);             Y += DY

        # Barra de error
        bx, by, bw, bh = 10, Y, 350, 14
        cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), (60, 60, 60), -1)
        centro = bx + bw // 2
        desp   = int(self._ultimo_error * (bw // 2))
        color_barra = (80, 200, 80) if abs(self._ultimo_error) < 0.2 else \
                      (40, 180, 220) if abs(self._ultimo_error) < 0.5 else \
                      (60, 60, 230)
        if desp >= 0:
            cv2.rectangle(frame, (centro, by), (centro + desp, by + bh), color_barra, -1)
        else:
            cv2.rectangle(frame, (centro + desp, by), (centro, by + bh), color_barra, -1)
        cv2.rectangle(frame, (bx, by), (bx + bw, by + bh), (120, 120, 120), 1)
        cv2.line(frame, (centro, by), (centro, by + bh), (200, 200, 200), 1)

        Y += bh + DY
        txt("Vel crucero/curva/brusco :",
            f"{self.vel_crucero} / {self.vel_curva} / {self.vel_brusco}",
            ROJ, Y)

        return frame

    # ─────────────────────────────────────────────────────────────────────────
    def imprimir_config(self):
        """Imprime en consola la configuración actual (para copiar y pegar)."""
        print("\n── Configuración actual ─────────────────────────")
        print(f"  pid = PIDController(kp={self.pid.kp}, "
              f"ki={self.pid.ki}, kd={self.pid.kd})")
        print(f"  VEL_CRUCERO  = {self.vel_crucero}")
        print(f"  VEL_CURVA    = {self.vel_curva}")
        print(f"  VEL_BRUSCO   = {self.vel_brusco}")
        print("─────────────────────────────────────────────────\n")
