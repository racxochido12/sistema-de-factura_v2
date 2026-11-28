"""Validaciones de datos de entrada."""
import re

from core.dinero import a_decimal
from core.excepciones import ErrorValidacion

# RFC mexicano: 3 letras (persona moral, 12 caracteres) o 4 letras
# (persona física, 13 caracteres) + fecha AAMMDD + homoclave de 3.
PATRON_RFC = re.compile(r"^[A-ZÑ&]{3,4}\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])[A-Z0-9]{3}$")
PATRON_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


def normalizar_rfc(rfc: str) -> str:
    return (rfc or "").strip().upper().replace(" ", "").replace("-", "")


def rfc_valido(rfc: str) -> bool:
    return bool(PATRON_RFC.match(normalizar_rfc(rfc)))


def email_valido(email: str) -> bool:
    return bool(PATRON_EMAIL.match((email or "").strip()))


def validar_cliente(nombre, rfc, email):
    """Lanza ErrorValidacion con todos los problemas encontrados."""
    errores = []
    if not (nombre or "").strip():
        errores.append("El nombre es obligatorio.")
    if not normalizar_rfc(rfc):
        errores.append("El RFC es obligatorio.")
    elif not rfc_valido(rfc):
        errores.append("El RFC no tiene un formato válido (12 o 13 caracteres, p. ej. XAXX010101000).")
    if (email or "").strip() and not email_valido(email):
        errores.append("El email no tiene un formato válido.")
    if errores:
        raise ErrorValidacion("\n".join(errores))


def validar_producto(nombre, precio):
    errores = []
    if not (nombre or "").strip():
        errores.append("El nombre es obligatorio.")
    try:
        if a_decimal(precio) <= 0:
            errores.append("El precio debe ser mayor a cero.")
    except ValueError:
        errores.append("El precio no es un número válido.")
    if errores:
        raise ErrorValidacion("\n".join(errores))


def validar_cantidad(cantidad):
    if a_decimal(cantidad) <= 0:
        raise ErrorValidacion("La cantidad debe ser mayor a cero.")
