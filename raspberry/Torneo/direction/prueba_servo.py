# Importamos la clase principal de tu archivo (asegúrate de que el nombre coincida)
from direction import ControlServo

def probar_direccion():
    print("========================================")
    print(" CONTROL DE DIRECCIÓN CON PIGPIO")
    print("========================================")
    print("Escribe un ángulo (ej. 50, 90, 130) y presiona Enter.")
    print("Escribe 'q' para salir.")
    print("========================================")
    
    # Declaramos la variable antes del try por seguridad
    servo = None
    
    try:
        # 1. Instanciar y conectar con pigpio
        servo = ControlServo()
        
        # 2. Inicializar (Pone las llantas en el centro)
        servo.inicializar()
        
        # 3. Bucle de control
        while True:
            entrada = input("\n>> Ángulo: ")
            
            if entrada.lower() == 'q':
                print("[INFO] Saliendo del programa...")
                break
                
            try:
                # Convertimos la entrada a número
                angulo = int(entrada)
                # Le mandamos el ángulo directamente a tu clase
                servo.actualizar_direccion(angulo)
                
            except ValueError:
                print("[ERROR] Ingresa un número entero válido.")
                
    except RuntimeError as e:
        # Este error lo lanza tu clase si pigpiod no está corriendo
        print(f"\n[ERROR CRÍTICO] {e}")
        
    except KeyboardInterrupt:
        # Si presionas Ctrl+C
        print("\n[INFO] Prueba interrumpida por el usuario.")
        
    finally:
        # 4. Limpieza segura usando el método que ya tienes en tu clase
        if servo is not None:
            print("Cerrando conexión con el servo...")
            servo.cerrar()
        print("Programa terminado.")

if __name__ == "__main__":
    probar_direccion()