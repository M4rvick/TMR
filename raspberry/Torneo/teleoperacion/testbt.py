import socket

def iniciar_test_comunicacion():
    server_sock = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
    
    try:
        # Escuchamos en el canal 1 (estandar para Serial Port Profile)
        server_sock.bind(("B8:27:EB:73:56:0C", 1))
        server_sock.listen(1)
        
        print("================================================")
        print(" ESCUCHA ACTIVA: Esperando conexion de la App...")
        print("================================================")

        while True:
            client_sock, address = server_sock.accept()
            print(f"\n[+] Dispositivo conectado: {address}")
            
            try:
                buffer = ""
                while True:
                    # Recibimos datos
                    data = client_sock.recv(1024).decode('utf-8')
                    if not data:
                        break
                    
                    buffer += data
                    # Si detectamos un salto de linea procesamos los comandos
                    if '\n' in buffer:
                        lineas = buffer.split('\n')
                        for cmd in lineas[:-1]:
                            mensaje = cmd.strip()
                            if mensaje:
                                print(f"  >>> Mensaje recibido: [{mensaje}]")
                                
                                # Verificamos si cumple con tu formato
                                if mensaje.startswith("DIR:"):
                                    print(f"      [OK] Comando de DIRECCION detectado.")
                                elif mensaje.startswith("VEL:"):
                                    print(f"      [OK] Comando de VELOCIDAD detectado.")
                                elif mensaje.startswith("DIRM:"):
                                    print(f"      [OK] Comando de DIRECCION MOTOR detectado.")
                                elif mensaje.startswith("FAC:"):
                                    print(f"      [OK] Comando de FACTOR DE GIRO detectado.")
                                else:
                                    print(f"      [!] Formato desconocido.")
                                    
                        buffer = lineas[-1]

            except Exception as e:
                print(f"\n[-] Error en la conexion: {e}")
            finally:
                client_sock.close()
                print("\n[!] Cliente desconectado. Esperando de nuevo...")

    except Exception as e:
        print(f"\n[CRÍTICO] No se pudo iniciar el socket: {e}")
    finally:
        server_sock.close()

if __name__ == "__main__":
    iniciar_test_comunicacion()
