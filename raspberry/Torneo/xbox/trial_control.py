import evdev

# Ruta al control que acabamos de confirmar
path_control = '/dev/input/event2' 

# Buscamos el dispositivo correcto (normalmente event2 o event0 es el control)
# Evitamos el js0 porque evdev prefiere los archivos 'event'
devices = [evdev.InputDevice(path) for path in evdev.list_devices()]
control = None

for device in devices:
    # Filtramos para encontrar el control de Xbox
    if "Xbox Wireless Controller" in device.name:
        control = device
        print(f"¡Control encontrado! -> {device.path}, {device.name}")
        break

if control is None:
    print("No se encontró un control de Xbox conectado.")
    exit()

print("==================================================")
print(" PRESIONA BOTONES O MUEVE LOS JOYSTICKS (Ctrl+C para salir)")
print("==================================================")

try:
    for event in control.read_loop():
        # Evitamos imprimir eventos de sincronización vacíos
        if event.type != evdev.ecodes.EV_SYN:
            print(evdev.categorize(event))
except KeyboardInterrupt:
    print("\nSaliendo...")
