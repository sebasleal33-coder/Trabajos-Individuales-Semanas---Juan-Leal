# banco_central.py
# Emisor de moneda de Quantum Core. Patron SINGLETON (semana 6).


class BancoCentral:
    """Por mas veces que se cree, SIEMPRE es el mismo objeto."""

    _instancia = None   # atributo estatico: guarda la unica instancia

    # No se usa __init__ para no reiniciar las reservas en cada llamada.
    def __new__(cls):
        if cls._instancia is None:
            cls._instancia = super().__new__(cls)
            cls._instancia._reservas = 0.0
        return cls._instancia

    @classmethod
    def obtener_instancia(cls):
        """Punto de acceso global a la unica instancia."""
        return cls()

    def cargar_reservas(self, valor):
        """Recupera las reservas guardadas en la base de datos."""
        if valor < 0:
            raise ValueError("Las reservas no pueden ser negativas.")
        self._reservas = float(valor)

    def emitir_moneda(self, cantidad):
        if cantidad <= 0:
            raise ValueError("La cantidad a emitir debe ser mayor que cero.")
        self._reservas += cantidad
        return self._reservas

    def consultar_reservas(self):
        return self._reservas
