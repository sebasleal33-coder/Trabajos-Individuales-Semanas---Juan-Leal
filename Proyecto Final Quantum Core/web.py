"""Quantum Core en el navegador: python web.py  ->  http://127.0.0.1:5000

La web usa EXACTAMENTE las mismas clases y servicios que la consola; solo cambia
la presentación. Esa es la ventaja de separar el sistema por capas.
"""
import argparse
import io
import re
import secrets
import tempfile
import threading
from pathlib import Path

from flask import (Flask, abort, flash, g, jsonify, redirect, render_template,
                   request, send_file, session, url_for)

from quantum_core.basedatos import RAIZ, abrir_base
from quantum_core.carga_masiva import cargar_csv, generar_csv
from quantum_core.excepciones import QuantumError
from quantum_core.repositorio import BANCOS, CATEGORIAS, a_objeto
from quantum_core.semilla import sembrar
from quantum_core.servicios import ServicioQuantum
from quantum_core.lote import procesar_lote
from quantum_core.reportes import FORMATOS


def crear_app(base, motor="sqlite"):
    app = Flask(__name__)
    app.secret_key = secrets.token_hex(32)
    app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
    servicio = ServicioQuantum(base)
    sembrar(servicio)
    candado = threading.Lock()  # una petición a la vez sobre la conexión

    @app.before_request
    def preparar():
        candado.acquire()
        g.candado = True
        # Protección contra formularios enviados desde otras páginas (CSRF)
        if request.method == "POST" and request.form.get("token") != session.get("token", "-"):
            abort(400)
        session.setdefault("token", secrets.token_hex(16))
        g.usuario = None
        if session.get("id"):
            try:
                g.usuario = a_objeto(servicio.repo.fila_por_id(session["id"]))
            except QuantumError:
                session.pop("id")

    @app.teardown_request
    def liberar(_error):
        if g.pop("candado", False):
            candado.release()

    @app.template_filter("pesos")
    def pesos(valor):
        return f"$ {valor:,.0f}".replace(",", ".")

    def volver():
        return redirect(url_for("inicio"))

    @app.get("/")
    def inicio():
        u = g.usuario
        if not u:
            return render_template("portada.html")
        if not u.es_admin:
            return render_template(
                "usuario.html", motor=motor, saldo=servicio.saldo(u), bancos=BANCOS,
                factura=u.generar_factura() if u.TIPO == "EMPRESA" else None,
                contactos=servicio.repo.listar_contactos(u.id_usuario),
                movimientos=servicio.repo.movimientos(u.id_usuario))
        buscar = request.args.get("buscar", "")
        filtro = {c: request.args.get(c, "").strip()
                  for c in ("cliente", "categoria", "minimo", "maximo")}
        valores = dict(filtro)
        for campo in ("minimo", "maximo"):
            texto = filtro[campo].replace(".", "")
            if texto and not (texto.isdigit() and len(texto) <= 13):
                flash(f"El monto {campo} debe ser un número, por ejemplo 100000.", "error")
                texto = ""
            valores[campo] = int(texto) if texto else None
        usuarios = servicio.ver_usuarios(u, buscar, limite=100_000)
        if filtro["cliente"]:
            usuarios = [x for x in usuarios if x["tipo"] == filtro["cliente"]]
        return render_template(
            "admin.html", motor=motor, buscar=buscar, filtro=filtro, categorias=CATEGORIAS,
            datos=servicio.auditoria(u),
            usuarios=usuarios[:20], encontrados=len(usuarios),
            movimientos=servicio.ver_todos_los_movimientos(u, limite=25, **valores),
            por_categoria=servicio.resumen(u, "categoria", **valores),
            por_cliente=servicio.resumen(u, "cliente", **valores),
            lote=session.pop("lote", None))

    @app.get("/ingresar")
    def ingresar():
        return volver() if g.usuario else render_template("login.html")

    @app.post("/entrar")
    def entrar():
        try:
            persona = servicio.iniciar_sesion(request.form.get("email", ""),
                                              request.form.get("pin", ""))
            session["id"] = persona.id_usuario
        except QuantumError as error:
            flash(str(error), "error")
            session["correo"] = request.form.get("email", "")
            return redirect(url_for("ingresar"))
        return volver()

    @app.post("/salir")
    def salir():
        session.clear()
        return volver()

    # ---------- Acciones: una función por operación ----------
    def crear(u, f):
        servicio.registrar_usuario(u, f["nombre"], f["email"], f["pin"], nit=f["nit"].strip() or None)
        return "Usuario creado."

    def editar(u, f):
        servicio.editar_nombre(u, int(f["id"]), f["nombre"])
        return "Nombre actualizado."

    def eliminar(u, f):
        servicio.eliminar_usuario(u, int(f["id"]))
        return "Usuario eliminado; su saldo volvió al Banco Central."

    def recargar(u, f):
        servicio.recargar(u, int(f["id"]), f["monto"])
        return "Recarga realizada."

    def emitir(u, f):
        servicio.emitir_moneda(u, f["monto"])
        return "Moneda emitida."

    def masiva(u, f):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "carga.csv"
            archivo = request.files.get("archivo")
            if archivo and archivo.filename:
                archivo.save(ruta)
            else:
                generar_csv(ruta)
            try:
                cargados, errores = cargar_csv(servicio, u, ruta)
            except UnicodeDecodeError:
                raise QuantumError("El archivo debe ser un CSV en formato UTF-8.")
        for error in errores[:5]:
            flash(error, "error")
        return f"{cargados} registros cargados y {len(errores)} rechazados."

    def lote(u, f):
        servicio.auditoria(u)  # exige administrador
        session["lote"] = procesar_lote()
        return "Archivo procesado y guardado en JSON."

    def transferir(u, f):
        comision = servicio.transferir(u, f["email"], f["monto"])
        return f"Transferencia realizada. Comisión: {pesos(comision)}"

    def retirar(u, f):
        comision = servicio.retirar(u, f["monto"])
        return f"Retiro realizado. Comisión: {pesos(comision)}"

    def enviar_contacto(u, f):
        comision, c = servicio.transferir_a_contacto(u, int(f["id"]), f["monto"])
        return (f"Transferencia interbancaria enviada a {c['apodo']} ({c['banco']}). "
                f"Comisión: {pesos(comision)}")

    def contacto_nuevo(u, f):
        servicio.repo.crear_contacto(u.id_usuario, f["nombre"], f["apodo"], f["numero"],
                                     f.get("banco", "Otro banco"))
        return "Contacto agregado."

    def contacto_editar(u, f):
        servicio.repo.actualizar_apodo(u.id_usuario, int(f["id"]), f["apodo"])
        return "Apodo actualizado."

    def contacto_borrar(u, f):
        servicio.repo.eliminar_contacto(u.id_usuario, int(f["id"]))
        return "Contacto eliminado."

    acciones = {a.__name__: a for a in (
        crear, editar, eliminar, recargar, emitir, masiva, lote,
        transferir, retirar, enviar_contacto, contacto_nuevo, contacto_editar, contacto_borrar)}

    @app.post("/accion/<nombre>")
    def accion(nombre):
        if not g.usuario or nombre not in acciones:
            abort(404)
        try:
            flash(acciones[nombre](g.usuario, request.form), "ok")
        except QuantumError as error:
            senalar(nombre, str(error))
        except (ValueError, KeyError):
            senalar(nombre, "Revisa los datos del formulario.")
        return volver()

    def senalar(accion, mensaje):
        """Guarda dónde ocurrió el error para marcarlo en la página."""
        texto = mensaje.lower()
        pistas = [("correo", "email"), ("pin", "pin"), ("nit", "nit"), ("apodo", "apodo"),
                  ("número de cuenta", "numero"), ("el número", "numero"), ("nombre", "nombre"),
                  ("banco de la lista", "banco"), ("monto", "monto"), ("saldo", "monto"),
                  ("pesos", "monto")]
        campo = next((c for palabra, c in pistas if re.search(rf"\b{palabra}\b", texto)), "")
        mensaje = re.sub(r"(?<=\d),(?=\d{3})", ".", mensaje)  # miles con punto
        flash(mensaje, "error")
        session["fallo"] = {
            "accion": accion, "mensaje": mensaje, "campo": campo,
            "id": request.form.get("id", ""),
            "valores": {k: v for k, v in request.form.items() if k not in ("token", "pin", "id")}}

    @app.get("/exportar/<formato>")
    def exportar(formato):
        """Descarga de reportes: un formato nuevo solo necesita otra clase (OCP)."""
        if not g.usuario or not g.usuario.es_admin or formato not in FORMATOS:
            abort(403)
        filas = servicio.ver_usuarios(g.usuario, limite=100_000)
        for fila in filas:
            del fila["pin_hash"]  # nunca se exporta información sensible
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / f"usuarios.{formato}"
            FORMATOS[formato]().exportar(filas, ruta)
            contenido = ruta.read_bytes()
        return send_file(io.BytesIO(contenido), as_attachment=True,
                         download_name=f"usuarios.{formato}")

    @app.get("/api/movimientos")
    def api_movimientos():
        """Los datos en formato JSON (serialización)."""
        if not g.usuario:
            abort(401)
        filas = servicio.repo.movimientos(None if g.usuario.es_admin else g.usuario.id_usuario)
        return jsonify([dict(f, fecha=str(f["fecha"])) for f in filas])

    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--motor", choices=["sqlite", "postgres"], default="sqlite")
    motor = parser.parse_args().motor
    base = abrir_base(motor)
    crear_app(base, motor).run(host="127.0.0.1", port=5000)
