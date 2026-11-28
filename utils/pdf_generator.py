"""Generación de la factura en PDF con ReportLab."""
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from core import rutas
from core.dinero import formato_cantidad, formato_moneda
from db.repositorio import obtener_factura

AZUL = colors.HexColor("#0D47A1")


def _p(texto, estilo):
    """Paragraph interpreta marcado tipo HTML: hay que escapar los datos del usuario."""
    return Paragraph(escape(str(texto or "")), estilo)


def _estilos():
    s = getSampleStyleSheet()
    s.add(ParagraphStyle("Titulo", parent=s["Heading1"], alignment=TA_CENTER, textColor=AZUL))
    s.add(ParagraphStyle("Seccion", parent=s["Heading4"], textColor=AZUL, spaceAfter=2))
    s.add(ParagraphStyle("Derecha", parent=s["Normal"], alignment=TA_RIGHT))
    s.add(ParagraphStyle("Celda", parent=s["Normal"], fontSize=9, leading=11))
    s.add(ParagraphStyle("Cancelada", parent=s["Heading2"], alignment=TA_CENTER,
                         textColor=colors.HexColor("#C62828")))
    return s


def _bloque(titulo, lineas, estilos):
    filas = [Paragraph(titulo, estilos["Seccion"])]
    filas += [_p(linea, estilos["Normal"]) for linea in lineas if linea]
    return filas


def generar_pdf_factura(factura_id, ruta_salida=None):
    """Genera el PDF y devuelve la ruta del archivo creado."""
    f = obtener_factura(factura_id)
    ruta_salida = str(ruta_salida or Path.cwd() / f"factura_{factura_id}.pdf")
    doc = SimpleDocTemplate(ruta_salida, pagesize=letter, rightMargin=54, leftMargin=54,
                            topMargin=54, bottomMargin=54,
                            title=f"Factura {factura_id}", author=f["emisor"]["nombre"] or "")
    s = _estilos()
    elementos = []

    # Cabecera: logo + título
    logo = Image(str(rutas.LOGO), width=0.9 * inch, height=0.9 * inch) if rutas.LOGO.exists() else ""
    cab = Table([[logo, Paragraph(f"FACTURA #{f['id']}", s["Titulo"]),
                  _p(f"Fecha: {f['fecha']}", s["Derecha"])]],
                colWidths=[doc.width * 0.2, doc.width * 0.5, doc.width * 0.3])
    cab.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    elementos += [cab, Spacer(1, 0.15 * inch)]

    if f["estado"] == "cancelada":
        elementos.append(Paragraph("— FACTURA CANCELADA —", s["Cancelada"]))
        elementos.append(_p(f"Motivo: {f['motivo_cancelacion']} ({f['fecha_cancelacion']})",
                            s["Normal"]))
        elementos.append(Spacer(1, 0.1 * inch))

    # Emisor y receptor lado a lado
    e, c = f["emisor"], f["cliente"]
    emisor = _bloque("EMISOR", [e["nombre"], e["rfc"] and f"RFC: {e['rfc']}", e["direccion"],
                                e["email"], e["telefono"]], s)
    receptor = _bloque("CLIENTE", [c["nombre"], f"RFC: {c['rfc']}", c["direccion"], c["email"]], s)
    partes = Table([[emisor, receptor]], colWidths=[doc.width / 2] * 2)
    partes.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    elementos += [partes, Spacer(1, 0.25 * inch)]

    # Partidas
    datos = [["Producto", "Unidad", "Cantidad", "Precio unit.", "Importe"]]
    for p in f["partidas"]:
        datos.append([_p(p["descripcion"], s["Celda"]), _p(p["unidad"], s["Celda"]),
                      formato_cantidad(p["cantidad"]), formato_moneda(p["precio"]),
                      formato_moneda(p["importe"])])
    n = len(datos)
    datos += [["", "", "", "Subtotal:", formato_moneda(f["subtotal"])],
              ["", "", "", f"IVA {f['iva_tasa'].normalize()}%:", formato_moneda(f["iva"])],
              ["", "", "", "Total:", formato_moneda(f["total"])]]
    w = doc.width
    tabla = Table(datos, colWidths=[w * 0.38, w * 0.12, w * 0.14, w * 0.18, w * 0.18], repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), AZUL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, n - 1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, n - 1), [colors.white, colors.HexColor("#F3F6FB")]),
        ("FONTNAME", (3, n), (-1, -1), "Helvetica-Bold"),
        ("LINEABOVE", (3, -1), (-1, -1), 1, AZUL),
    ]))
    elementos += [tabla, Spacer(1, 0.4 * inch),
                  Paragraph("Gracias por su preferencia.", s["Normal"]),
                  Paragraph("<font size=7 color='grey'>Documento sin validez fiscal — "
                            "proyecto de demostración.</font>", s["Normal"])]

    doc.build(elementos)
    return ruta_salida
