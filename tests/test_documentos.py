import xml.etree.ElementTree as ET

import pytest

from db import repositorio as r
from utils.email_sender import construir_mensaje
from utils.vista_previa import html_factura
from utils.xml_generator import generar_xml_factura

NOMBRE_RARO = "Pérez <Hijos> & Cía"


@pytest.fixture
def factura_rara(datos_demo):
    cid = r.agregar_cliente(NOMBRE_RARO, "PEHC800101AB1", "Calle <1>", "a@b.com")
    return r.guardar_factura(cid, [{"producto_id": 1, "cantidad": "2.5"}])


def test_pdf_conserva_caracteres_especiales(factura_rara, tmp_path):
    pypdf = pytest.importorskip("pypdf")
    from utils.pdf_generator import generar_pdf_factura
    ruta = generar_pdf_factura(factura_rara, tmp_path / "f.pdf")
    texto = pypdf.PdfReader(ruta).pages[0].extract_text()
    assert NOMBRE_RARO in texto
    assert "$2,465.00" in texto


def test_pdf_factura_cancelada(factura_rara, tmp_path):
    from utils.pdf_generator import generar_pdf_factura
    r.cancelar_factura(factura_rara, "Prueba")
    assert (tmp_path / "c.pdf").exists() is False
    generar_pdf_factura(factura_rara, tmp_path / "c.pdf")
    assert (tmp_path / "c.pdf").stat().st_size > 1000


def test_xml_valido_y_escapado(factura_rara, tmp_path):
    ruta = generar_xml_factura(factura_rara, tmp_path / "f.xml")
    raiz = ET.parse(ruta).getroot()
    assert raiz.find("Cliente/Nombre").text == NOMBRE_RARO
    assert raiz.find("Informacion/Total").text == "2465.00"
    assert raiz.find("Emisor/Nombre").text == "Mi Empresa Demo"
    assert raiz.find("Conceptos/Concepto/Cantidad").text == "2.5"


def test_vista_previa_escapa_html(factura_rara):
    html = html_factura(r.obtener_factura(factura_rara))
    assert "Pérez &lt;Hijos&gt; &amp; Cía" in html
    assert "<Hijos>" not in html


def test_mensaje_correo_con_adjuntos(factura_rara, tmp_path):
    ruta = generar_xml_factura(factura_rara, tmp_path / "f.xml")
    msg = construir_mensaje("yo@x.com", "tu@x.com", "Factura", "Hola", [ruta])
    adjuntos = list(msg.iter_attachments())
    assert len(adjuntos) == 1 and adjuntos[0].get_filename() == "f.xml"
