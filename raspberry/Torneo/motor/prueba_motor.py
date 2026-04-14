import time
import control_motor

def ejecutar_prueba():
    print("========================================")
    print(" INICIANDO PRUEBA DE MOTORES L298N")
    print("========================================")
    
    try:
        # # 1. Prueba de arranque suave
        # print("\n[PRUEBA 1] Arranque suave (50% de potencia)...")
        # control_motor.avanzar(50)
        # time.sleep(3) # Mantenemos la velocidad por 3 segundos
        
        # 2. Prueba de máxima potencia
        while True:
            print("\n[PRUEBA 2] Acelerando a fondo (100% de potencia)...")
            control_motor.avanzar(80)  
            
        
        
        # # 3. Prueba de desaceleración
        # print("\n[PRUEBA 3] Desacelerando de 100% a 30%...")
        # control_motor.desacelerar(100, 30)
        # time.sleep(2) # Mantenemos la velocidad baja por 2 segundos
        
        # # 4. Prueba de freno por inercia
        # print("\n[PRUEBA 4] Freno gradual (Inercia)...")
        # control_motor.frenar("gradual")
        # time.sleep(3) # Esperamos a que las ruedas se detengan solas
        
        # # 5. Prueba de freno de emergencia
        # print("\n[PRUEBA 5] Arrancando al 80% para probar freno de emergencia...")
        # control_motor.avanzar(80)
        # time.sleep(2)
        # print("¡FRENANDO DE GOLPE!")
        # control_motor.frenar("instant")
        # time.sleep(2)
        
        # print("\n========================================")
        # print(" PRUEBA COMPLETADA CON ÉXITO")
        # print("========================================")

    except KeyboardInterrupt:
        # Esto captura si presionas Ctrl+C en la terminal para abortar
        print("\n[ALERTA] Prueba interrumpida por el usuario (Ctrl+C).")
        control_motor.limpiar_gpio()

    # finally:
    #     # El bloque 'finally' asegura que los GPIO siempre se limpien, 
    #     # sin importar si la prueba terminó bien o si hubo un error.
    #     print("Limpiando configuración de pines...")
    #     control_motor.limpiar_gpio()
    #     print("Programa terminado. Vehículo seguro.")

if __name__ == "__main__":
    ejecutar_prueba()
