from huskylib import HuskyLensLibrary
import time

print("Conectando con HuskyLens...")

# 1. Inicializamos la comunicación
camara = HuskyLensLibrary("I2C", "", address=0x32)

# 2. Verificamos conexión
if camara.knock() == "Knock Recieved":
    print("¡Conexión I2C exitosa!")
else:
    print("Error de conexión.")
    exit()

# 3. Forzamos a la cámara al modo "Object Tracking" desde el código
# (Usando la revelación que encontraste en la línea 56)
print("Configurando modo de Rastreo de Objetos...")
camara.algorthim("ALGORITHM_OBJECT_TRACKING")
time.sleep(1) # Le damos un segundo a la cámara para cambiar de modo

print("Iniciando escáner (Presiona Ctrl+C para salir)...")
print("-" * 50)

while True:
    try:
        # 4. Usamos la función correcta que descubriste (línea 274)
        objetos = camara.requestAll()
        
        # Si la lista no está vacía (es decir, sí encontró algo)
        if objetos:
            for obj in objetos:
                # obj es un objeto de la clase Block (línea 78)
                print(f"Objeto ID: {obj.ID} | X: {obj.x} | Y: {obj.y} | Ancho: {obj.width}")
        else:
            print("Pista despejada...")
            
        time.sleep(0.5) # Pausa medio segundo
        
    except KeyboardInterrupt:
        print("\nSaliendo del programa...")
        break