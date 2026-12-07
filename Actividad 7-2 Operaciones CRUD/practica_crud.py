# practica_crud.py
# =============================================================================
# Fundamentos de Software - Semana 7
# Actividad 2: Operaciones CRUD (Create, Read, Update, Delete) en Quantum Core
#
# Crea y administra una tercera tabla, 'contactos', vinculada a los usuarios
# de la base de datos quantum_wallet.db (tablas 'usuarios' y 'wallets' de la
# actividad anterior) SIN modificar la estructura de esas dos tablas.
#
# Requisito previo: tener quantum_wallet.db en esta misma carpeta
# (se genera con:  python configurar_db.py).
#
# Uso:
#   python practica_crud.py              -> flujo completo: C, R, U, D, R y pruebas
#   python practica_crud.py preparar     -> deja la tabla contactos vacía (ANTES)
#   python practica_crud.py create       -> C: inserta los contactos
#   python practica_crud.py read         -> R: muestra los contactos del usuario 1
#   python practica_crud.py update       -> U: cambia el apodo del contacto 1
#   python practica_crud.py delete       -> D: elimina el contacto 2
#   python practica_crud.py validar      -> pruebas de seguridad y validación
# =============================================================================

import os
import re
import sqlite3
import sys
from contextlib import contextmanager

# La ruta se calcula a partir de la ubicación de este archivo: así el programa
# funciona igual si se ejecuta desde VS Code, desde la terminal o desde otra
# carpeta (no depende del "directorio actual").
CARPETA = os.path.dirname(os.path.abspath(__file__))
RUTA = os.path.join(CARPETA, "quantum_wallet.db")

# Reglas de validación (se definen una sola vez para poder ajustarlas fácil).
LONGITUD_MAX_APODO = 30
PATRON_NUMERO = re.compile(r"^\+?\d{3,15}$")  # 3 a 15 dígitos, '+' opcional


# =============================================================================
# 1. INFRAESTRUCTURA: conexión segura a Quantum Core
# =============================================================================
@contextmanager
def conexion():
    """Abre la base de datos de Quantum Core y garantiza su cierre.

    - Activa las claves foráneas (en SQLite vienen DESACTIVADAS por defecto en
      cada conexión; sin esto la base de datos aceptaría contactos de usuarios
      que no existen).
    - Si todo sale bien confirma los cambios (commit); si algo falla los
      revierte (rollback), de modo que la base nunca queda a medias.
    """
    if not os.path.exists(RUTA):
        raise FileNotFoundError(
            "No se encontró quantum_wallet.db en esta carpeta. "
            "Ejecuta primero:  python configurar_db.py"
        )
    con = sqlite3.connect(RUTA)
    con.execute("PRAGMA foreign_keys = ON;")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def verificar_quantum_core(con):
    """Comprueba que existan las tablas base de Quantum Core (usuarios, wallets).

    La tabla 'contactos' depende de 'usuarios'; si esa tabla no existe, es
    mejor detenerse con un mensaje claro que fallar a mitad del proceso.
    """
    faltantes = []
    for tabla in ("usuarios", "wallets"):
        fila = con.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?;",
            (tabla,),
        ).fetchone()
        if fila is None:
            faltantes.append(tabla)
    if faltantes:
        raise RuntimeError(
            "Faltan tablas de Quantum Core: " + ", ".join(faltantes)
            + ". Ejecuta primero:  python configurar_db.py"
        )


# =============================================================================
# 2. VALIDACIONES (seguridad de los datos de entrada)
# =============================================================================
def validar_apodo(apodo):
    """Devuelve el apodo limpio o lanza ValueError si no es válido."""
    if not isinstance(apodo, str) or not apodo.strip():
        raise ValueError("El apodo no puede estar vacío.")
    apodo = apodo.strip()
    if len(apodo) > LONGITUD_MAX_APODO:
        raise ValueError(
            f"El apodo supera los {LONGITUD_MAX_APODO} caracteres permitidos."
        )
    return apodo


def validar_numero(numero):
    """Devuelve el número limpio (o None si no se envía) o lanza ValueError."""
    if numero is None:
        return None
    limpio = re.sub(r"[\s\-]", "", str(numero))  # quita espacios y guiones
    if not PATRON_NUMERO.match(limpio):
        raise ValueError(
            f"El número '{numero}' no es válido (use de 3 a 15 dígitos)."
        )
    return limpio


def usuario_existe(con, id_usuario):
    """True si el usuario existe en la tabla usuarios de Quantum Core."""
    fila = con.execute(
        "SELECT 1 FROM usuarios WHERE id_usuario = ?;", (id_usuario,)
    ).fetchone()
    return fila is not None


# =============================================================================
# 3. TABLA CONTACTOS
# =============================================================================
def crear_tabla_contactos(reiniciar=False):
    """Crea la tabla contactos, vinculada (FK) a usuarios.

    Parámetros:
        reiniciar: si es True elimina SOLO la tabla contactos y la crea de
                   nuevo, vacía y con los ids desde 1. Sirve para repetir el
                   ejercicio. Las tablas usuarios y wallets no se tocan.
    """
    with conexion() as con:
        verificar_quantum_core(con)
        if reiniciar:
            con.execute("DROP TABLE IF EXISTS contactos;")
        con.execute("""
            CREATE TABLE IF NOT EXISTS contactos (
                id_contacto INTEGER PRIMARY KEY AUTOINCREMENT,
                apodo       TEXT    NOT NULL CHECK (length(trim(apodo)) > 0),
                numero      TEXT,
                id_usuario  INTEGER NOT NULL,
                FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
                    ON DELETE CASCADE,
                UNIQUE (id_usuario, apodo)
            );
        """)
    print("Tabla 'contactos' lista" + (" (reiniciada y vacía)." if reiniciar else "."))


# =============================================================================
# 4. OPERACIONES CRUD
# =============================================================================

# ---------- C : CREATE ----------
def crear_contactos(contactos):
    """C - Create: inserta varios contactos en una sola transacción.

    Parámetros:
        contactos: lista de tuplas (apodo, numero, id_usuario).

    Todo o nada: si un solo contacto es inválido, no se inserta ninguno.
    Devuelve la cantidad de registros insertados.
    """
    with conexion() as con:
        limpios = []
        for apodo, numero, id_usuario in contactos:
            if not usuario_existe(con, id_usuario):
                raise ValueError(f"El usuario {id_usuario} no existe en Quantum Core.")
            limpios.append((validar_apodo(apodo), validar_numero(numero), id_usuario))
        # executemany + parámetros (?) : rápido y a prueba de inyección SQL.
        try:
            con.executemany(
                "INSERT INTO contactos (apodo, numero, id_usuario) VALUES (?, ?, ?);",
                limpios,
            )
        except sqlite3.IntegrityError:
            raise ValueError(
                "Ya existe un contacto con ese apodo para el mismo usuario."
            ) from None
    print(f"C - Create: {len(limpios)} contactos insertados.")
    return len(limpios)


# ---------- R : READ ----------
def leer_contactos(id_usuario):
    """R - Read: busca y muestra en consola todos los contactos de un usuario.

    Devuelve la lista de filas (id_contacto, apodo, numero).
    """
    with conexion() as con:
        filas = con.execute(
            "SELECT id_contacto, apodo, numero FROM contactos "
            "WHERE id_usuario = ? ORDER BY id_contacto;",
            (id_usuario,),
        ).fetchall()
    print(f"R - Read: contactos del usuario {id_usuario} ({len(filas)} encontrados):")
    for fila in filas:
        print("   ", fila)
    return filas


def buscar_contactos(id_usuario, texto):
    """R (extra) - Busca los contactos de un usuario cuyo apodo contiene 'texto'.

    El texto viaja como parámetro, no pegado a la consulta: si alguien escribe
    algo como  ' OR '1'='1  se busca literalmente ese texto y no se ejecuta.
    """
    with conexion() as con:
        filas = con.execute(
            "SELECT id_contacto, apodo, numero FROM contactos "
            "WHERE id_usuario = ? AND apodo LIKE ? ORDER BY id_contacto;",
            (id_usuario, f"%{texto}%"),
        ).fetchall()
    print(f"R - Búsqueda de '{texto}' en el usuario {id_usuario}: {len(filas)} resultado(s).")
    for fila in filas:
        print("   ", fila)
    return filas


# ---------- U : UPDATE ----------
def actualizar_apodo(id_contacto, nuevo_apodo):
    """U - Update: cambia el apodo de UN contacto.

    El WHERE por id_contacto evita cambiar todos los registros. Se revisa
    rowcount para saber si el contacto existía realmente.
    Devuelve True si se actualizó, False si el contacto no existe.
    """
    nuevo_apodo = validar_apodo(nuevo_apodo)
    with conexion() as con:
        try:
            cursor = con.execute(
                "UPDATE contactos SET apodo = ? WHERE id_contacto = ?;",
                (nuevo_apodo, id_contacto),
            )
        except sqlite3.IntegrityError:
            raise ValueError(
                f"Ya existe otro contacto llamado '{nuevo_apodo}' para ese usuario."
            ) from None
    if cursor.rowcount == 0:
        print(f"U - Update: no existe el contacto {id_contacto}; no se cambió nada.")
        return False
    print(f"U - Update: el contacto {id_contacto} ahora se llama '{nuevo_apodo}'.")
    return True


# ---------- D : DELETE ----------
def borrar_contacto(id_contacto):
    """D - Delete: elimina UN contacto por su id (nunca la tabla completa).

    Devuelve True si se eliminó, False si el contacto no existe.
    """
    with conexion() as con:
        cursor = con.execute(
            "DELETE FROM contactos WHERE id_contacto = ?;", (id_contacto,)
        )
    if cursor.rowcount == 0:
        print(f"D - Delete: no existe el contacto {id_contacto}; no se borró nada.")
        return False
    print(f"D - Delete: contacto {id_contacto} eliminado correctamente.")
    return True


# =============================================================================
# 5. PASOS DE LA ACTIVIDAD Y PRUEBAS DE VALIDACIÓN
# =============================================================================
def paso_create():
    """Inserta 5 contactos para el usuario 1 (+1 del usuario 2 si existe)."""
    crear_tabla_contactos()  # por si todavía no se ejecutó 'preparar'
    contactos = [
        ("Mama", "3001112233", 1),
        ("Casa", "6041234567", 1),
        ("Trabajo", "3009998877", 1),
        ("Mejor amigo", "3005556644", 1),
        ("Emergencias", "123", 1),
    ]
    # Un contacto del usuario 2 demuestra que el Read filtra por usuario.
    # Solo se agrega si ese usuario existe en Quantum Core.
    with conexion() as con:
        if usuario_existe(con, 2):
            contactos.append(("Nubank", "3007778899", 2))
        else:
            print("Aviso: el usuario 2 no existe; se insertan solo los del usuario 1.")
    crear_contactos(contactos)


def probar_validaciones():
    """Intenta operaciones inválidas y muestra que Quantum Core las rechaza."""
    print("\n--- Pruebas de seguridad y validación ---")
    pruebas = [
        ("Apodo vacío", lambda: crear_contactos([("   ", "3001112233", 1)])),
        ("Número con letras", lambda: crear_contactos([("Pepe", "abc123", 1)])),
        ("Usuario inexistente (999)", lambda: crear_contactos([("Fantasma", "3001112233", 999)])),
        ("Apodo repetido (Mamita)", lambda: crear_contactos([("Mamita", "3001112233", 1)])),
    ]
    for nombre, accion in pruebas:
        try:
            accion()
            print(f"   [FALLO] '{nombre}' fue aceptado y no debía serlo.")
        except ValueError as error:
            print(f"   [OK] {nombre}: rechazado -> {error}")
    # Update y Delete sobre un id que no existe no deben afectar a nadie.
    actualizar_apodo(999, "Nadie")
    borrar_contacto(999)
    # Intento de inyección SQL: se trata como texto normal y no encuentra nada.
    buscar_contactos(1, "' OR '1'='1")


def flujo_completo():
    """Ejecuta la actividad completa: C, R, U, D y R final, más las pruebas."""
    crear_tabla_contactos(reiniciar=True)
    paso_create()                       # C
    leer_contactos(1)                   # R
    buscar_contactos(1, "ma")           # R (extra)
    actualizar_apodo(1, "Mamita")       # U
    borrar_contacto(2)                  # D
    print("\nEstado final de la tabla contactos:")
    leer_contactos(1)                   # R de nuevo, para ver el resultado
    probar_validaciones()


ACCIONES = {
    "todo": flujo_completo,
    "preparar": lambda: crear_tabla_contactos(reiniciar=True),
    "create": paso_create,
    "read": lambda: leer_contactos(1),
    "update": lambda: actualizar_apodo(1, "Mamita"),
    "delete": lambda: borrar_contacto(2),
    "validar": probar_validaciones,
}


if __name__ == "__main__":
    accion = sys.argv[1] if len(sys.argv) > 1 else "todo"
    if accion not in ACCIONES:
        print("Opción no válida. Use: " + " | ".join(ACCIONES))
        sys.exit(1)
    try:
        ACCIONES[accion]()
    except (FileNotFoundError, RuntimeError, ValueError, sqlite3.Error) as error:
        print(f"Error: {error}")
        sys.exit(1)