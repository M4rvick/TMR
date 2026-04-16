import socket, json, time, RPi.GPIO as GPIO
from sensor import leer_distancias
from ultrasonico import inicializar_hcsr04, medir_distancia_ultrasonico

# ─────────────────────────────────────────────────────────────────────
# CONFIGURACIÓN GPIO & RED
# ─────────────────────────────────────────────────────────────────────
LED_PINS = [5, 6, 25, 19]  # [FrenteIzq, TrasIzq, TrasDer, FrenteDer]
GPIO.setmode(GPIO.BCM); GPIO.setwarnings(False)
for p in LED_PINS: GPIO.setup(p, GPIO.OUT); GPIO.output(p, GPIO.LOW)

sock_cmd = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock_cmd.bind(("0.0.0.0", 5001))
sock_cmd.settimeout(0.05)

# UDP para enviar sensores al PC (opcional, ajusta IP/PUERTO si necesitas)
PC_IP = "192.168.100.1"
#PUERTO_SENSORES = 5002
#sock_send = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

inicializar_hcsr04()

# ─────────────────────────────────────────────────────────────────────
# LOOP PRINCIPAL NO BLOQUEANTE
# ─────────────────────────────────────────────────────────────────────
accion_actual = "NORMAL"
last_led_time = 0.0
led_on = False

try:
    while True:
        # 1. Recibir comando del PC
        try:
            data, _ = sock_cmd.recvfrom(1024)
            cmd = json.loads(data.decode())
            accion_actual = cmd.get("accion", "NORMAL")
            # Aquí aplicas cmd["servo"] y cmd["velocidad"] a tu driver de motores
        except:
            pass

        # 2. Leer sensores
        d0, d1 = leer_distancias(0, 1)
        du = medir_distancia_ultrasonico() or 999.0
        
        # Enviar distancia al PC para que trial_conexion.py la use en umbral 15cm
        payload = json.dumps({"distancia_frontal": round(du, 1)}).encode()
        #sock_send.sendto(payload, (PC_IP, PUERTO_SENSORES))

        # 3. Control de LEDs NO BLOQUEANTE (parpadeo ~2Hz)
        now = time.time()
        if now - last_led_time >= 0.25:
            led_on = not led_on
            last_led_time = now

            for i in range(4): GPIO.output(LED_PINS[i], GPIO.LOW) # Apagar todo primero

            if accion_actual == "INTERMITENTE":
                for i in LED_PINS: GPIO.output(i, led_on)
            elif accion_actual == "IZQUIERDA":
                for i in [0, 1]: GPIO.output(i, led_on)
            elif accion_actual == "DERECHA":
                for i in [2, 3]: GPIO.output(i, led_on)

        # Debug en consola (opcional)
        # print(f"ACCION: {accion_actual} | ULTRA: {du:.1f} cm")

except KeyboardInterrupt:
    print("\n[RPi] Detenido.")
finally:
    for p in LED_PINS: GPIO.output(p, GPIO.LOW)
    GPIO.cleanup()
    sock_cmd.close(); #sock_send.close()