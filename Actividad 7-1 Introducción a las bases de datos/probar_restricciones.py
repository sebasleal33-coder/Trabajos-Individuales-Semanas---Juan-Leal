# probar_restricciones.py
# Demuestra que las restricciones de integridad (PK, FK, UNIQUE, CHECK) funcionan.
# Cada intento DEBE fallar y mostrar el mensaje de error de SQLite.
# Ejecutar (despues de insertar_datos.py):  python probar_restricciones.py

import sqlite3

conexion = sqlite3.connect("quantum_wallet.db")
conexion.execute("PRAGMA foreign_keys = ON")
cursor = conexion.cursor()

pruebas = [
    ("FK: wallet de un usuario que no existe",
     "INSERT INTO wallets (saldo, usuario_id) VALUES (100, 999)"),
    ("UNIQUE: segunda wallet para el mismo usuario",
     "INSERT INTO wallets (saldo, usuario_id) VALUES (10, 1)"),
    ("UNIQUE: email repetido",
     "INSERT INTO usuarios (nombre, email) VALUES ('Otro', 'juan@mail.com')"),
    ("CHECK: saldo negativo",
     "UPDATE wallets SET saldo = -5 WHERE id_wallet = 1"),
    ("CHECK: empresa sin NIT",
     "INSERT INTO usuarios (nombre, email, tipo_usuario) "
     "VALUES ('Sin NIT SAS', 'sinnit@mail.com', 'empresa')"),
]

for descripcion, sentencia in pruebas:
    try:
        cursor.execute(sentencia)
        conexion.commit()
        print(f"[NO ESPERADO] {descripcion}: se ejecutó")
    except sqlite3.IntegrityError as error:
        conexion.rollback()
        print(f"[OK] {descripcion} -> rechazado: {error}")

conexion.close()