# trial_pid.py
import time

class PIDController:
    """
    Controlador PID generico para seguimiento de carril.
    
    Entrada:  lateral_error de DetectorCarriles  [-1.0 ... +1.0]
              Negativo = robot se fue a la derecha (vira izquierda para corregir)
              Positivo = robot se fue a la izquierda (vira derecha para corregir)
    
    Salida:   ángulo de servo en grados [50 ... 130]
              90° = recto, <90 = derecha, >90 = izquierda
    """

    def __init__(self,
                 kp: float = 25.0,
                 ki: float = 0.5,
                 kd: float = 8.0,
                 servo_centro: int = 95,
                 servo_min: int = 30,
                 servo_max: int = 150):
        """
        Parametros iniciales razonables para una pista de FMR.
        Ajústalos en autopilot con self.pid.kp = X, etc.

        kp  — ganancia proporcional: reaccion inmediata al error
        ki  — ganancia integral:     corrige deriva acumulada
        kd  — ganancia derivativa:   amortigua oscilaciones
        """
        self.kp = kp
        self.ki = ki
        self.kd = kd

        self.servo_centro = servo_centro
        self.servo_min    = servo_min
        self.servo_max    = servo_max

        # Estado interno
        self._integral    = 0.0
        self._prev_error  = 0.0
        self._prev_time   = time.monotonic()

        # Limite anti-windup de la integral
        self._integral_max = 1.0

    def reset(self):
        """Reinicia el estado interno"""
        self._integral   = 0.0
        self._prev_error = 0.0
        self._prev_time  = time.monotonic()

    def calcular(self, error: float) -> int:
        """
        Calcula el angulo de servo dado el error lateral actual.

        Args:
            error: valor float en [-1.0, +1.0] proveniente de DetectorCarriles.

        Returns:
            Angulo entero en grados para el servo [servo_min, servo_max].
        """
        ahora = time.monotonic()
        dt = ahora - self._prev_time

        # Evitar dt=0 en el primer ciclo o si el sistema se congela
        if dt <= 0:
            dt = 1e-3

        # --- Termino Proporcional ---
        p = self.kp * error

        # --- Termino Integral (con anti-windup por saturacion) ---
        self._integral += error * dt
        self._integral = max(-self._integral_max,
                             min(self._integral_max, self._integral))
        i = self.ki * self._integral

        # --- Termino Derivativo ---
        d = self.kd * (error - self._prev_error) / dt

        # Guardar estado para el siguiente ciclo
        self._prev_error = error
        self._prev_time  = ahora

        # Salida PID: un nemero positivo significa "gira a la derecha"
        # (el error positivo indica que el robot esta muy a la izquierda)
        salida_pid = p + i + d

        # Convertir salida PID a ángulo de servo
        # salida_pid > 0  →  ángulo < 90  (girar a la derecha)
        # salida_pid < 0  →  ángulo > 90  (girar a la izquierda)
        angulo = self.servo_centro - salida_pid

        # Saturar al rango fisico del servo
        angulo = int(max(self.servo_min, min(self.servo_max, angulo)))

        return angulo

    def estado(self) -> dict:
        """Devuelve el estado interno para debug/HUD."""
        return {
            "kp": self.kp,
            "ki": self.ki,
            "kd": self.kd,
            "integral": round(self._integral, 4),
            "prev_error": round(self._prev_error, 4),
        }
