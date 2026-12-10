"""Datos de demostración. Se crean solo si la base está vacía."""
from .modelos import Usuario, UsuarioEmpresa
from .seguridad import proteger_pin


def sembrar(servicio):
    if servicio.repo.listar_usuarios(limite=1):
        return
    with servicio.base.transaccion():
        admin = servicio.repo.crear_usuario(
            Usuario("Administrador", "admin@quantum.co", rol="ADMIN"), proteger_pin("1234"))
        ana = servicio.repo.crear_usuario(
            Usuario("Ana Gómez", "ana@quantum.co"), proteger_pin("1111"))
        empresa = servicio.repo.crear_usuario(
            UsuarioEmpresa("TechNova S.A.S.", "pagos@technova.co", "900123456-7"),
            proteger_pin("2222"))
        servicio.recargar(admin, ana.id_usuario, 500_000, "Saldo inicial")
        servicio.recargar(admin, empresa.id_usuario, 5_000_000, "Saldo inicial")
        for nombre, apodo, numero, banco in [
                ("Luis Pérez", "Lucho", "3001112233", "Bancolombia"),
                ("Marta Ríos", "Martica", "6041234567", "Davivienda")]:
            servicio.repo.crear_contacto(ana.id_usuario, nombre, apodo, numero, banco)
