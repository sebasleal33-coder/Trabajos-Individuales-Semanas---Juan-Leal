"""El PIN nunca se guarda en texto plano: se guarda su huella (hash) con sal."""
import hashlib
import hmac
import os

from .excepciones import DatoInvalidoError

ITERACIONES = 20_000


def _derivar(pin, sal):
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), sal, ITERACIONES)


def proteger_pin(pin):
    if not (pin.isdigit() and len(pin) == 4):
        raise DatoInvalidoError("El PIN debe tener exactamente 4 dígitos.")
    sal = os.urandom(16)
    return f"{sal.hex()}:{_derivar(pin, sal).hex()}"


def verificar_pin(pin, guardado):
    sal, huella = guardado.split(":")
    return hmac.compare_digest(_derivar(pin, bytes.fromhex(sal)).hex(), huella)
