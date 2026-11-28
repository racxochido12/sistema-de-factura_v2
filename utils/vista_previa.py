"""HTML de vista previa de una factura (se muestra en un QTextBrowser)."""
from html import escape

from core.dinero import formato_cantidad, formato_moneda


def _e(valor):
    return escape(str(valor or ""))


def html_factura(f, oscuro=False) -> str:
    fondo, texto, borde = ("#2c2c2c", "#f0f0f0", "#555") if oscuro else ("#ffffff", "#222", "#ddd")
    filas = "".join(
        f"<tr><td>{_e(p['descripcion'])}</td><td>{_e(p['unidad'])}</td>"
        f"<td align='right'>{formato_cantidad(p['cantidad'])}</td>"
        f"<td align='right'>{formato_moneda(p['precio'])}</td>"
        f"<td align='right'>{formato_moneda(p['importe'])}</td></tr>"
        for p in f["partidas"]
    )
    cancelada = ""
    if f["estado"] == "cancelada":
        cancelada = (f"<p style='color:#e53935;font-weight:bold;text-align:center'>FACTURA CANCELADA"
                     f" — {_e(f['motivo_cancelacion'])} ({_e(f['fecha_cancelacion'])})</p>")
    e, c = f["emisor"], f["cliente"]
    return f"""
    <html><body style="font-family:Arial; background:{fondo}; color:{texto}">
      <h1 style="color:#1E88E5; text-align:center">FACTURA #{f['id']}</h1>
      {cancelada}
      <p><b>Fecha:</b> {_e(f['fecha'])}</p>
      <table width="100%"><tr>
        <td valign="top"><b>EMISOR</b><br>{_e(e['nombre'])}<br>{_e(e['rfc'])}<br>{_e(e['direccion'])}</td>
        <td valign="top"><b>CLIENTE</b><br>{_e(c['nombre'])}<br>RFC: {_e(c['rfc'])}<br>
            {_e(c['direccion'])}<br>{_e(c['email'])}</td>
      </tr></table>
      <br>
      <table width="100%" cellspacing="0" cellpadding="6" border="1"
             style="border-collapse:collapse; border-color:{borde}">
        <tr style="background:#0D47A1; color:white">
          <th>Producto</th><th>Unidad</th><th>Cantidad</th><th>Precio unit.</th><th>Importe</th></tr>
        {filas}
      </table>
      <p align="right">Subtotal: {formato_moneda(f['subtotal'])}<br>
         IVA {f['iva_tasa'].normalize()}%: {formato_moneda(f['iva'])}<br>
         <b>Total: {formato_moneda(f['total'])}</b></p>
    </body></html>"""
