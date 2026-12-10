"""Carga masiva opcional desde CSV.

Cada fila se procesa por separado con try-except: una fila dañada se reporta
y la carga continúa con la siguiente.
"""
import csv
import random

from .excepciones import QuantumError

COLUMNAS = ["nombre", "email", "nit", "saldo_inicial"]


def generar_csv(ruta, cantidad=1000, errores=5, semilla=2026):
    """Crea un archivo de datos FICTICIOS, con algunas filas dañadas a propósito."""
    azar = random.Random(semilla)
    nombres = ["Ana", "Luis", "Marta", "Carlos", "Sofía", "Andrés", "Laura", "Mateo",
               "Valentina", "Diego", "Camila", "Jorge"]
    apellidos = ["Gómez", "Pérez", "Restrepo", "Ríos", "Marín", "Zapata", "Cano",
                 "Muñoz", "Ortiz", "Vélez"]
    danadas = [
        ["Sin Correo", "correo-malo", "", "50000"],
        ["Saldo Negativo", "negativo@demo.co", "", "-2000"],
        ["Saldo Texto", "texto@demo.co", "", "mil pesos"],
        ["", "sinnombre@demo.co", "", "1000"],
        ["Repetido", "cliente1@demo.co", "", "1000"],
    ]
    with open(ruta, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(COLUMNAS)
        for i in range(1, cantidad + 1):
            if i % 10 == 0:  # una de cada diez es empresa
                nombre = f"{azar.choice(apellidos)} {i} S.A.S."
                nit = f"900{i:06d}-{azar.randint(0, 9)}"
            else:
                nombre = f"{azar.choice(nombres)} {azar.choice(apellidos)}"
                nit = ""
            escritor.writerow([nombre, f"cliente{i}@demo.co", nit,
                               azar.randrange(10_000, 2_000_000, 1_000)])
        escritor.writerows(danadas[:errores])


def cargar_csv(servicio, actor, ruta, pin_temporal="0000"):
    """Devuelve (cantidad cargada, lista de errores)."""
    cargados, errores = 0, []
    with open(ruta, newline="", encoding="utf-8-sig") as archivo:
        lector = csv.DictReader(archivo)
        if not lector.fieldnames or not set(COLUMNAS) <= set(lector.fieldnames):
            return 0, [f"El archivo debe tener las columnas: {', '.join(COLUMNAS)}"]
        for numero, fila in enumerate(lector, start=2):
            try:
                with servicio.base.transaccion():
                    nuevo = servicio.registrar_usuario(
                        actor, fila["nombre"] or "", fila["email"] or "",
                        pin_temporal, nit=(fila["nit"] or "").strip() or None)
                    saldo = (fila["saldo_inicial"] or "0").strip()
                    if saldo != "0":
                        servicio.recargar(actor, nuevo.id_usuario, saldo, "Carga masiva", "CARGA MASIVA")
                cargados += 1
            except QuantumError as error:
                errores.append(f"Línea {numero}: {error}")
    return cargados, errores
