"""Capa de persistencia.

BaseDatos define QUÉ se puede hacer; BaseSQLite y BasePostgres definen CÓMO.
Agregar otro motor no obliga a modificar el resto del sistema (principio
Abierto/Cerrado).

Las consultas usan parámetros (?), nunca texto pegado, para evitar inyección SQL.
"""
import os
import sqlite3
from abc import ABC, abstractmethod
from contextlib import contextmanager
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario {pk},
    nombre     TEXT NOT NULL,
    email      TEXT NOT NULL UNIQUE,
    tipo       TEXT NOT NULL CHECK (tipo IN ('PERSONA','EMPRESA')),
    nit        TEXT,
    rol        TEXT NOT NULL CHECK (rol IN ('ADMIN','USUARIO')),
    pin_hash   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS wallets (
    id_wallet  {pk},
    id_usuario INTEGER NOT NULL UNIQUE
               REFERENCES usuarios(id_usuario) ON DELETE CASCADE,
    saldo      BIGINT NOT NULL DEFAULT 0 CHECK (saldo >= 0)
);
CREATE TABLE IF NOT EXISTS contactos (
    id_contacto {pk},
    id_usuario  INTEGER NOT NULL
                REFERENCES usuarios(id_usuario) ON DELETE CASCADE,
    nombre      TEXT NOT NULL,
    apodo       TEXT NOT NULL,
    numero      TEXT,
    banco       TEXT NOT NULL DEFAULT 'Otro banco',
    UNIQUE (id_usuario, apodo)
);
CREATE TABLE IF NOT EXISTS transacciones (
    id_transaccion {pk},
    id_wallet   INTEGER NOT NULL
                REFERENCES wallets(id_wallet) ON DELETE CASCADE,
    tipo        TEXT NOT NULL CHECK (tipo IN ('CREDITO','DEBITO')),
    monto       BIGINT NOT NULL CHECK (monto > 0),
    comision    BIGINT NOT NULL DEFAULT 0 CHECK (comision >= 0),
    detalle     TEXT NOT NULL,
    categoria   TEXT NOT NULL DEFAULT 'OTRO',
    fecha       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS banco_central (
    id       INTEGER PRIMARY KEY CHECK (id = 1),
    reservas BIGINT NOT NULL CHECK (reservas >= 0),
    emision  BIGINT NOT NULL,
    externo  BIGINT NOT NULL DEFAULT 0
);
"""


class BaseDatos(ABC):
    """Contrato común de los motores."""

    TIPO_PK = ""

    def __init__(self, conexion):
        self.conexion = conexion
        self._nivel = 0  # permite anidar bloques 'transaccion'

    @abstractmethod
    def _sql(self, consulta):
        """Adapta la consulta al motor."""

    @contextmanager
    def transaccion(self):
        """Todo o nada: si algo falla se deshacen todos los cambios (rollback)."""
        self._nivel += 1
        try:
            yield
        except BaseException:
            self._nivel -= 1
            if self._nivel == 0:
                self.conexion.rollback()
            raise
        self._nivel -= 1
        if self._nivel == 0:
            self.conexion.commit()

    def ejecutar(self, consulta, parametros=()):
        """INSERT, UPDATE o DELETE. Devuelve cuántas filas cambió."""
        with self.transaccion():
            cursor = self.conexion.cursor()
            cursor.execute(self._sql(consulta), parametros)
            return cursor.rowcount

    def insertar(self, consulta, parametros, columna_id):
        """INSERT que devuelve la llave primaria generada."""
        with self.transaccion():
            cursor = self.conexion.cursor()
            cursor.execute(self._sql(f"{consulta} RETURNING {columna_id}"), parametros)
            return cursor.fetchone()[0]

    def consultar(self, consulta, parametros=()):
        """SELECT. Devuelve una lista de diccionarios."""
        with self.transaccion():
            cursor = self.conexion.cursor()
            cursor.execute(self._sql(consulta), parametros)
            columnas = [c[0] for c in cursor.description]
            return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]

    def crear_tablas(self):
        with self.transaccion():
            for sentencia in ESQUEMA.format(pk=self.TIPO_PK).split(";"):
                if sentencia.strip():
                    self.conexion.cursor().execute(sentencia)

        self._actualizar_columnas()

    def _actualizar_columnas(self):
        """Agrega columnas nuevas a una base creada con una versión anterior."""
        nuevas = [("contactos", "banco", "TEXT NOT NULL DEFAULT 'Otro banco'"),
                  ("transacciones", "categoria", "TEXT NOT NULL DEFAULT 'OTRO'"),
                  ("banco_central", "externo", "BIGINT NOT NULL DEFAULT 0"),
                  ("contactos", "numero", "TEXT")]
        for tabla, columna, tipo in nuevas:
            try:
                self.consultar(f"SELECT {columna} FROM {tabla} LIMIT 1")
            except Exception:
                self.ejecutar(f"ALTER TABLE {tabla} ADD COLUMN {columna} {tipo}")

    def cerrar(self):
        self.conexion.close()


class BaseSQLite(BaseDatos):
    TIPO_PK = "INTEGER PRIMARY KEY AUTOINCREMENT"

    def __init__(self, ruta=None):
        # check_same_thread=False: la web usa la conexión desde varios hilos (con candado)
        conexion = sqlite3.connect(ruta or RAIZ / "datos" / "quantum_wallet.db",
                                   check_same_thread=False)
        conexion.execute("PRAGMA foreign_keys = ON")  # activa las llaves foráneas
        super().__init__(conexion)

    def _sql(self, consulta):
        return consulta


class BasePostgres(BaseDatos):
    TIPO_PK = "SERIAL PRIMARY KEY"

    def __init__(self, url):
        import psycopg  # solo se necesita si se usa PostgreSQL
        super().__init__(psycopg.connect(url))

    def _sql(self, consulta):
        return consulta.replace("?", "%s")


def abrir_base(motor=None):
    """Crea el motor elegido: 'sqlite' (por defecto) o 'postgres' (Docker)."""
    motor = motor or os.getenv("QC_MOTOR", "sqlite")
    if motor == "postgres":
        base = BasePostgres(os.getenv(
            "QC_POSTGRES_URL",
            "postgresql://quantum:quantum_demo@localhost:5433/quantum_core"))
    elif motor == "sqlite":
        base = BaseSQLite()
    else:
        raise ValueError(f"Motor desconocido: {motor}")
    base.crear_tablas()
    return base
