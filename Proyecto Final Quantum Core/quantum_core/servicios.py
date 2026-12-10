"""Reglas del negocio y permisos.

Las vistas (menús) no escriben SQL: el dinero y las operaciones de administrador
pasan por aquí, así los permisos se cumplen sin importar desde dónde se llame.
"""
import time
from datetime import datetime

from .banco_central import BancoCentral
from .excepciones import (DatoInvalidoError, NoEncontradoError,
                          PermisoDenegadoError, SaldoInsuficienteError)
from .modelos import Usuario, UsuarioEmpresa, validar_monto
from .repositorio import Repositorio, a_objeto
from .seguridad import proteger_pin, verificar_pin


SEGUNDOS_BLOQUEO = 60


class ServicioQuantum:
    def __init__(self, base):
        self.base = base
        self.repo = Repositorio(base)
        self.banco = BancoCentral(base)
        self._fallos = {}  # correo -> (intentos fallidos, hora del último)

    # ---------- Acceso ----------
    def iniciar_sesion(self, email, pin):
        correo = email.strip().lower()
        intentos, ultimo = self._fallos.get(correo, (0, 0))
        if intentos >= 3:
            if time.time() - ultimo < SEGUNDOS_BLOQUEO:
                raise PermisoDenegadoError(
                    "Cuenta bloqueada por 3 intentos fallidos. Espera un minuto.")
            intentos = 0
        fila = self.repo.fila_por_email(correo)
        if not fila or not verificar_pin(pin, fila["pin_hash"]):
            self._fallos[correo] = (intentos + 1, time.time())
            raise PermisoDenegadoError("Correo o PIN incorrectos.")
        self._fallos.pop(correo, None)
        return a_objeto(fila)

    def _exigir_admin(self, actor):
        if not a_objeto(self.repo.fila_por_id(actor.id_usuario)).es_admin:
            raise PermisoDenegadoError("Solo el administrador puede hacer esto.")

    # ---------- Solo administrador ----------
    def registrar_usuario(self, actor, nombre, email, pin, nit=None, rol="USUARIO"):
        self._exigir_admin(actor)
        if nit:
            nuevo = UsuarioEmpresa(nombre, email, nit, rol=rol)
        else:
            nuevo = Usuario(nombre, email, rol=rol)
        return self.repo.crear_usuario(nuevo, proteger_pin(pin))

    def eliminar_usuario(self, actor, id_usuario):
        self._exigir_admin(actor)
        if actor.id_usuario == id_usuario:
            raise PermisoDenegadoError("No puedes eliminar tu propia cuenta.")
        with self.base.transaccion():
            saldo = self.repo.fila_por_id(id_usuario)["saldo"]
            self.banco.recibir(saldo)  # el dinero no desaparece
            self.repo.eliminar_usuario(id_usuario)

    def editar_nombre(self, actor, id_usuario, nombre):
        self._exigir_admin(actor)
        self.repo.actualizar_nombre(id_usuario, nombre)

    def ver_usuarios(self, actor, buscar="", limite=20):
        self._exigir_admin(actor)
        return self.repo.listar_usuarios(buscar, limite)

    def ver_todos_los_movimientos(self, actor, **filtros):
        self._exigir_admin(actor)
        return self.repo.movimientos(**filtros)

    def recargar(self, actor, id_usuario, monto, detalle="Recarga", categoria="RECARGA"):
        """El administrador pone dinero del Banco Central en una wallet."""
        self._exigir_admin(actor)
        monto = validar_monto(monto)
        with self.base.transaccion():
            fila = self.repo.fila_por_id(id_usuario)
            self.banco.entregar(monto)
            self._abonar(fila["id_wallet"], monto, detalle, categoria)

    def emitir_moneda(self, actor, cantidad):
        self._exigir_admin(actor)
        return self.banco.emitir_moneda(cantidad)

    def resumen(self, actor, grupo, **filtros):
        """Totales para las gráficas del administrador."""
        self._exigir_admin(actor)
        return self.repo.totales(grupo, **filtros)

    def auditoria(self, actor):
        """Integridad: emisión = reservas + wallets + enviado a otros bancos."""
        self._exigir_admin(actor)
        resumen = self.base.consultar(
            "SELECT COUNT(*) AS usuarios, COALESCE(SUM(saldo), 0) AS circulante FROM wallets")[0]
        datos = {"usuarios": resumen["usuarios"],
                 "emision": self.banco.consultar_emision(),
                 "reservas": self.banco.consultar_reservas(),
                 "circulante": int(resumen["circulante"]),
                 "externo": self.banco.consultar_externo()}
        datos["cuadra"] = datos["emision"] == (
            datos["reservas"] + datos["circulante"] + datos["externo"])
        return datos

    # ---------- Operaciones del usuario ----------
    def _abonar(self, id_wallet, monto, detalle, categoria):
        self.base.ejecutar("UPDATE wallets SET saldo = saldo + ? WHERE id_wallet = ?",
                           (monto, id_wallet))
        self._registrar(id_wallet, "CREDITO", monto, 0, detalle, categoria)

    def _debitar(self, id_wallet, monto, comision, detalle, categoria):
        total = monto + comision
        # La condición saldo >= ? hace imposible quedar en negativo
        if not self.base.ejecutar(
                "UPDATE wallets SET saldo = saldo - ? WHERE id_wallet = ? AND saldo >= ?",
                (total, id_wallet, total)):
            raise SaldoInsuficienteError(
                f"Saldo insuficiente: necesitas ${total:,} (incluye comisión ${comision:,}).")
        self._registrar(id_wallet, "DEBITO", monto, comision, detalle, categoria)

    def _registrar(self, id_wallet, tipo, monto, comision, detalle, categoria):
        self.base.ejecutar(
            "INSERT INTO transacciones (id_wallet, tipo, monto, comision, detalle, "
            "categoria, fecha) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (id_wallet, tipo, monto, comision, detalle, categoria,
             datetime.now().isoformat(sep=" ", timespec="seconds")))  # hora local

    def _cobrar(self, usuario, monto):
        """El objeto calcula su comisión (polimorfismo) y valida su saldo."""
        fila = self.repo.fila_por_id(usuario.id_usuario)
        persona = a_objeto(fila)
        comision = persona.calcular_comision(monto)
        persona.realizar_pago(monto + comision)
        return fila, comision

    def retirar(self, usuario, monto):
        monto = validar_monto(monto)
        with self.base.transaccion():
            fila, comision = self._cobrar(usuario, monto)
            self._debitar(fila["id_wallet"], monto, comision, "Retiro", "RETIRO")
            self.banco.recibir(monto + comision)
        return comision

    def transferir(self, usuario, email_destino, monto):
        monto = validar_monto(monto)
        with self.base.transaccion():  # débito y abono: los dos o ninguno
            destino = self.repo.fila_por_email(email_destino)
            if not destino:
                raise NoEncontradoError(f"No existe una cuenta con el correo '{email_destino}'.")
            if destino["id_usuario"] == usuario.id_usuario:
                raise DatoInvalidoError("No puedes transferirte a tu propio correo.")
            origen, comision = self._cobrar(usuario, monto)
            self._debitar(origen["id_wallet"], monto, comision,
                          f"Transferencia a {destino['nombre']}", "TRANSFERENCIA")
            self._abonar(destino["id_wallet"], monto,
                         f"Transferencia de {origen['nombre']}", "TRANSFERENCIA")
            self.banco.recibir(comision)
        return comision

    def transferir_a_contacto(self, usuario, id_contacto, monto):
        """Transferencia interbancaria (simulada) a un contacto propio."""
        monto = validar_monto(monto)
        with self.base.transaccion():
            contacto = next((c for c in self.repo.listar_contactos(usuario.id_usuario)
                             if c["id_contacto"] == id_contacto), None)
            if not contacto:
                raise NoEncontradoError("Ese contacto no existe en tu lista.")
            if not contacto["numero"]:
                raise DatoInvalidoError("Este contacto no tiene número de cuenta.")
            origen, comision = self._cobrar(usuario, monto)
            self._debitar(origen["id_wallet"], monto, comision,
                          f"A {contacto['apodo']} - {contacto['banco']} {contacto['numero']}",
                          "INTERBANCARIA")
            self.banco.enviar_a_otro_banco(monto)
            self.banco.recibir(comision)
        return comision, contacto

    def saldo(self, usuario):
        return self.repo.fila_por_id(usuario.id_usuario)["saldo"]
