"""Clases del dominio: Wallet, Usuario y UsuarioEmpresa.

Conceptos del núcleo que se ven aquí:
  * Encapsulamiento: el saldo es privado y solo cambia con métodos que validan.
  * Composición:     cada Usuario crea y contiene su propia Wallet.
  * Herencia:        UsuarioEmpresa es un Usuario con NIT.
  * Polimorfismo:    cada tipo de usuario calcula su comisión a su manera.
"""
from .diseno_pilares_poo import COMISION_FIJA_DEBITO
from .excepciones import DatoInvalidoError, SaldoInsuficienteError


MONTO_MAXIMO = 1_000_000_000_000


def validar_monto(monto):
    """Convierte el monto a entero (pesos) y exige que sea positivo."""
    try:
        valor = int(str(monto).strip())
    except ValueError:
        raise DatoInvalidoError(f"'{monto}' no es un número entero de pesos.")
    if valor <= 0:
        raise DatoInvalidoError("El monto debe ser mayor que cero.")
    if valor > MONTO_MAXIMO:
        raise DatoInvalidoError("El monto supera el máximo permitido.")
    return valor


class Wallet:
    """Billetera digital. Solo existe como parte de un Usuario."""

    def __init__(self, saldo=0):
        if saldo < 0:
            raise DatoInvalidoError("El saldo inicial no puede ser negativo.")
        self.__saldo = saldo

    def consultar_saldo(self):
        return self.__saldo

    def recargar(self, monto):
        self.__saldo += validar_monto(monto)
        return self.__saldo

    def retirar(self, monto):
        monto = validar_monto(monto)
        if monto > self.__saldo:
            raise SaldoInsuficienteError(
                f"Saldo insuficiente: tienes ${self.__saldo:,} y necesitas ${monto:,}.")
        self.__saldo -= monto
        return self.__saldo


class Usuario:
    """Persona natural."""

    TIPO = "PERSONA"
    COMISION_FIJA = COMISION_FIJA_DEBITO  # la misma comisión de débito de la semana 3

    def __init__(self, nombre, email, saldo=0, rol="USUARIO", id_usuario=None):
        nombre, email = nombre.strip(), email.strip().lower()
        if not nombre:
            raise DatoInvalidoError("El nombre es obligatorio.")
        if "@" not in email or "." not in email.split("@")[-1]:
            raise DatoInvalidoError(f"Correo no válido: '{email}'.")
        if rol not in ("ADMIN", "USUARIO"):
            raise DatoInvalidoError(f"Rol desconocido: {rol}.")
        self.id_usuario = id_usuario
        self.nombre = nombre
        self.email = email
        self.rol = rol
        self.__wallet = Wallet(saldo)  # composición: la Wallet nace con el Usuario

    def consultar_saldo(self):
        return self.__wallet.consultar_saldo()

    def recargar_wallet(self, monto):
        return self.__wallet.recargar(monto)

    def realizar_pago(self, monto):
        return self.__wallet.retirar(monto)

    @property
    def es_admin(self):
        return self.rol == "ADMIN"

    @property
    def nit(self):
        return None

    def calcular_comision(self, monto):
        return self.COMISION_FIJA

    def descripcion(self):
        return f"{self.nombre} (persona)"


class UsuarioEmpresa(Usuario):
    """Empresa: hereda de Usuario y agrega el NIT."""

    TIPO = "EMPRESA"
    TASA_COMISION = 4  # por mil

    def __init__(self, nombre, email, nit, saldo=0, rol="USUARIO", id_usuario=None):
        super().__init__(nombre, email, saldo, rol, id_usuario)
        if not str(nit or "").strip():
            raise DatoInvalidoError("Una empresa debe tener NIT.")
        self.__nit = str(nit).strip()

    @property
    def nit(self):
        return self.__nit

    def calcular_comision(self, monto):
        return monto * self.TASA_COMISION // 1000

    def descripcion(self):
        return f"{self.nombre} (empresa, NIT {self.nit})"

    def generar_factura(self):
        return f"Factura de {self.nombre} (NIT: {self.nit})"
