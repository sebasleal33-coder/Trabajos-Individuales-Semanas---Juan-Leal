"""CRUD: este es el único módulo que escribe SQL sobre usuarios y contactos.

También convierte filas de la base de datos en objetos de Python y viceversa.
"""
import re

from .excepciones import DatoInvalidoError, NoEncontradoError
from .modelos import Usuario, UsuarioEmpresa

CONSULTA_USUARIO = """
SELECT u.id_usuario, u.nombre, u.email, u.tipo, u.nit, u.rol, u.pin_hash,
       w.id_wallet, w.saldo
FROM usuarios u JOIN wallets w ON w.id_usuario = u.id_usuario
"""


DESDE_MOVIMIENTOS = ("FROM transacciones t JOIN wallets w ON w.id_wallet = t.id_wallet "
                     "JOIN usuarios u ON u.id_usuario = w.id_usuario")


def a_objeto(fila):
    """Fila de la base de datos -> objeto Usuario o UsuarioEmpresa."""
    datos = dict(nombre=fila["nombre"], email=fila["email"], saldo=fila["saldo"],
                 rol=fila["rol"], id_usuario=fila["id_usuario"])
    if fila["tipo"] == "EMPRESA":
        return UsuarioEmpresa(nit=fila["nit"], **datos)
    return Usuario(**datos)


def validar_apodo(apodo):
    apodo = (apodo or "").strip()
    if not 1 <= len(apodo) <= 30:
        raise DatoInvalidoError("El apodo debe tener entre 1 y 30 caracteres.")
    return apodo


def validar_numero(numero):
    """Opcional: de 3 a 15 dígitos, con '+' al inicio si se desea."""
    limpio = re.sub(r"[\s\-]", "", numero or "")
    if limpio and not re.fullmatch(r"\+?\d{3,15}", limpio):
        raise DatoInvalidoError(f"El número '{numero}' no es válido.")
    return limpio or None


BANCOS = ["Bancolombia", "Davivienda", "Banco de Bogotá", "Nequi", "Nubank", "Otro banco"]
CATEGORIAS = ["RECARGA", "TRANSFERENCIA", "INTERBANCARIA", "RETIRO", "CARGA MASIVA"]


class Repositorio:
    def __init__(self, base):
        self.base = base

    # ---------- Usuarios ----------
    def crear_usuario(self, usuario, pin_hash):
        if self.fila_por_email(usuario.email):
            raise DatoInvalidoError(f"El correo {usuario.email} ya está registrado.")
        with self.base.transaccion():  # usuario y wallet se crean juntos
            usuario.id_usuario = self.base.insertar(
                "INSERT INTO usuarios (nombre, email, tipo, nit, rol, pin_hash) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (usuario.nombre, usuario.email, usuario.TIPO, usuario.nit,
                 usuario.rol, pin_hash), "id_usuario")
            self.base.ejecutar("INSERT INTO wallets (id_usuario, saldo) VALUES (?, ?)",
                               (usuario.id_usuario, usuario.consultar_saldo()))
        return usuario

    def fila_por_email(self, email):
        filas = self.base.consultar(CONSULTA_USUARIO + " WHERE u.email = ?",
                                    (email.strip().lower(),))
        return filas[0] if filas else None

    def fila_por_id(self, id_usuario):
        filas = self.base.consultar(CONSULTA_USUARIO + " WHERE u.id_usuario = ?",
                                    (id_usuario,))
        if not filas:
            raise NoEncontradoError(f"No existe el usuario {id_usuario}.")
        return filas[0]

    def listar_usuarios(self, buscar="", limite=20):
        patron = f"%{buscar.strip().lower()}%"
        return self.base.consultar(
            CONSULTA_USUARIO + " WHERE lower(u.nombre) LIKE ? OR u.email LIKE ? "
            "ORDER BY u.id_usuario LIMIT ?", (patron, patron, limite))

    def actualizar_nombre(self, id_usuario, nombre):
        if not nombre.strip():
            raise DatoInvalidoError("El nombre es obligatorio.")
        if not self.base.ejecutar("UPDATE usuarios SET nombre = ? WHERE id_usuario = ?",
                                  (nombre.strip(), id_usuario)):
            raise NoEncontradoError(f"No existe el usuario {id_usuario}.")

    def eliminar_usuario(self, id_usuario):
        """ON DELETE CASCADE borra también su wallet, contactos y movimientos."""
        self.base.ejecutar("DELETE FROM usuarios WHERE id_usuario = ?", (id_usuario,))

    # ---------- Contactos ----------
    def crear_contacto(self, id_usuario, nombre, apodo, numero="", banco="Otro banco"):
        nombre, apodo = nombre.strip(), validar_apodo(apodo)
        numero = validar_numero(numero)
        if not nombre:
            raise DatoInvalidoError("El nombre es obligatorio.")
        if banco not in BANCOS:
            raise DatoInvalidoError("Selecciona un banco de la lista.")
        if any(c["apodo"].lower() == apodo.lower() for c in self.listar_contactos(id_usuario)):
            raise DatoInvalidoError(f"Ya tienes un contacto con el apodo '{apodo}'.")
        return self.base.insertar(
            "INSERT INTO contactos (id_usuario, nombre, apodo, numero, banco) "
            "VALUES (?, ?, ?, ?, ?)",
            (id_usuario, nombre, apodo, numero, banco), "id_contacto")

    def listar_contactos(self, id_usuario):
        return self.base.consultar(
            "SELECT id_contacto, nombre, apodo, numero, banco FROM contactos "
            "WHERE id_usuario = ? ORDER BY id_contacto", (id_usuario,))

    def actualizar_apodo(self, id_usuario, id_contacto, apodo):
        apodo = validar_apodo(apodo)
        if any(c["apodo"].lower() == apodo.strip().lower() and c["id_contacto"] != id_contacto
               for c in self.listar_contactos(id_usuario)):
            raise DatoInvalidoError(f"Ya tienes un contacto con el apodo '{apodo}'.")
        # El filtro por id_usuario impide modificar contactos de otra persona
        if not self.base.ejecutar(
                "UPDATE contactos SET apodo = ? WHERE id_contacto = ? AND id_usuario = ?",
                (apodo.strip(), id_contacto, id_usuario)):
            raise NoEncontradoError("Ese contacto no existe en tu lista.")

    def eliminar_contacto(self, id_usuario, id_contacto):
        if not self.base.ejecutar(
                "DELETE FROM contactos WHERE id_contacto = ? AND id_usuario = ?",
                (id_contacto, id_usuario)):
            raise NoEncontradoError("Ese contacto no existe en tu lista.")

    # ---------- Movimientos ----------
    def movimientos(self, id_usuario=None, limite=15, cliente="", categoria="",
                    minimo=None, maximo=None):
        """Lista movimientos aplicando solo los filtros que lleguen con valor."""
        condiciones, parametros = self._filtros(id_usuario, cliente, categoria, minimo, maximo)
        return self.base.consultar(
            "SELECT t.id_transaccion, u.nombre, u.tipo AS cliente, t.categoria, t.tipo, "
            "t.monto, t.comision, t.detalle, t.fecha " + DESDE_MOVIMIENTOS +
            condiciones + " ORDER BY t.id_transaccion DESC LIMIT ?", parametros + [limite])

    def totales(self, grupo, cliente="", categoria="", minimo=None, maximo=None):
        """Suma por categoría o por tipo de cliente, para las gráficas."""
        columna = {"categoria": "t.categoria", "cliente": "u.tipo"}[grupo]
        condiciones, parametros = self._filtros(None, cliente, categoria, minimo, maximo)
        return self.base.consultar(
            f"SELECT {columna} AS nombre, COUNT(*) AS cantidad, SUM(t.monto) AS total "
            + DESDE_MOVIMIENTOS + condiciones + f" GROUP BY {columna} ORDER BY total DESC",
            parametros)

    @staticmethod
    def _filtros(id_usuario, cliente, categoria, minimo, maximo):
        reglas = [("w.id_usuario = ?", id_usuario), ("u.tipo = ?", cliente),
                  ("t.categoria = ?", categoria), ("t.monto >= ?", minimo),
                  ("t.monto <= ?", maximo)]
        activas = [(c, v) for c, v in reglas if v not in (None, "")]
        texto = " WHERE " + " AND ".join(c for c, _ in activas) if activas else ""
        return texto, [v for _, v in activas]
