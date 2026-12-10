"""Menús de consola: vista de administrador y vista de usuario."""
from .basedatos import RAIZ
from .carga_masiva import cargar_csv, generar_csv
from .excepciones import DatoInvalidoError, QuantumError
from .reportes import FORMATOS
from .lote import procesar_lote
from .repositorio import BANCOS


def pedir(texto):
    return input(f"{texto}: ").strip()


def pedir_id(texto):
    valor = pedir(texto)
    if not valor.isdigit():
        raise DatoInvalidoError("El ID debe ser un número.")
    return int(valor)


def confirmar(texto):
    return pedir(f"{texto} (s/n)").lower() == "s"


def mostrar_tabla(filas, columnas):
    if not filas:
        print("  (sin registros)")
        return
    textos = [[f"{f[c]:,}" if c in ("saldo", "monto", "comision") else str(f[c])
               for c in columnas] for f in filas]
    anchos = [max(len(c), *(len(t[i]) for t in textos)) for i, c in enumerate(columnas)]
    print("  " + " | ".join(c.upper().ljust(a) for c, a in zip(columnas, anchos)))
    print("  " + "-+-".join("-" * a for a in anchos))
    for fila in textos:
        print("  " + " | ".join(v.ljust(a) for v, a in zip(fila, anchos)))


def ejecutar_menu(titulo, opciones):
    """Muestra el menú hasta elegir 0. Los errores se informan sin cerrar el programa."""
    while True:
        print(f"\n===== {titulo} =====")
        for clave, (texto, _) in opciones.items():
            print(f"  {clave}. {texto}")
        print("  0. Cerrar sesión")
        eleccion = pedir("Opción")
        if eleccion == "0":
            return
        if eleccion not in opciones:
            print("Opción no válida.")
            continue
        try:
            opciones[eleccion][1]()
        except QuantumError as error:
            print(f"[!] {error}")
        except FileNotFoundError as error:
            print(f"[!] No se encontró el archivo: {error.filename}")


def vista_admin(servicio, admin):
    def crear():
        nit = pedir("NIT (vacío si es una persona)") or None
        nuevo = servicio.registrar_usuario(
            admin, pedir("Nombre"), pedir("Correo"), pedir("PIN de 4 dígitos"), nit=nit)
        print(f"[OK] Creado {nuevo.descripcion()} con ID {nuevo.id_usuario}")

    def listar():
        filas = servicio.ver_usuarios(admin, pedir("Buscar (vacío = todos)"))
        mostrar_tabla(filas, ["id_usuario", "nombre", "email", "tipo", "rol", "saldo"])
        print("  (máximo 20 resultados)")

    def editar():
        servicio.editar_nombre(admin, pedir_id("ID del usuario"), pedir("Nuevo nombre"))
        print("[OK] Nombre actualizado")

    def eliminar():
        id_usuario = pedir_id("ID del usuario a eliminar")
        if confirmar("Se borrarán su wallet, contactos y movimientos. ¿Seguro?"):
            servicio.eliminar_usuario(admin, id_usuario)
            print("[OK] Usuario eliminado; su saldo volvió al Banco Central")

    def recargar():
        servicio.recargar(admin, pedir_id("ID del usuario"), pedir("Monto"))
        print("[OK] Recarga realizada")

    def auditar():
        d = servicio.auditoria(admin)
        print(f"  Usuarios:    {d['usuarios']:,}")
        print(f"  Emisión:     ${d['emision']:,}")
        print(f"  Reservas:    ${d['reservas']:,}")
        print(f"  Circulante:  ${d['circulante']:,}")
        print(f"  Otros bancos:${d['externo']:,}")
        print("  Resultado:   " + ("[OK] Las cuentas cuadran" if d["cuadra"] else "[!] DESCUADRE"))

    def movimientos():
        mostrar_tabla(servicio.ver_todos_los_movimientos(admin),
                      ["id_transaccion", "nombre", "tipo", "monto", "comision", "detalle"])

    def masiva():
        ruta = pedir("Ruta del CSV (vacío = generar 1000 clientes ficticios)")
        if not ruta:
            ruta = RAIZ / "datos" / "clientes_masivos.csv"
            generar_csv(ruta)
        print("Cargando...")
        cargados, errores = cargar_csv(servicio, admin, ruta)
        print(f"[OK] {cargados:,} registros cargados, {len(errores):,} rechazados")
        for error in errores[:10]:
            print("   -", error)

    def exportar():
        formato = pedir("Formato (json/csv)").lower()
        if formato not in FORMATOS:
            raise DatoInvalidoError("Formato no disponible.")
        ruta = RAIZ / "datos" / f"reporte_usuarios.{formato}"
        filas = servicio.ver_usuarios(admin, limite=100_000)
        for fila in filas:
            del fila["pin_hash"]  # nunca se exporta información sensible
        FORMATOS[formato]().exportar(filas, ruta)
        print(f"[OK] Reporte guardado en {ruta}")

    def emitir():
        reservas = servicio.emitir_moneda(admin, pedir("Cantidad a emitir"))
        print(f"[OK] Reservas actuales: ${reservas:,}")

    def lote():
        r = procesar_lote()
        for f in r["filas"]:
            print(f"  {f['id']} {f['tipo']:8} monto ${f['monto']:,.0f}  impacto ${f['impacto']:,.0f}")
        for error in r["errores"]:
            print("  [!]", error)
        print(f"  Monto total ${r['monto_total']:,.0f} | Impacto total ${r['impacto_total']:,.0f}")

    ejecutar_menu(f"ADMINISTRADOR: {admin.nombre}", {
        "1": ("Crear usuario o empresa", crear),
        "2": ("Consultar usuarios", listar),
        "3": ("Actualizar nombre", editar),
        "4": ("Eliminar usuario", eliminar),
        "5": ("Recargar una wallet", recargar),
        "6": ("Ver movimientos", movimientos),
        "7": ("Auditoría del Banco Central", auditar),
        "8": ("Carga masiva (opcional)", masiva),
        "9": ("Exportar reporte", exportar),
        "10": ("Emitir moneda (Banco Central)", emitir),
        "11": ("Procesar Transacciones.txt (semanas 1 a 4)", lote),
    })


def vista_usuario(servicio, usuario):
    repo, yo = servicio.repo, usuario.id_usuario

    def saldo():
        print(f"  Saldo disponible: ${servicio.saldo(usuario):,}")

    def transferir():
        comision = servicio.transferir(usuario, pedir("Correo del destinatario"), pedir("Monto"))
        print(f"[OK] Transferencia realizada. Comisión: ${comision:,}")

    def enviar_contacto():
        contactos()
        comision, c = servicio.transferir_a_contacto(
            usuario, pedir_id("ID del contacto"), pedir("Monto"))
        print(f"[OK] Enviado a {c['apodo']} ({c['banco']}). Comisión: ${comision:,}")

    def retirar():
        comision = servicio.retirar(usuario, pedir("Monto"))
        print(f"[OK] Retiro realizado. Comisión: ${comision:,}")

    def movimientos():
        mostrar_tabla(repo.movimientos(yo), ["tipo", "monto", "comision", "detalle", "fecha"])

    def contactos():
        mostrar_tabla(repo.listar_contactos(yo), ["id_contacto", "nombre", "apodo", "numero", "banco"])

    def agregar():
        repo.crear_contacto(yo, pedir("Nombre"), pedir("Apodo"), pedir("Número de cuenta"),
                            pedir(f"Banco ({', '.join(BANCOS)})") or "Otro banco")
        print("[OK] Contacto agregado")

    def renombrar():
        repo.actualizar_apodo(yo, pedir_id("ID del contacto"), pedir("Nuevo apodo"))
        print("[OK] Apodo actualizado")

    def borrar():
        id_contacto = pedir_id("ID del contacto")
        if confirmar("¿Eliminar el contacto?"):
            repo.eliminar_contacto(yo, id_contacto)
            print("[OK] Contacto eliminado")

    ejecutar_menu(f"USUARIO: {usuario.descripcion()}", {
        "1": ("Consultar saldo", saldo),
        "2": ("Transferir", transferir),
        "3": ("Retirar", retirar),
        "4": ("Mis movimientos", movimientos),
        "5": ("Mis contactos", contactos),
        "6": ("Agregar contacto", agregar),
        "7": ("Cambiar apodo", renombrar),
        "8": ("Eliminar contacto", borrar),
        "9": ("Enviar a un contacto (otro banco)", enviar_contacto),
    })
