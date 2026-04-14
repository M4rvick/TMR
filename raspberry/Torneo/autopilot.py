import sys
import time
import threading

sys.path.append('/home/cybertruck4/Torneo/vision')
sys.path.append('/home/cybertruck4/Torneo/motor')

from huskylib import HuskyLensLibrary
import control_motor as coche

# --- LA "PIZARRA" DE COMUNICACIÓN ENTRE HILOS ---
velocidad_objetivo = 60
velocidad_actual = 60
freno_emergencia = False
sistema_activo = True  # Bandera para apagar los hilos limpiamente

# --- EL HILO DEL MOTOR (Se ejecuta en paralelo) ---
def control_traccion():
    global velocidad_actual, velocidad_objetivo, freno_emergencia, sistema_activo
    
    print("[HILO MOTOR] Iniciado y a la espera de órdenes...")
    while sistema_activo:
        if freno_emergencia:
            if velocidad_actual != 0:
                coche.frenar("instant")
                velocidad_actual = 0
            time.sleep(0.01) # Espera inactiva
            continue
            
        # Si necesitamos acelerar suavemente
        if velocidad_actual < velocidad_objetivo:
            velocidad_actual += 5
            coche.acelerar(velocidad_actual)
            time.sleep(0.05) # Pausa que NO afecta a la cámara
            
        # Si necesitamos frenar suavemente (Precaución)
        elif velocidad_actual > velocidad_objetivo:
            velocidad_actual -= 5
            coche.acelerar(velocidad_actual)
            time.sleep(0.05) # Pausa que NO afecta a la cámara
            
        else:
            # Si ya estamos a la velocidad deseada, descansamos el procesador
            time.sleep(0.01)

# --- INICIALIZACIÓN ---
print("Inicializando sistemas de los CyberDrivers...")
camara = HuskyLensLibrary("I2C", "", address=0x32)

if camara.knock() == "Knock Recieved":
    print("HuskyLens: OK")
else:
    print("Error: No se detecta la cámara.")
    exit()

camara.algorthim("ALGORITHM_OBJECT_CLASSIFICATION")
time.sleep(1)

#motor en segundo plano
hilo_motor = threading.Thread(target=control_traccion)
hilo_motor.start()

# main thread
try:
    print("\n¡Pista libre! Iniciando marcha...")
    print("-" * 50)
    
    while True:
        objetos = camara.requestAll()
        señal_detectada = False
        
        if objetos:
            for obj in objetos:
                if obj.ID == 1: # Señal de ALTO
                    señal_detectada = True
                    ancho = obj.width
                    
                    if ancho >= 100: # Umbral crítico
                        freno_emergencia = True
                        velocidad_objetivo = 0
                        print(f"[VISIÓN] ¡ALTO INMINENTE! (Ancho: {ancho}px)")
                    else:
                        freno_emergencia = False
                        velocidad_objetivo = 30 # Ordenamos al otro hilo que baje a 30
                        print(f"[VISIÓN] Aproximación. Reduciendo a 30% (Ancho: {ancho}px)")
                        
        if not señal_detectada:
            freno_emergencia = False
            velocidad_objetivo = 60 # Ordenamos al otro hilo que suba a 60
            
        time.sleep(0.05) # Ciclo rápido de la cámara

except KeyboardInterrupt:
    print("\n[SISTEMA] Piloto automático desactivado por el usuario.")

finally:
    # Apagamos todo limpiamente
    sistema_activo = False # Rompe el ciclo del hilo secundario
    hilo_motor.join()      # Esperamos a que el hilo termine
    coche.frenar("instant")
    coche.limpiar_gpio()
    print("Sistemas apagados de forma segura.")