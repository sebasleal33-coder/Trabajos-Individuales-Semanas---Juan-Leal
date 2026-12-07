# main.py
# Quantum Core - Estacion 3: clases UML + base de datos integradas.
#
#   python main.py crear       -> C: crea la base desde cero con usuarios y contactos
#   python main.py leer        -> R: muestra lo guardado
#   python main.py actualizar  -> U: recarga, pago y cambio de apodo
#   python main.py borrar      -> D: borra un contacto y un usuario (cascada)
#   python main.py integridad  -> intenta datos invalidos
#   python main.py             -> todo lo anterior, en orden

import sqlite3
import sys

from banco_central import BancoCentral
from gestor_bd import GestorBD
from modelos import Contacto, Usuario, UsuarioEmpresa

gestor = GestorBD()
banco = BancoCentral.obtener_instancia()


def recargar(usuario, monto):
    """El BancoCentral emite el dinero que entra a la wallet."""
    usuario.recargar_wallet(monto)
    gestor.guardar_recarga(usuario, banco.emitir_moneda(monto))


def crear():
    print("\n=== C: CREATE ===")
    gestor.preparar(reiniciar=True)
    banco.cargar_reservas(0)
    usuarios = [
        Usuario("Juan Perez", "juan@mail.com"),
        Usuario("Ana", "ana@mail.com"),
        UsuarioEmpresa("Bancolombia", "contacto@bancolombia.com", "900123456-7"),
    ]
    for usuario, monto in zip(usuarios, (200000, 100000, 500000)):
        gestor.crear_usuario(usuario)
        recargar(usuario, monto)
        print(f"Usuario {usuario.id_usuario} creado: {usuario.nombre}")
    for apodo, numero, dueno in (("Mama", "3001112233", 1),
                                 ("Casa", "6041234567", 1),
                                 ("Nubank", "3007778899", 2)):
        contacto = gestor.crear_contacto(Contacto(apodo, numero, dueno))
        print(f"Contacto {contacto.id_contacto} creado: {apodo} (usuario {dueno})")


def leer():
    print("\n=== R: READ ===")
    for u in gestor.listar_usuarios():
        print(f"{u.id_usuario}. {u.nombre} [{u.consultar_tipo()}] "
              f"saldo: {u.consultar_saldo():,.0f}")
        for c in gestor.listar_contactos(u.id_usuario):
            print(f"     contacto {c.id_contacto}: {c.apodo} - {c.numero}")
        if isinstance(u, UsuarioEmpresa):
            print("    ", u.generar_factura())
    print(f"Reservas emitidas por el Banco Central: {banco.consultar_reservas():,.0f}")


def actualizar():
    print("\n=== U: UPDATE ===")
    juan = gestor.leer_usuario(1)
    if juan is None:
        raise ValueError("No hay datos. Ejecute primero: python main.py crear")
    recargar(juan, 50000)
    print(f"Recarga de 50,000 a {juan.nombre}. Saldo: {juan.consultar_saldo():,.0f}")
    juan.realizar_pago(30000)
    gestor.actualizar_saldo(juan)
    print(f"Pago de 30,000. Saldo: {juan.consultar_saldo():,.0f}")
    if gestor.actualizar_apodo(1, "Mamita"):
        print("Contacto 1 ahora se llama Mamita")


def borrar():
    print("\n=== D: DELETE ===")
    if gestor.borrar_contacto(2):
        print("Contacto 2 eliminado")
    else:
        print("El contacto 2 no existe")
    print("Usuario 2 antes de borrar -> wallets: %d, contactos: %d" % gestor.contar(2))
    if gestor.borrar_usuario(2):
        print("Usuario 2 eliminado")
    else:
        print("El usuario 2 no existe")
    print("Usuario 2 despues de borrar -> wallets: %d, contactos: %d" % gestor.contar(2))


def integridad():
    print("\n=== PRUEBAS DE INTEGRIDAD ===")
    pruebas = (
        ("Llave foranea: contacto de usuario inexistente",
         lambda: gestor.crear_contacto(Contacto("Fantasma", "300", 999))),
        ("Email repetido",
         lambda: gestor.crear_usuario(Usuario("Otro", "juan@mail.com"))),
        ("Pago mayor que el saldo",
         lambda: gestor.leer_usuario(1).realizar_pago(10 ** 9)),
        ("Emision negativa", lambda: banco.emitir_moneda(-1)),
    )
    for nombre, accion in pruebas:
        try:
            accion()
            print(f"[FALLO] {nombre}: fue aceptado")
        except (sqlite3.IntegrityError, ValueError, AttributeError) as error:
            print(f"[OK] {nombre}: rechazado ({error})")
    print("Singleton BancoCentral:", BancoCentral() is banco)
    print("Singleton GestorBD:", GestorBD() is gestor)


ACCIONES = {"crear": crear, "leer": leer, "actualizar": actualizar,
            "borrar": borrar, "integridad": integridad}

if __name__ == "__main__":
    pedidas = sys.argv[1:] or ["crear", "leer", "actualizar", "borrar", "leer", "integridad"]
    if any(p not in ACCIONES for p in pedidas):
        sys.exit("Opcion no valida. Use: " + " | ".join(ACCIONES))
    try:
        gestor.preparar()
        banco.cargar_reservas(gestor.leer_reservas())
        for pedida in pedidas:
            ACCIONES[pedida]()
    except (ValueError, sqlite3.Error) as error:
        sys.exit(f"Error: {error}")
