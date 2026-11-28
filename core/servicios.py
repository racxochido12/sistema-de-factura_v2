"""Lógica de negocio independiente de la interfaz y de la base de datos.

El cálculo de totales vive en un único lugar: la UI lo usa para mostrar la
vista previa y la capa de datos lo usa para guardar, así nunca difieren.
"""
from dataclasses import dataclass
from decimal import Decimal

from core.dinero import a_decimal, redondear

IVA_POR_DEFECTO = Decimal("16")


@dataclass(frozen=True)
class Totales:
    subtotal: Decimal
    iva: Decimal
    total: Decimal


def importe_partida(precio, cantidad) -> Decimal:
    """Importe de una línea de la factura, redondeado a centavos."""
    return redondear(a_decimal(precio) * a_decimal(cantidad))


def calcular_totales(items, iva_tasa=IVA_POR_DEFECTO) -> Totales:
    """Calcula subtotal, IVA y total.

    ``items`` es una lista de dicts con las claves ``precio`` y ``cantidad``.
    El subtotal es la suma de los importes ya redondeados de cada partida
    (así el PDF cuadra línea por línea) y el IVA se calcula sobre ese subtotal.
    """
    subtotal = sum((importe_partida(i["precio"], i["cantidad"]) for i in items), Decimal("0.00"))
    iva = redondear(subtotal * a_decimal(iva_tasa) / 100)
    return Totales(subtotal=redondear(subtotal), iva=iva, total=redondear(subtotal + iva))
