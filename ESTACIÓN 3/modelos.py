# modelos.py
# Clases del diagrama UML. Cada clase se guarda en una tabla:
#   Usuario / UsuarioEmpresa -> usuarios
#   Wallet                   -> wallets
#   Contacto                 -> contactos


class Wallet:
    """Billetera. El saldo es privado y solo cambia con recargar()."""

    def __init__(self, id_wallet=None, saldo=0.0):
        self.__id_wallet = id_wallet
        self.__saldo = float(saldo)

    def consultar_id(self):
        return self.__id_wallet

    def consultar_saldo(self):
        return self.__saldo

    def recargar(self, monto):
        if self.__saldo + monto < 0:
            raise ValueError("saldo insuficiente")
        self.__saldo += monto
        return self.__saldo


class Usuario:
    """Persona duena de UNA Wallet (composicion)."""

    def __init__(self, nombre, email, id_usuario=None):
        self.id_usuario = id_usuario
        self.nombre = nombre
        self.email = email
        self.__wallet = Wallet()          # la Wallet nace con el Usuario

    def cargar_wallet(self, id_wallet, saldo):
        """Reconstruye la Wallet con los datos leidos de la base."""
        self.__wallet = Wallet(id_wallet, saldo)

    def consultar_saldo(self):
        return self.__wallet.consultar_saldo()

    def recargar_wallet(self, monto):
        if monto <= 0:
            raise ValueError("La recarga debe ser mayor que cero.")
        return self.__wallet.recargar(monto)

    def realizar_pago(self, monto):
        if monto <= 0:
            raise ValueError("El pago debe ser mayor que cero.")
        return self.__wallet.recargar(-monto)

    def consultar_nit(self):
        return None                        # una persona no tiene NIT

    def consultar_tipo(self):
        return "persona"


class UsuarioEmpresa(Usuario):
    """Empresa: hereda de Usuario y agrega el NIT."""

    def __init__(self, nombre, email, nit, id_usuario=None):
        super().__init__(nombre, email, id_usuario)
        self.__nit = nit

    def consultar_nit(self):
        return self.__nit

    def consultar_tipo(self):
        return "empresa"

    def generar_factura(self):
        return f"Factura de {self.nombre} (NIT: {self.__nit})"


class Contacto:
    """Contacto guardado por un Usuario."""

    def __init__(self, apodo, numero, id_usuario, id_contacto=None):
        if not apodo or not apodo.strip():
            raise ValueError("El apodo no puede estar vacio.")
        self.id_contacto = id_contacto
        self.apodo = apodo.strip()
        self.numero = numero
        self.id_usuario = id_usuario
