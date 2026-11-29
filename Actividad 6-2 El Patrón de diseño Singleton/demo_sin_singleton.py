# demo_sin_singleton.py
# Semana 6 - Actividad 2.
# Muestra el PROBLEMA que resuelve el Singleton: sin el, cada modulo crea
# "su propio" Banco Central y las reservas quedan desincronizadas.
#
# Para ejecutar:  python demo_sin_singleton.py


class BancoSinSingleton:
    """Banco Central SIN patron Singleton (version incorrecta, solo para la demo)."""

    def __init__(self):
        self.reservas = 0

    def emitir_moneda(self, cantidad):
        self.reservas += cantidad
        return self.reservas


if __name__ == "__main__":
    # El modulo de pagos y el modulo de emision crean cada uno su banco
    banco_pagos = BancoSinSingleton()
    banco_emision = BancoSinSingleton()

    print("Son el mismo banco?:", banco_pagos is banco_emision)   # False

    banco_pagos.emitir_moneda(1000)
    banco_emision.emitir_moneda(500)

    print("Reservas segun el modulo de pagos:", banco_pagos.reservas)        # 1000
    print("Reservas segun el modulo de emision:", banco_emision.reservas)    # 500
    print("Reservas reales que deberian existir: 1500")

    # Si se crea uno por cada pago, la memoria se llena de bancos repetidos
    bancos = [BancoSinSingleton() for _ in range(100)]
    ids_distintos = len(set(id(b) for b in bancos))
    print("Bancos distintos creados en memoria:", ids_distintos)      # 100