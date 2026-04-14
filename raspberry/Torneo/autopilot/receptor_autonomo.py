"""
receptor_autonomo.py
--------------------
Receptor UDP para control autonomo del vehiculo.

Recibe comandos JSON desde la laptop (red neuronal):
    {"servo": <grados 50-130>, "velocidad": <porcentaje 0-100>}

Implementa la misma logica de control de pines, PWM y giro diferencial
que se usa en el control por Bluetooth.
"""

import RPi.GPIO as GPIO
import socket
import json
from direction import ControlServo

# ================================
# PINES DEL MOTOR A (Izquierdo)
# ================================
ENA = 12
IN1 = 17
IN2 = 27

# ================================
# PINES DEL MOTOR B (Derecho)
# ================================
ENB = 13
IN3 = 22
IN4 = 23

# ================================
# CONFIGURACION UDP
# ================================
PUERTO = 5001

# ================================
# ESTADO DEL VEHICULO
# ================================
direccion_grados = 90   # 50-130  (90 = recto)
factor_extremo   = 84.0 # Reduccion maxima en giro extremo (%)

# Variable global para el objeto del servo
servo = None


# ================================
# INICIALIZACION GPIO Y SERVO
# ================================

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

pines_salida = [ENA, IN1, IN2, ENB, IN3, IN4]
for pin in pines_salida:
    GPIO.setup(pin, GPIO.OUT)

motor_izquierdo_pwm = GPIO.PWM(ENA, 1000)
motor_derecho_pwm   = GPIO.PWM(ENB, 1000)

motor_izquierdo_pwm.start(0)
motor_derecho_pwm.start(0)

try:
    servo = ControlServo()
    servo.inicializar()
except RuntimeError as e:
    print(f"[CRÍTICO] Fallo al iniciar el servo: {e}")


# ================================
# FUNCIONES DE MOTOR
# ================================

def avanzar(potencia_izq, potencia_der):
    GPIO.output(IN1, GPIO.HIGH)
    GPIO.output(IN2, GPIO.LOW)
    GPIO.output(IN3, GPIO.HIGH)
    GPIO.output(IN4, GPIO.LOW)
    motor_izquierdo_pwm.ChangeDutyCycle(potencia_izq)
    motor_derecho_pwm.ChangeDutyCycle(potencia_der)
    print(f"[VEHICULO] Avanzando | IZQ: {potencia_izq:.1f}% | DER: {potencia_der:.1f}%")

def frenar():
    GPIO.output(IN1, GPIO.LOW)
    GPIO.output(IN2, GPIO.LOW)
    GPIO.output(IN3, GPIO.LOW)
    GPIO.output(IN4, GPIO.LOW)
    motor_izquierdo_pwm.ChangeDutyCycle(0)
    motor_derecho_pwm.ChangeDutyCycle(0)
    print("[VEHICULO] Detenido.")

def limpiar_gpio():
    motor_izquierdo_pwm.stop()
    motor_derecho_pwm.stop()
    GPIO.cleanup()
    if servo is not None:
        servo.cerrar()
    print("[SISTEMA] GPIO y Servo liberados.")


# ================================
# LÓGICA DE GIRO DIFERENCIAL
# ================================

def obtener_factor_giro(grados):
    """
    Calcula el factor de reducción de potencia para el motor interior
    en funcion del angulo de giro.
    Devuelve un valor entre factor_extremo/100 y 1.0
    """
    grados = max(50, min(130, grados))
    distancia_centro = abs(grados - 90)
    distancia_maxima = 40   # 130 - 90

    x = distancia_centro / distancia_maxima
    porcentaje = 100.0 - (100.0 - factor_extremo) * (x * x)
    return porcentaje / 100.0

def calcular_pwm_con_giro(velocidad_base):
    """
    Aplica la correccion diferencial segun el angulo de direccion actual.

    Args:
        velocidad_base: porcentaje 0-100 que llega directamente del JSON.

    Returns:
        (pwm_izq, pwm_der) en escala 0-100.
    """
    izq = velocidad_base
    der = velocidad_base

    factor = obtener_factor_giro(direccion_grados)

    if direccion_grados > 90:       # Giro a la izquierda → reduce motor izquierdo
        izq = velocidad_base * factor
    elif direccion_grados < 90:     # Giro a la derecha  → reduce motor derecho
        der = velocidad_base * factor

    return izq, der


# ================================
# PROCESAMIENTO DE COMANDOS JSON
# ================================

def procesar_comando(cmd: dict):
    """
    Recibe un dict con las claves 'servo' y 'velocidad' y actua en consecuencia.

    'servo'     - angulo de direccion en grados [50, 130].  90 = recto.
    'velocidad' - potencia de traccion en porcentaje [0, 100].
                  En modo autonomo el vehiculo siempre avanza;
                  velocidad = 0 aplica freno.
    """
    global direccion_grados

    servo_grados = cmd.get("servo")
    velocidad    = cmd.get("velocidad")

    # --- Direccion ---
    if servo_grados is not None:
        direccion_grados = max(50, min(130, int(servo_grados)))
        print(f"[CMD] Dirección servo: {direccion_grados}°")

        if servo is not None:
            servo.actualizar_direccion(direccion_grados)

    # --- Velocidad / traccion ---
    if velocidad is not None:
        velocidad = max(0, min(100, float(velocidad)))

        if velocidad == 0:
            frenar()
        else:
            izq, der = calcular_pwm_con_giro(velocidad)
            avanzar(izq, der)


# ================================
# SERVIDOR UDP
# ================================

def iniciar_servidor():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", PUERTO))

    print("=" * 50)
    print(f" Receptor autónomo listo en puerto UDP {PUERTO}")
    print("=" * 50)

    try:
        while True:
            data, addr = sock.recvfrom(1024)
            try:
                cmd = json.loads(data.decode("utf-8"))
                print(f"[RX] {addr} → servo={cmd.get('servo')}°  vel={cmd.get('velocidad')}%")
                procesar_comando(cmd)
            except (json.JSONDecodeError, ValueError) as e:
                print(f"[!] Paquete inválido de {addr}: {e}")

    except KeyboardInterrupt:
        print("\n[SISTEMA] Interrupción manual.")
    finally:
        frenar()
        sock.close()
        limpiar_gpio()


# ================================
# ENTRADA PRINCIPAL
# ================================

if __name__ == "__main__":
    iniciar_servidor()
