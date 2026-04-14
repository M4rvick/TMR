#!/bin/bash

LAPTOP_IP="172.26.161.71"
PUERTO_VIDEO=5000
PUERTO_COMANDOS=5001
RECEPTOR_SCRIPT=/home/cybertruck4/Torneo/autopilot/receptor_comandos.py


limpiar() {
    kill $PID_RECEPTOR $PID_CAMARA 2>/dev/null
    wait $PID_RECEPTOR $PID_CAMARA 2>/dev/null
    echo "Sistema detenido."
    exit 0
}


trap limpiar SIGINT SIGTERM

# Iniciar receptor de comandos esto va a ser para controlar los servos
echo "Iniciando receptor de comandos UDP en puerto $PUERTO_COMANDOS..."
python3 "$RECEPTOR_SCRIPT" & 
PID_RECEPTOR=$!

# Delay para que el receptor se inicialice
sleep 1

# Iniciar camara y enviar video a la laptop
echo "Iniciando envío de video a $LAPTOP_IP:$PUERTO_VIDEO..."
rpicam-vid -t 0 --inline --width 640 --height 360 --framerate 30 \
    --bitrate 500000 --codec h264 --profile baseline \
    --autofocus-mode manual --lens-position 1.2 --vflip \
    -o "udp://$LAPTOP_IP:$PUERTO_VIDEO" &
PID_CAMARA=$!

echo "Sistema corriendo. Presiona Ctrl+C para detener."

# Esperar a que los procesos terminen (nunca lo haran a menos que fallen o los detengan)
wait $PID_RECEPTOR $PID_CAMARA
