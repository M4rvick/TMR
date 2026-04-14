import RPi.GPIO as GPIO
import time

# --- PINES DEL MOTOR A (Izquierdo) ---
ENA = 12  # Pin PWM para velocidad
IN1 = 17  # Dirección 1
IN2 = 27  # Dirección 2

# --- PINES DEL MOTOR B (Derecho) ---
ENB = 13  # Pin PWM para velocidad
IN3 = 22  # Dirección 1
IN4 = 23  # Dirección 2

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

# Configuramos todos los pines como salida
pines_salida = [ENA, IN1, IN2, ENB, IN3, IN4]
for pin in pines_salida:
    GPIO.setup(pin, GPIO.OUT)

# Configuramos el PWM en los pines Enable (ENA y ENB) a 1000 Hz
motor_izquierdo_pwm = GPIO.PWM(ENA, 1000)
motor_derecho_pwm = GPIO.PWM(ENB, 1000)

# Iniciamos los PWM en 0 (Motores detenidos)
motor_izquierdo_pwm.start(0)
motor_derecho_pwm.start(0)

def avanzar(potencia):
    """
    Mueve ambos motores hacia adelante.
    potencia: int del 0 al 100 (Ciclo de trabajo PWM)
    """
    # Configurar dirección Motor A (Adelante)
    GPIO.output(IN1, GPIO.HIGH)
    GPIO.output(IN2, GPIO.LOW)
    
    # Configurar dirección Motor B (Adelante)
    GPIO.output(IN3, GPIO.HIGH)
    GPIO.output(IN4, GPIO.LOW)
    
    # Aplicar potencia
    motor_izquierdo_pwm.ChangeDutyCycle(potencia)
    motor_derecho_pwm.ChangeDutyCycle(potencia)
    print(f"[VEHÍCULO] Avanzando al {potencia}%")

# def desacelerar(potencia_actual, potencia_objetivo):
#     """
#     Reduce la velocidad de ambos motores gradualmente.
#     """
#     print(f"[VEHÍCULO] Desacelerando de {potencia_actual}% a {potencia_objetivo}%...")
#     for p in range(potencia_actual, potencia_objetivo - 1, -5):
#         motor_izquierdo_pwm.ChangeDutyCycle(p)
#         motor_derecho_pwm.ChangeDutyCycle(p)
#         time.sleep(0.05)
#     print("[VEHÍCULO] Velocidad estabilizada.")

def frenar(tipo="gradual"):
    """
    Detiene el vehículo. 
    tipo="gradual" (Inercia) o tipo="instant" (Freno activo L298N)
    """
    if tipo == "instant":
        # Para frenar con el L298N, ponemos ambos IN del mismo motor en LOW 
        # (o ambos en HIGH) y mantenemos el PWM activo.
        GPIO.output(IN1, GPIO.LOW)
        GPIO.output(IN2, GPIO.LOW)
        GPIO.output(IN3, GPIO.LOW)
        GPIO.output(IN4, GPIO.LOW)
        
        # Mandamos potencia máxima para un bloqueo magnético fuerte
        motor_izquierdo_pwm.ChangeDutyCycle(100)
        motor_derecho_pwm.ChangeDutyCycle(100)
        print("[VEHÍCULO] Freno de emergencia activado.")
    else:
        # Freno por inercia: simplemente cortamos la potencia en el Enable
        motor_izquierdo_pwm.ChangeDutyCycle(0)
        motor_derecho_pwm.ChangeDutyCycle(0)
        
        # Opcional pero recomendado: apagar las direcciones
        GPIO.output(IN1, GPIO.LOW)
        GPIO.output(IN2, GPIO.LOW)
        GPIO.output(IN3, GPIO.LOW)
        GPIO.output(IN4, GPIO.LOW)
        print("[VEHÍCULO] Freno por inercia (gradual).")

def limpiar_gpio():
    """Libera los pines al cerrar el programa."""
    global motor_izquierdo_pwm, motor_derecho_pwm
    
    motor_izquierdo_pwm.stop()
    motor_derecho_pwm.stop()
    
    del motor_izquierdo_pwm
    del motor_derecho_pwm
    
    GPIO.cleanup()
    print("[SISTEMA] GPIO Liberado.")