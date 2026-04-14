import pigpio


class ConfigServo:
    GPIO_PIN = 18               # Cambia este GPIO si usarás otro
    PULSO_MIN_US = 500
    PULSO_MAX_US = 2400
    GRADOS_CENTRO = 90
    GRADOS_MIN_PERMITIDO = 50
    GRADOS_MAX_PERMITIDO = 130


class EstadoServo:
    def __init__(self) -> None:
        self.direccion_grados = ConfigServo.GRADOS_CENTRO
        self.pulso_actual_us = 0


class ControlServo:
    def __init__(self, gpio_pin: int = ConfigServo.GPIO_PIN) -> None:
        self.gpio_pin = gpio_pin
        self.estado = EstadoServo()

        self.pi = pigpio.pi()
        if not self.pi.connected:
            raise RuntimeError(
                "No se pudo conectar con pigpio. "
                "Asegúrate de que el servicio pigpiod esté corriendo."
            )

    @staticmethod
    def constrain(valor: int, minimo: int, maximo: int) -> int:
        return max(minimo, min(valor, maximo))

    @staticmethod
    def map_value(
        x: int,
        in_min: int,
        in_max: int,
        out_min: int,
        out_max: int,
    ) -> int:
        return int((x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min)

    def grados_a_microsegundos(self, grados: int) -> int:
        grados = self.constrain(
            grados,
            ConfigServo.GRADOS_MIN_PERMITIDO,
            ConfigServo.GRADOS_MAX_PERMITIDO,
        )

        return self.map_value(
            grados,
            0,
            180,
            ConfigServo.PULSO_MIN_US,
            ConfigServo.PULSO_MAX_US,
        )

    def actualizar_direccion(self, grados: int) -> None:
        grados_recibidos = grados

        self.estado.direccion_grados = self.constrain(
            grados,
            ConfigServo.GRADOS_MIN_PERMITIDO,
            ConfigServo.GRADOS_MAX_PERMITIDO,
        )

        self.estado.pulso_actual_us = self.grados_a_microsegundos(
            self.estado.direccion_grados
        )

        self.pi.set_servo_pulsewidth(
            self.gpio_pin,
            self.estado.pulso_actual_us
        )

        print(
            f"DIR recibido: {grados_recibidos} | "
            f"aplicado: {self.estado.direccion_grados} grados | "
            f"pulso: {self.estado.pulso_actual_us} us"
        )

    def inicializar(self) -> None:
        self.actualizar_direccion(ConfigServo.GRADOS_CENTRO)
        print("Servo de direccion inicializado")

    def centrar(self) -> None:
        self.actualizar_direccion(ConfigServo.GRADOS_CENTRO)

    def detener_pwm(self) -> None:
        self.pi.set_servo_pulsewidth(self.gpio_pin, 0)
        print("PWM del servo detenido")

    def cerrar(self) -> None:
        self.detener_pwm()
        self.pi.stop()


def procesar_comando(servo: ControlServo, comando: str) -> bool:
    comando = comando.strip().upper()
    if comando.startswith("DIR:"):
        try:
            grados = int(comando[4:])
            servo.actualizar_direccion(grados)
        except ValueError:
            print("Error: el valor de DIR debe ser un entero")
        return True
    return True

