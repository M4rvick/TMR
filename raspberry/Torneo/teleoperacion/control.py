import RPi.GPIO as GPIO
import socket
import time

# --- PINES DEL MOTOR A (Izquierdo) ---
ENA = 12
IN1 = 17
IN2 = 27

# --- PINES DEL MOTOR B (Derecho) ---
ENB = 13
IN3 = 22
IN4 = 23

# --- CONFIGURACIÓN BLUETOOTH ---
BT_DIRECCION = "B8:27:EB:73:56:0C"
BT_CANAL = 1

# --- ESTADO DEL VEHÍCULO ---
pwm_base = 0
direccion_motor = 0  # -1, 0, 1
direccion_grados = 90
factor_extremo = 84.0

# ================================
# INICIALIZACIÓN GPIO
# ================================

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

pines_salida = [ENA, IN1, IN2, ENB, IN3, IN4]
for pin in pines_salida:
    GPIO.setup(pin, GPIO.OUT)

motor_izquierdo_pwm = GPIO.PWM(ENA, 1000)
motor_derecho_pwm = GPIO.PWM(ENB, 1000)

motor_izquierdo_pwm.start(0)
motor_derecho_pwm.start(0)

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
    print(f"[VEHÍCULO] Avanzando | IZQ: {potencia_izq:.1f}% | DER: {potencia_der:.1f}%")

def reversa(potencia_izq, potencia_der):
    GPIO.output(IN1, GPIO.LOW)
    GPIO.output(IN2, GPIO.HIGH)
    GPIO.output(IN3, GPIO.LOW)
    GPIO.output(IN4, GPIO.HIGH)
    motor_izquierdo_pwm.ChangeDutyCycle(potencia_izq)
    motor_derecho_pwm.ChangeDutyCycle(potencia_der)
    print(f"[VEHÍCULO] Reversa   | IZQ: {potencia_izq:.1f}% | DER: {potencia_der:.1f}%")

def frenar():
    GPIO.output(IN1, GPIO.LOW)
    GPIO.output(IN2, GPIO.LOW)
    GPIO.output(IN3, GPIO.LOW)
    GPIO.output(IN4, GPIO.LOW)
    motor_izquierdo_pwm.ChangeDutyCycle(0)
    motor_derecho_pwm.ChangeDutyCycle(0)
    print("[VEHÍCULO] Detenido.")

def limpiar_gpio():
    motor_izquierdo_pwm.stop()
    motor_derecho_pwm.stop()
    GPIO.cleanup()
    print("[SISTEMA] GPIO liberado.")

# ================================
# LÓGICA DE GIRO (igual que el ESP32)
# ================================

def obtener_factor_giro(grados):
    grados = max(50, min(130, grados))
    distancia_centro = abs(grados - 90)
    distancia_maxima = 40  # 130 - 90

    x = distancia_centro / distancia_maxima
    porcentaje = 100.0 - (100.0 - factor_extremo) * (x * x)
    return porcentaje / 100.0

def calcular_pwm_con_giro(base):
    """
    Devuelve (pwm_izq, pwm_der) en escala 0-100
    replicando la lógica de compensación del ESP32.
    """
    # ESP32 usa PWM 0-255, la RPi usa duty cycle 0-100
    # Normalizamos el pwm_base a porcentaje
    potencia = (base / 255.0) * 100.0
    izq = potencia
    der = potencia

    factor = obtener_factor_giro(direccion_grados)

    if direccion_grados < 90:      # Giro a la izquierda → reduce motor izquierdo
        izq = potencia * factor
    elif direccion_grados > 90:    # Giro a la derecha → reduce motor derecho
        der = potencia * factor

    return izq, der

def aplicar_movimiento():
    izq, der = calcular_pwm_con_giro(pwm_base)

    if direccion_motor == 0 or pwm_base == 0:
        frenar()
    elif direccion_motor == 1:
        avanzar(izq, der)
    elif direccion_motor == -1:
        reversa(izq, der)

# ================================
# PROCESAMIENTO DE COMANDOS
# ================================

def procesar_comando(mensaje):
    global pwm_base, direccion_motor, direccion_grados, factor_extremo

    if mensaje.startswith("DIR:"):
        grados = int(mensaje[4:])
        direccion_grados = max(50, min(130, grados))
        print(f"[CMD] Dirección servo: {direccion_grados}°")
        aplicar_movimiento()

    elif mensaje.startswith("VEL:"):
        valor = int(mensaje[4:])
        pwm_base = max(0, min(255, valor))
        print(f"[CMD] Velocidad PWM: {pwm_base}")
        aplicar_movimiento()

    elif mensaje.startswith("DIRM:"):
        valor = int(mensaje[5:])
        if valor > 0:
            direccion_motor = 1
        elif valor < 0:
            direccion_motor = -1
        else:
            direccion_motor = 0
        print(f"[CMD] Dirección motor: {direccion_motor}")
        aplicar_movimiento()

    elif mensaje.startswith("FAC:"):
        valor = float(mensaje[4:])
        factor_extremo = max(70.0, min(100.0, valor))
        print(f"[CMD] Factor de giro: {factor_extremo}%")
        aplicar_movimiento()

    else:
        print(f"[!] Comando desconocido: {mensaje}")

# ================================
# SERVIDOR BLUETOOTH
# ================================

def iniciar_servidor():
    server_sock = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)

    try:
        server_sock.bind((BT_DIRECCION, BT_CANAL))
        server_sock.listen(1)

        print("================================================")
        print(" Raspberry Pi lista. Esperando conexión...")
        print("================================================")

        while True:
            client_sock, address = server_sock.accept()
            print(f"\n[+] Conectado: {address}")

            try:
                buffer = ""
                while True:
                    data = client_sock.recv(1024).decode("utf-8")
                    if not data:
                        break

                    buffer += data

                    if "\n" in buffer:
                        lineas = buffer.split("\n")
                        for cmd in lineas[:-1]:
                            mensaje = cmd.strip()
                            if mensaje:
                                procesar_comando(mensaje)
                        buffer = lineas[-1]

            except Exception as e:
                print(f"[-] Error en conexión: {e}")
            finally:
                frenar()
                client_sock.close()
                print("[!] Cliente desconectado. Esperando de nuevo...")

    except Exception as e:
        print(f"[CRÍTICO] No se pudo iniciar el socket: {e}")
    finally:
        server_sock.close()

# ================================
# ENTRADA PRINCIPAL
# ================================

if __name__ == "__main__":
    try:
        iniciar_servidor()
    except KeyboardInterrupt:
        print("\n[SISTEMA] Interrupción manual.")
    finally:
        frenar()
        limpiar_gpio()