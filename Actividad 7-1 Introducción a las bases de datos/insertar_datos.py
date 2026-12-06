# insertar_datos.py
# Paso 8: inserciones de prueba en las tablas usuarios y wallets.
# Ejecutar (despues de configurar_db.py):  python insertar_datos.py

import sqlite3

conexion = sqlite3.connect("quantum_wallet.db")
conexion.execute("PRAGMA foreign_keys = ON")
cursor = conexion.cursor()


def insertar_usuario_con_wallet(nombre, email, saldo_inicial, nit=None):
    """Inserta un usuario y su wallet. Si el email ya existe, avisa y sigue."""
    tipo = "empresa" if nit else "persona"
    try:
        cursor.execute(
            "INSERT INTO usuarios (nombre, email, nit, tipo_usuario) "
            "VALUES (?, ?, ?, ?)",
            (nombre, email, nit, tipo),
        )
        id_nuevo = cursor.lastrowid  # PK generada automaticamente
        cursor.execute(
            "INSERT INTO wallets (saldo, usuario_id) VALUES (?, ?)",
            (saldo_inicial, id_nuevo),
        )
        conexion.commit()
        print(f"Usuario insertado correctamente: {nombre} (id {id_nuevo}).")
    except sqlite3.IntegrityError:
        conexion.rollback()
        print(f"El usuario ya existe (el email {email} es UNICO).")


# Persona del ejemplo de la guia
insertar_usuario_con_wallet("Juan Perez", "juan@mail.com", 50000.50)
# Personas y empresa tomadas de usuarios.py
insertar_usuario_con_wallet("Ana", "ana@mail.com", 70000.0)
insertar_usuario_con_wallet(
    "Bancolombia", "contacto@bancolombia.com", 300000.0, nit="900123456-7"
)

conexion.close()