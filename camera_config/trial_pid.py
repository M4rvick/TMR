# trial_pid.py
import time

class PIDController:
    """
    Controlador PID para seguimiento de carril con líneas sólidas.

    Entrada:  lateral_error [-1.0 ... +1.0]
              Positivo  = centro del carril está a la DERECHA del robot → girar derecha
              Negativo  = centro del carril está a la IZQUIERDA del robot → girar izquierda

    Salida:   ángulo de servo [50 ... 130]
              95  = centrado
              130 = full derecha
              50  = full izquierda
    """

    def __init__(self,
                 kp: float = 0.0,
                 ki: float = 0.0,
                 kd: float = 0.0,
                 servo_centro: int = 95,
                 servo_min: int    = 50,
                 servo_max: int    = 130):

        self.kp = kp
        self.ki = ki
        self.kd = kd

        self.servo_centro = servo_centro
        self.servo_min    = servo_min
        self.servo_max    = servo_max

        # Rango útil a cada lado del centro
        self._rango_der = servo_max - servo_centro   # 130-95 = 35
        self._rango_izq = servo_centro - servo_min   # 95-50  = 45

        # Estado interno
        self._integral     = 0.0
        self._prev_error   = 0.0
        self._prev_time    = time.monotonic()
        self._integral_max = 1.0

        # Para HUD
        self._ultimo_p = 0.0
        self._ultimo_i = 0.0
        self._ultimo_d = 0.0

    def reset(self):
        self._integral   = 0.0
        self._prev_error = 0.0
        self._prev_time  = time.monotonic()

    def calcular(self, error: float) -> int:
        ahora = time.monotonic()
        dt    = max(ahora - self._prev_time, 1e-3)

        # Términos PID
        p = self.kp * error

        self._integral += error * dt
        self._integral  = max(-self._integral_max,
                              min(self._integral_max, self._integral))
        i = self.ki * self._integral

        d = self.kd * (error - self._prev_error) / dt

        self._prev_error = error
        self._prev_time  = ahora

        self._ultimo_p = p
        self._ultimo_i = i
        self._ultimo_d = d

        salida_pid = p + i + d

        # Escalar la salida al rango físico real del servo:
        # salida positiva → girar derecha → usar rango_der (35°)
        # salida negativa → girar izquierda → usar rango_izq (45°)
        # salida_pid está en [-1,1] aproximadamente con ganancias bajas,
        # pero puede superar ±1 con ganancias altas; el clamp final protege.
        if salida_pid >= 0:
            desplazamiento = salida_pid * self._rango_der
        else:
            desplazamiento = salida_pid * self._rango_izq

        # SIGNO NEGATIVO: error positivo (carril a la derecha) → ángulo sube → gira derecha ✓
        angulo = self.servo_centro - desplazamiento

        return int(max(self.servo_min, min(self.servo_max, angulo)))

    def estado(self) -> dict:
        return {
            "kp": self.kp,
            "ki": self.ki,
            "kd": self.kd,
            "P":  round(self._ultimo_p, 3),
            "I":  round(self._ultimo_i, 3),
            "D":  round(self._ultimo_d, 3),
            "integral":   round(self._integral, 4),
            "prev_error": round(self._prev_error, 4),
        }