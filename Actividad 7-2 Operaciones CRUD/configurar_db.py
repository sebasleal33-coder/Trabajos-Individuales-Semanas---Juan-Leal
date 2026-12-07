# configurar_db.py
# Actividad 1 - Introduccion a las bases de datos (Quantum Wallet)
# Crea el archivo quantum_wallet.db con las tablas usuarios y wallets.
# Ejecutar:  python configurar_db.py

import sqlite3

# Se crea el archivo quantum_wallet.db (si no existe)
conexion = sqlite3.connect("quantum_wallet.db")

# SQLite no verifica las llaves foraneas por defecto: hay que activarlas
conexion.execute("PRAGMA foreign_keys = ON")

# El cursor es quien ejecuta las sentencias SQL
cursor = conexion.cursor()

# Definimos la estructura de las tablas (el mismo contenido de esquema.sql)
script_tablas = """
CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario   INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre       TEXT NOT NULL,
    email        TEXT UNIQUE NOT NULL,
    nit          TEXT,
    tipo_usuario TEXT NOT NULL DEFAULT 'persona'
                 CHECK (tipo_usuario IN ('persona', 'empresa')),
    CHECK (
        (tipo_usuario = 'empresa' AND nit IS NOT NULL) OR
        (tipo_usuario = 'persona' AND nit IS NULL)
    )
);

CREATE TABLE IF NOT EXISTS wallets (
    id_wallet  INTEGER PRIMARY KEY AUTOINCREMENT,
    saldo      REAL NOT NULL DEFAULT 0.0 CHECK (saldo >= 0),
    usuario_id INTEGER NOT NULL UNIQUE,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id_usuario)
        ON DELETE CASCADE
);
"""

# Ejecutamos el script
cursor.executescript(script_tablas)
print("Tablas creadas con éxito.")

# Guardar los cambios físicamente
conexion.commit()

# Cerrar la comunicación con la base de datos
conexion.close()
print("Conexión cerrada.")