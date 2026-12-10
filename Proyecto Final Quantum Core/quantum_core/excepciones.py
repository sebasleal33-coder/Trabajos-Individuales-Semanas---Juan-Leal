"""Errores propios del sistema.

Todos heredan de QuantumError, así los menús atrapan una sola familia de
errores y el programa nunca se cae por un dato mal escrito.
"""


class QuantumError(Exception):
    """Error base de Quantum Core."""


class DatoInvalidoError(QuantumError):
    """El dato no cumple las reglas (monto negativo, correo vacío, etc.)."""


class SaldoInsuficienteError(QuantumError):
    """La billetera no tiene fondos para la operación."""


class PermisoDenegadoError(QuantumError):
    """El rol del usuario no permite la operación."""


class NoEncontradoError(QuantumError):
    """El registro buscado no existe."""
