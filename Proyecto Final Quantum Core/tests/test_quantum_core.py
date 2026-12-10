"""Pruebas automáticas:  python -m unittest -v"""
import tempfile
import unittest
from pathlib import Path

from quantum_core.banco_central import BancoCentral
from web import crear_app
from quantum_core.basedatos import BaseSQLite
from quantum_core.carga_masiva import cargar_csv, generar_csv
from quantum_core.excepciones import (DatoInvalidoError, NoEncontradoError,
                                      PermisoDenegadoError, SaldoInsuficienteError)
from quantum_core.semilla import sembrar
from quantum_core.servicios import ServicioQuantum
from quantum_core.lote import procesar_lote


class PruebasQuantumCore(unittest.TestCase):
    def setUp(self):
        self.base = BaseSQLite(":memory:")
        self.base.crear_tablas()
        self.s = ServicioQuantum(self.base)
        sembrar(self.s)
        self.admin = self.s.iniciar_sesion("admin@quantum.co", "1234")
        self.ana = self.s.iniciar_sesion("ana@quantum.co", "1111")
        self.empresa = self.s.iniciar_sesion("pagos@technova.co", "2222")

    def tearDown(self):
        self.base.cerrar()

    def cuadra(self):
        self.assertTrue(self.s.auditoria(self.admin)["cuadra"])

    def test_singleton(self):
        self.assertIs(BancoCentral(), BancoCentral())

    def test_pin_incorrecto(self):
        with self.assertRaises(PermisoDenegadoError):
            self.s.iniciar_sesion("ana@quantum.co", "9999")

    def test_permisos(self):
        with self.assertRaises(PermisoDenegadoError):
            self.s.ver_usuarios(self.ana)
        with self.assertRaises(PermisoDenegadoError):
            self.s.recargar(self.ana, self.ana.id_usuario, 1000)

    def test_comision_polimorfica(self):
        self.assertEqual(self.s.transferir(self.ana, "pagos@technova.co", 100_000), 6_500)
        self.assertEqual(self.s.transferir(self.empresa, "ana@quantum.co", 100_000), 400)
        self.cuadra()

    def test_saldo_insuficiente_no_cambia_nada(self):
        with self.assertRaises(SaldoInsuficienteError):
            self.s.transferir(self.ana, "pagos@technova.co", 500_000)
        self.assertEqual(self.s.saldo(self.ana), 500_000)
        self.assertEqual(self.s.saldo(self.empresa), 5_000_000)
        self.cuadra()

    def test_montos_invalidos(self):
        for malo in (-5, 0, "abc", "10.5"):
            with self.assertRaises(DatoInvalidoError):
                self.s.retirar(self.ana, malo)

    def test_crud_contactos(self):
        repo, yo = self.s.repo, self.ana.id_usuario
        nuevo = repo.crear_contacto(yo, "Carlos Marín", "Carlitos")
        repo.actualizar_apodo(yo, nuevo, "Carlos M")
        self.assertIn("Carlos M", [c["apodo"] for c in repo.listar_contactos(yo)])
        with self.assertRaises(NoEncontradoError):
            repo.eliminar_contacto(self.empresa.id_usuario, nuevo)
        repo.eliminar_contacto(yo, nuevo)
        self.assertEqual(len(repo.listar_contactos(yo)), 2)

    def test_eliminar_usuario_en_cascada(self):
        self.s.eliminar_usuario(self.admin, self.ana.id_usuario)
        self.assertEqual(self.s.repo.listar_contactos(self.ana.id_usuario), [])
        self.cuadra()

    def test_carga_masiva(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "datos.csv"
            generar_csv(ruta, cantidad=50)
            cargados, errores = cargar_csv(self.s, self.admin, ruta)
        self.assertEqual((cargados, len(errores)), (50, 5))
        self.cuadra()

    def test_emision_mantiene_el_cuadre(self):
        self.s.emitir_moneda(self.admin, 1_000_000)
        self.cuadra()

    def test_numero_de_contacto_invalido(self):
        with self.assertRaises(DatoInvalidoError):
            self.s.repo.crear_contacto(self.ana.id_usuario, "Pepe", "Pepito", "abc123")

    def test_lote_y_json(self):
        with tempfile.TemporaryDirectory() as carpeta:
            r = procesar_lote(salida=Path(carpeta) / "t.json")
        self.assertEqual((len(r["filas"]), len(r["errores"])), (8, 3))
        self.assertEqual(r["monto_total"], 11_246_000)
        self.assertAlmostEqual(r["impacto_total"], 99_620)

    def test_interbancaria(self):
        contacto = self.s.repo.listar_contactos(self.ana.id_usuario)[0]["id_contacto"]
        self.s.transferir_a_contacto(self.ana, contacto, 100_000)
        self.assertEqual(self.s.saldo(self.ana), 393_500)
        self.assertEqual(self.s.auditoria(self.admin)["externo"], 100_000)
        self.cuadra()
        with self.assertRaises(NoEncontradoError):  # contacto ajeno
            self.s.transferir_a_contacto(self.empresa, contacto, 1_000)

    def test_filtros(self):
        self.s.transferir(self.empresa, "ana@quantum.co", 200_000)
        filas = self.s.repo.movimientos(cliente="EMPRESA", categoria="TRANSFERENCIA", minimo=100_000)
        self.assertEqual([f["monto"] for f in filas], [200_000])
        self.assertEqual(self.s.repo.movimientos(maximo=1), [])

    def test_bloqueo_por_intentos(self):
        for _ in range(3):
            with self.assertRaises(PermisoDenegadoError):
                self.s.iniciar_sesion("ana@quantum.co", "0000")
        with self.assertRaisesRegex(PermisoDenegadoError, "bloqueada"):
            self.s.iniciar_sesion("ana@quantum.co", "1111")

    def test_web(self):
        app = crear_app(self.base)
        cliente = app.test_client()
        self.assertIn("Misión", cliente.get("/").get_data(as_text=True))
        with cliente.session_transaction() as sesion:
            token = sesion["token"]
        def enviar(url, **datos):
            return cliente.post(url, data=dict(datos, token=token),
                                follow_redirects=True).get_data(as_text=True)
        self.assertEqual(cliente.post("/entrar", data={}).status_code, 400)  # sin token
        self.assertIn("Saldo disponible", enviar("/entrar", email="ana@quantum.co", pin="1111"))
        self.assertIn("mayor que cero", enviar("/accion/retirar", monto="-500"))
        contacto = self.s.repo.listar_contactos(self.ana.id_usuario)[0]["id_contacto"]
        self.assertIn("interbancaria enviada", enviar(
            "/accion/enviar_contacto", id=str(contacto), monto="1000"))
        self.assertIn("Solo el administrador", enviar("/accion/emitir", monto="5"))
        self.assertIn("Contacto agregado", enviar("/accion/contacto_nuevo",
                      nombre="Pepe", apodo="Pepito", numero="3001234567"))
        enviar("/salir")
        with cliente.session_transaction() as sesion:
            sesion["token"] = token
        self.assertIn("Cuadra", enviar("/entrar", email="admin@quantum.co", pin="1234"))
        self.assertIn("Impacto total", enviar("/accion/lote"))
        self.assertEqual(cliente.get("/exportar/csv").status_code, 200)
        self.assertNotIn(b"pin_hash", cliente.get("/exportar/json").data)
        self.assertEqual(cliente.get("/api/movimientos").status_code, 200)
        pagina = cliente.get("/?cliente=PERSONA&categoria=INTERBANCARIA&minimo=500&maximo=abc")
        self.assertIn("debe ser un número", pagina.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
