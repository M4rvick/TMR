import socket
import json

PUERTO = 5001

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.bind(('0.0.0.0', PUERTO))
print(f"Esperando comandos JSON en puerto {PUERTO}...")

try:
    while True:
        data, addr = sock.recvfrom(1024)
        try:
            cmd = json.loads(data.decode())
            servo = cmd.get('servo')
            velocidad = cmd.get('velocidad')
            print(f"Recibido de {addr}: servo={servo}°, velocidad={velocidad}%")
        except Exception as e:
            print(f"Error al decodificar: {e}")
except KeyboardInterrupt:
    print("\nCerrando receptor.")
finally:
    sock.close()