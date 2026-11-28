"""Manejo de importes con precisión exacta.

Nunca se usa ``float`` para dinero: ``0.1 * 3`` da ``0.30000000000000004``.
Los importes se manejan como ``Decimal`` en memoria y se guardan en la base de
datos como **enteros en centavos** (``$12.34`` → ``1234``).
Las cantidades (piezas, kg, horas) admiten hasta 3 decimales y se guardan como
texto para conservar su valor exacto.
"""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CENTAVO = Decimal("0.01")
MILESIMA = Decimal("0.001")


def a_decimal(valor) -> Decimal:
    """Convierte int, str, float o Decimal a Decimal de forma segura.

    Los float se convierten pasando por ``str`` para no arrastrar el error
    binario (``Decimal(0.1)`` ≠ ``Decimal("0.1")``).
    """
    if isinstance(valor, Decimal):
        return valor
    if isinstance(valor, float):
        valor = repr(valor)
    try:
        return Decimal(str(valor).strip() or "0")
    except InvalidOperation as e:
        raise ValueError(f"Valor numérico inválido: {valor!r}") from e


def redondear(valor) -> Decimal:
    """Redondea a 2 decimales con el criterio comercial (0.005 → 0.01)."""
    return a_decimal(valor).quantize(CENTAVO, rounding=ROUND_HALF_UP)


def redondear_cantidad(valor) -> Decimal:
    """Redondea una cantidad a 3 decimales y elimina ceros sobrantes."""
    d = a_decimal(valor).quantize(MILESIMA, rounding=ROUND_HALF_UP)
    return d.normalize() if d != d.to_integral() else d.quantize(Decimal(1))


def a_centavos(valor) -> int:
    """``Decimal('12.34')`` → ``1234``."""
    return int(redondear(valor) * 100)


def de_centavos(centavos) -> Decimal:
    """``1234`` → ``Decimal('12.34')``."""
    return (Decimal(int(centavos or 0)) / 100).quantize(CENTAVO)


def formato_moneda(valor) -> str:
    """``Decimal('1234.5')`` → ``'$1,234.50'``."""
    return f"${redondear(valor):,.2f}"


def formato_cantidad(valor) -> str:
    """``Decimal('2.500')`` → ``'2.5'``; ``Decimal('3')`` → ``'3'``."""
    return str(redondear_cantidad(valor))
