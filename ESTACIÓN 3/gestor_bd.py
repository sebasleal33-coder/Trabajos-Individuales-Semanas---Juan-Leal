# gestor_bd.py
# Unico punto de acceso a quantum_wallet.db. Patron SINGLETON.
# Aqui viven las llaves primarias, las foraneas y el CRUD.

import os
import sqlite3

from modelos import Contacto, Usuario, UsuarioEmpresa

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "quantum_wallet.db")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario   INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre       TEXT NOT NULL,
    email        TEXT UNIQUE NOT NULL,
    nit          TEXT,
    tipo_usuario TEXT NOT NULL DEFAULT 'persona'
                 CHECK (tipo_usuario IN ('persona', 'empresa')),
    CHECK ((tipo_usuario = 'empresa' AND nit IS NOT NULL) OR
           (tipo_usuario = 'persona' AND nit IS NULL))
);
CREATE TABLE IF NOT EXISTS wallets (
    id_wallet  INTEGER PRIMARY KEY AUTOINCREMENT,
    saldo      REAL NOT NULL DEFAULT 0.0 CHECK (saldo >= 0),
    usuario_id INTEGER NOT NULL UNIQUE,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id_usuario) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS contactos (
    id_contacto INTEGER PRIMARY KEY AUTOINCREMENT,
    apodo       TEXT NOT NULL CHECK (length(trim(apodo)) > 0),
    numero      TEXT,
    id_usuario  INTEGER NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario) ON DELETE CASCADE,
    UNIQUE (id_usuario, apodo)
);
CREATE TABLE IF NOT EXISTS banco_central (
    id_banco INTEGER PRIMARY KEY CHECK (id_banco = 1),
    reservas REAL NOT NULL DEFAULT 0.0 CHECK (reservas >= 0)
);
INSERT OR IGNORE INTO banco_central (id_banco, reservas) VALUES (1, 0.0);
"""


class GestorBD:
    """Una sola conexion para todo el sistema."""

    _instancia = None

    def __new__(cls):
        if cls._instancia is None:
            cls._instancia = super().__new__(cls)
            cls._instancia._con = sqlite3.connect(RUTA)
            # SQLite no revisa las llaves foraneas si no se activan
            cls._instancia._con.execute("PRAGMA foreign_keys = ON")
        return cls._instancia

    def preparar(self, reiniciar=False):
        """Crea las tablas. Con reiniciar=True empieza desde cero."""
        if reiniciar:
            # primero las tablas hijas, despues la tabla padre
            for tabla in ("contactos", "wallets", "usuarios", "banco_central"):
                self._con.execute(f"DROP TABLE IF EXISTS {tabla}")
        self._con.executescript(ESQUEMA)
        self._con.commit()

    # ---------- CREATE ----------
    def crear_usuario(self, usuario):
        """Guarda el usuario y su wallet en una sola transaccion."""
        with self._con:                      # commit o rollback automatico
            cursor = self._con.execute(
                "INSERT INTO usuarios (nombre, email, nit, tipo_usuario) "
                "VALUES (?, ?, ?, ?)",
                (usuario.nombre, usuario.email,
                 usuario.consultar_nit(), usuario.consultar_tipo()))
            usuario.id_usuario = cursor.lastrowid
            cursor = self._con.execute(
                "INSERT INTO wallets (saldo, usuario_id) VALUES (?, ?)",
                (usuario.consultar_saldo(), usuario.id_usuario))
            usuario.cargar_wallet(cursor.lastrowid, usuario.consultar_saldo())
        return usuario

    def crear_contacto(self, contacto):
        with self._con:
            cursor = self._con.execute(
                "INSERT INTO contactos (apodo, numero, id_usuario) VALUES (?, ?, ?)",
                (contacto.apodo, contacto.numero, contacto.id_usuario))
        contacto.id_contacto = cursor.lastrowid
        return contacto

    # ---------- READ ----------
    def leer_usuario(self, id_usuario):
        """Devuelve un objeto Usuario o UsuarioEmpresa (o None)."""
        fila = self._con.execute(
            "SELECT u.nombre, u.email, u.nit, u.tipo_usuario, w.id_wallet, w.saldo "
            "FROM usuarios u JOIN wallets w ON w.usuario_id = u.id_usuario "
            "WHERE u.id_usuario = ?", (id_usuario,)).fetchone()
        if fila is None:
            return None
        nombre, email, nit, tipo, id_wallet, saldo = fila
        if tipo == "empresa":
            usuario = UsuarioEmpresa(nombre, email, nit, id_usuario)
        else:
            usuario = Usuario(nombre, email, id_usuario)
        usuario.cargar_wallet(id_wallet, saldo)
        return usuario

    def listar_usuarios(self):
        ids = self._con.execute("SELECT id_usuario FROM usuarios ORDER BY id_usuario")
        return [self.leer_usuario(i) for (i,) in ids.fetchall()]

    def listar_contactos(self, id_usuario):
        filas = self._con.execute(
            "SELECT apodo, numero, id_usuario, id_contacto FROM contactos "
            "WHERE id_usuario = ? ORDER BY id_contacto", (id_usuario,)).fetchall()
        return [Contacto(*fila) for fila in filas]

    def leer_reservas(self):
        return self._con.execute(
            "SELECT reservas FROM banco_central WHERE id_banco = 1").fetchone()[0]

    # ---------- UPDATE ----------
    def actualizar_saldo(self, usuario):
        with self._con:
            self._con.execute("UPDATE wallets SET saldo = ? WHERE usuario_id = ?",
                              (usuario.consultar_saldo(), usuario.id_usuario))

    def guardar_recarga(self, usuario, reservas):
        """Saldo y reservas se guardan juntos: o los dos o ninguno."""
        with self._con:
            self._con.execute("UPDATE wallets SET saldo = ? WHERE usuario_id = ?",
                              (usuario.consultar_saldo(), usuario.id_usuario))
            self._con.execute("UPDATE banco_central SET reservas = ? WHERE id_banco = 1",
                              (reservas,))

    def actualizar_apodo(self, id_contacto, apodo):
        with self._con:
            cursor = self._con.execute(
                "UPDATE contactos SET apodo = ? WHERE id_contacto = ?",
                (apodo, id_contacto))
        return cursor.rowcount == 1

    # ---------- DELETE ----------
    def borrar_contacto(self, id_contacto):
        with self._con:
            cursor = self._con.execute(
                "DELETE FROM contactos WHERE id_contacto = ?", (id_contacto,))
        return cursor.rowcount == 1

    def borrar_usuario(self, id_usuario):
        """La wallet y los contactos se borran solos (ON DELETE CASCADE)."""
        with self._con:
            cursor = self._con.execute(
                "DELETE FROM usuarios WHERE id_usuario = ?", (id_usuario,))
        return cursor.rowcount == 1

    def contar(self, id_usuario):
        """Cuantas wallets y contactos tiene un usuario."""
        wallets = self._con.execute(
            "SELECT COUNT(*) FROM wallets WHERE usuario_id = ?", (id_usuario,)).fetchone()[0]
        contactos = self._con.execute(
            "SELECT COUNT(*) FROM contactos WHERE id_usuario = ?", (id_usuario,)).fetchone()[0]
        return wallets, contactos
