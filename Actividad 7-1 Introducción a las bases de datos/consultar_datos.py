# consultar_datos.py
# Consulta las dos tablas y las une con JOIN (usuarios.id_usuario = wallets.usuario_id).
# Ejecutar:  python consultar_datos.py

import sqlite3

conexion = sqlite3.connect("quantum_wallet.db")
cursor = conexion.cursor()

print("--- Tabla usuarios ---")
for fila in cursor.execute("SELECT * FROM usuarios"):
    print(fila)

print("\n--- Tabla wallets ---")
for fila in cursor.execute("SELECT * FROM wallets"):
    print(fila)

print("\n--- JOIN: cada usuario con su saldo ---")
consulta = """
SELECT u.id_usuario, u.nombre, u.tipo_usuario, u.nit, w.saldo
FROM usuarios u
JOIN wallets w ON w.usuario_id = u.id_usuario
"""
for fila in cursor.execute(consulta):
    print(fila)

conexion.close()