"""Exportación de la factura a XML (formato propio, no CFDI)."""
import xml.etree.ElementTree as ET
from pathlib import Path

from core.dinero import formato_cantidad, redondear
from db.repositorio import obtener_factura


def _sub(padre, etiqueta, texto):
    # ElementTree escapa automáticamente &, < y > del contenido
    ET.SubElement(padre, etiqueta).text = str(texto if texto is not None else "")


def construir_xml(factura) -> ET.Element:
    f = factura
    raiz = ET.Element("Factura", version="2.0", folio=str(f["id"]), estado=f["estado"])

    info = ET.SubElement(raiz, "Informacion")
    _sub(info, "Fecha", f["fecha"])
    _sub(info, "TasaIVA", f["iva_tasa"].normalize())
    _sub(info, "Subtotal", redondear(f["subtotal"]))
    _sub(info, "IVA", redondear(f["iva"]))
    _sub(info, "Total", redondear(f["total"]))
    if f["estado"] == "cancelada":
        canc = ET.SubElement(raiz, "Cancelacion")
        _sub(canc, "Fecha", f["fecha_cancelacion"])
        _sub(canc, "Motivo", f["motivo_cancelacion"])

    emisor = ET.SubElement(raiz, "Emisor")
    for campo in ("nombre", "rfc", "direccion", "email", "telefono"):
        _sub(emisor, campo.capitalize(), f["emisor"][campo])

    cliente = ET.SubElement(raiz, "Cliente")
    for campo in ("nombre", "rfc", "direccion", "email"):
        _sub(cliente, campo.capitalize(), f["cliente"][campo])

    conceptos = ET.SubElement(raiz, "Conceptos")
    for p in f["partidas"]:
        c = ET.SubElement(conceptos, "Concepto", productoId=str(p["producto_id"]))
        _sub(c, "Descripcion", p["descripcion"])
        _sub(c, "Unidad", p["unidad"])
        _sub(c, "Cantidad", formato_cantidad(p["cantidad"]))
        _sub(c, "PrecioUnitario", redondear(p["precio"]))
        _sub(c, "Importe", redondear(p["importe"]))
    return raiz


def generar_xml_factura(factura_id, ruta_salida=None):
    """Genera el XML y devuelve la ruta del archivo creado."""
    raiz = construir_xml(obtener_factura(factura_id))
    ET.indent(raiz, space="  ")
    ruta_salida = str(ruta_salida or Path.cwd() / f"factura_{factura_id}.xml")
    ET.ElementTree(raiz).write(ruta_salida, encoding="utf-8", xml_declaration=True)
    return ruta_salida
