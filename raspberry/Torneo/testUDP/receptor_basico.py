# receptor_simple.py
import socket

PUERTO = 5001

def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(('0.0.0.0', PUERTO))
    print(f"Esperando mensajes en el puerto {PUERTO}...")
    try:
        while True:
            data, addr = sock.recvfrom(1024)
            mensaje = data.decode()
            print(f"Recibido desde {addr}: {mensaje}")
    except KeyboardInterrupt:
        print("\nReceptor cerrado.")
    finally:
        sock.close()

if __name__ == "__main__":
    main()