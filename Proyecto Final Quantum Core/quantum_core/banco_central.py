"""Banco Central con patrón SINGLETON: por más veces que se cree, es el mismo objeto.

Si hubiera dos bancos, cada uno creería tener sus propias reservas y se podría
gastar el mismo dinero dos veces. Las reservas se guardan en la base de datos
para que no se pierdan al cerrar el programa.
"""
from .excepciones import SaldoInsuficienteError
from .modelos import validar_monto

EMISION_INICIAL = 10_000_000_000


class BancoCentral:
    _instancia = None  # guarda la única instancia

    def __new__(cls, base=None):
        if cls._instancia is None:
            cls._instancia = super().__new__(cls)
            cls._instancia._base = None
        return cls._instancia

    def __init__(self, base=None):
        if base is not None:
            self._base = base
            if not base.consultar("SELECT id FROM banco_central"):
                base.ejecutar(
                    "INSERT INTO banco_central (id, reservas, emision) VALUES (1, ?, ?)",
                    (EMISION_INICIAL, EMISION_INICIAL))

    @classmethod
    def obtener_instancia(cls):
        """Punto de acceso global a la única instancia."""
        return cls()

    def _fila(self):
        return self._base.consultar("SELECT reservas, emision FROM banco_central")[0]

    def consultar_reservas(self):
        return self._fila()["reservas"]

    def consultar_emision(self):
        return self._fila()["emision"]

    def consultar_externo(self):
        """Dinero enviado a otros bancos."""
        return self._base.consultar("SELECT externo FROM banco_central")[0]["externo"]

    def enviar_a_otro_banco(self, monto):
        self._base.ejecutar(
            "UPDATE banco_central SET externo = externo + ? WHERE id = 1", (monto,))

    def emitir_moneda(self, cantidad):
        """Crea dinero nuevo: sube las reservas y el total emitido."""
        cantidad = validar_monto(cantidad)
        self._base.ejecutar(
            "UPDATE banco_central SET reservas = reservas + ?, emision = emision + ? "
            "WHERE id = 1", (cantidad, cantidad))
        return self.consultar_reservas()

    def entregar(self, monto):
        """Saca dinero de las reservas para ponerlo en circulación."""
        monto = validar_monto(monto)
        if not self._base.ejecutar(
                "UPDATE banco_central SET reservas = reservas - ? "
                "WHERE id = 1 AND reservas >= ?", (monto, monto)):
            raise SaldoInsuficienteError("El Banco Central no tiene reservas suficientes.")

    def recibir(self, monto):
        """Devuelve dinero a las reservas (retiros y comisiones)."""
        if monto:
            self._base.ejecutar(
                "UPDATE banco_central SET reservas = reservas + ? WHERE id = 1", (monto,))
