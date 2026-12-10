"""Procesa Transacciones.txt reutilizando el código de las semanas 3 y 4."""
from .basedatos import RAIZ
from .diseno_pilares_poo import GestorTransacciones, leer_y_almacenar_datos
from .serializacion_json import cargar_desde_archivo, guardar_en_archivo


def procesar_lote(entrada=RAIZ / "datos" / "Transacciones.txt",
                  salida=RAIZ / "datos" / "reporte_transacciones.json"):
    """TXT -> objetos -> JSON -> objetos. Devuelve un resumen para mostrar."""
    originales, rechazadas = leer_y_almacenar_datos(entrada)
    guardar_en_archivo(originales, salida)            # serialización
    objetos, _ = cargar_desde_archivo(salida)         # deserialización
    gestor = GestorTransacciones(objetos)
    return {
        "filas": [{"id": t.transaccion_id, "tipo": t.tipo, "monto": t.monto,
                   "impacto": t.calcular_impacto()} for t in objetos],
        "errores": [f"Línea {n} ({texto}): {motivo}" for n, texto, motivo in rechazadas],
        "monto_total": gestor.calcular_monto_total(),
        "impacto_total": gestor.calcular_impacto_total(),
    }
