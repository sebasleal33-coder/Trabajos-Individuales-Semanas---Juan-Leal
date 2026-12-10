"""Exportación de reportes (principio Abierto/Cerrado).

Para un formato nuevo se crea otra clase hija; las existentes no se tocan.
"""
import csv
import json
from abc import ABC, abstractmethod


class ReporteBase(ABC):
    extension = ""

    @abstractmethod
    def exportar(self, filas, ruta):
        """Guarda la lista de diccionarios en la ruta."""


class ReporteJSON(ReporteBase):
    extension = "json"

    def exportar(self, filas, ruta):
        with open(ruta, "w", encoding="utf-8") as archivo:
            json.dump(filas, archivo, ensure_ascii=False, indent=2, default=str)


class ReporteCSV(ReporteBase):
    extension = "csv"

    def exportar(self, filas, ruta):
        with open(ruta, "w", newline="", encoding="utf-8-sig") as archivo:
            if filas:
                escritor = csv.DictWriter(archivo, fieldnames=filas[0].keys())
                escritor.writeheader()
                escritor.writerows(filas)


FORMATOS = {"json": ReporteJSON, "csv": ReporteCSV}
