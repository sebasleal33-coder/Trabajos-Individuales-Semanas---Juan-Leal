"""Quantum Core - punto de entrada.

Uso:
    python main.py                     (SQLite, archivo local)
    python main.py --motor postgres    (PostgreSQL en Docker)
"""
import argparse
import sys

from quantum_core.basedatos import abrir_base
from quantum_core.excepciones import QuantumError
from quantum_core.semilla import sembrar
from quantum_core.servicios import ServicioQuantum
from quantum_core.vistas import pedir, vista_admin, vista_usuario


def main():
    parser = argparse.ArgumentParser(description="Quantum Core")
    parser.add_argument("--motor", choices=["sqlite", "postgres"])
    argumentos = parser.parse_args()

    try:
        base = abrir_base(argumentos.motor)
    except Exception as error:  # sin base de datos no se puede continuar
        sys.exit(f"No fue posible abrir la base de datos: {error}\n"
                 "Si usas PostgreSQL, ejecuta primero: docker compose up -d")

    servicio = ServicioQuantum(base)
    sembrar(servicio)
    try:
        while True:
            print("\n=== QUANTUM CORE ===  (deja el correo vacío para salir)")
            email = pedir("Correo")
            if not email:
                break
            try:
                persona = servicio.iniciar_sesion(email, pedir("PIN"))
            except QuantumError as error:
                print(f"[!] {error}")
                continue
            (vista_admin if persona.es_admin else vista_usuario)(servicio, persona)
    except (KeyboardInterrupt, EOFError):
        print()
    finally:
        base.cerrar()
    print("Hasta pronto.")


if __name__ == "__main__":
    main()
