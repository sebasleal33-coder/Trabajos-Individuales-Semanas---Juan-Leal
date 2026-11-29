# banco_central.py
# Semana 6 - Actividad 2: Patron de diseno SINGLETON.
# Fintech Quantum Core: el Banco Central debe existir UNA sola vez en todo el sistema.
# Si cada modulo creara su propio banco, las reservas quedarian desincronizadas
# y se gastaria memoria de mas.
#
# Para ejecutar:  python banco_central.py


class BancoCentral:
    """Singleton: por mas veces que se cree, SIEMPRE es el mismo objeto."""

    # Atributo de CLASE (estatico): guarda la unica instancia.
    # Lleva guion bajo (privado por convencion) para no tocarlo desde afuera.
    # En el UML se dibuja SUBRAYADO por ser estatico.
    _instancia = None

    # __new__ se ejecuta ANTES que __init__ y es quien CREA el objeto.
    # Si ya existe una instancia se devuelve esa; si no, se crea una sola vez.
    # No se usa __init__ a proposito: se ejecutaria en cada BancoCentral()
    # y reiniciaria las reservas a cero.
    def __new__(cls):
        if cls._instancia is None:
            print("Creando el Banco Central por unica vez...")
            cls._instancia = super().__new__(cls)
            cls._instancia._reservas = 0   # dato global: se inicia una sola vez
        return cls._instancia

    # Punto de acceso global a la unica instancia (tambien estatico).
    @classmethod
    def obtener_instancia(cls):
        return cls()

    # Unica forma de aumentar las reservas del sistema (con validacion).
    def emitir_moneda(self, cantidad):
        if cantidad <= 0:
            raise ValueError("La cantidad a emitir debe ser mayor que cero.")
        self._reservas += cantidad
        return self._reservas

    # Las reservas se consultan por aqui; no se modifican desde afuera.
    def consultar_reservas(self):
        return self._reservas


# ============================================================
# Demostracion: aunque creemos "varios", es el MISMO objeto
# ============================================================
if __name__ == "__main__":
    banco_a = BancoCentral()
    banco_b = BancoCentral()
    banco_c = BancoCentral.obtener_instancia()

    print("id(banco_a):", id(banco_a))
    print("id(banco_b):", id(banco_b))
    print("id(banco_c):", id(banco_c))
    print("banco_a es banco_b?:", banco_a is banco_b)   # True
    print("banco_a es banco_c?:", banco_a is banco_c)   # True

    # Aunque intentemos crear 100 en un bucle, siempre es la misma instancia:
    ultimo = None
    for _ in range(100):
        ultimo = BancoCentral()
    print("El #100 es el mismo?:", ultimo is banco_a)    # True

    # Como son el mismo objeto, las reservas se comparten:
    banco_a.emitir_moneda(1000)
    banco_b.emitir_moneda(500)
    print("Reservas totales (compartidas):", banco_c.consultar_reservas())   # 1500

    # Proteccion de los datos: no se acepta emitir una cantidad invalida
    try:
        banco_a.emitir_moneda(-200)
    except ValueError as error:
        print("Error controlado:", error)

    print("Reservas finales:", banco_a.consultar_reservas())   # 1500