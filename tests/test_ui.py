"""Pruebas de la interfaz con pytest-qt (se ejecutan sin pantalla)."""
from decimal import Decimal

import pytest

pytest.importorskip("pytestqt")

from PySide6.QtWidgets import QMessageBox  # noqa: E402

from db import repositorio as r  # noqa: E402
from ui.eventos import bus  # noqa: E402


@pytest.fixture(autouse=True)
def sin_dialogos(monkeypatch):
    """Evita que los QMessageBox bloqueen las pruebas y registra lo que se mostró."""
    mostrados = []
    for nombre in ("information", "warning", "critical"):
        monkeypatch.setattr(QMessageBox, nombre,
                            lambda *a, n=nombre, **k: mostrados.append((n, a[2])) or QMessageBox.Ok)
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.No)
    return mostrados


def test_listado_facturas_carga_con_facturas(qtbot, datos_demo, sin_dialogos):
    """Regresión del error E1 (faltaba importar QWidget)."""
    from ui.factura import ListadoFacturas
    r.guardar_factura(1, [{"producto_id": 1, "cantidad": 1}])
    w = ListadoFacturas()
    qtbot.addWidget(w)
    assert w.tabla.rowCount() == 1
    assert w.tabla.cellWidget(0, 6) is not None
    assert not [m for m in sin_dialogos if m[0] == "critical"]


def _formulario(qtbot):
    from ui.factura import FormularioFactura
    w = FormularioFactura()
    qtbot.addWidget(w)
    return w


def _agregar(w, indice, cantidad=1):
    w.producto_combo.setCurrentIndex(indice)
    w.cantidad.setValue(cantidad)
    w.agregar_partida()


def test_quitar_partidas_quita_la_correcta(qtbot, datos_demo):
    """Regresión del error E2 (índices de fila obsoletos)."""
    w = _formulario(qtbot)
    for i in range(3):
        _agregar(w, i)
    nombres = lambda: [w.tabla.item(f, 0).text() for f in range(w.tabla.rowCount())]  # noqa: E731
    primero, segundo, tercero = nombres()
    w.tabla.cellWidget(0, 5).findChild(type(w.btn_guardar)).click()
    assert nombres() == [segundo, tercero]
    w.tabla.cellWidget(1, 5).findChild(type(w.btn_guardar)).click()
    assert nombres() == [segundo]


def test_agregar_mismo_producto_suma_cantidades(qtbot, datos_demo):
    w = _formulario(qtbot)
    _agregar(w, 0, 1.5)
    _agregar(w, 0, 1)
    assert len(w.partidas) == 1
    assert w.partidas[0]["cantidad"] == Decimal("2.5")


def test_guardar_factura_desde_formulario(qtbot, datos_demo):
    w = _formulario(qtbot)
    _agregar(w, 0, 2)
    with qtbot.waitSignal(bus.facturas_cambiadas):
        w.guardar()
    assert len(r.obtener_facturas()) == 1
    assert w.partidas == []


def test_guardar_sin_clientes_muestra_aviso(qtbot, sin_dialogos):
    """Regresión del error E5."""
    r.agregar_producto("P", "", "1")
    w = _formulario(qtbot)
    _agregar(w, 0)
    w.guardar()
    assert sin_dialogos[-1][0] == "warning"
    assert "cliente" in sin_dialogos[-1][1].lower()


def test_formulario_se_actualiza_con_nuevos_clientes(qtbot, datos_demo):
    """Las señales del bus refrescan los combos (error E10)."""
    w = _formulario(qtbot)
    antes = w.cliente_combo.count()
    r.agregar_cliente("Nuevo", "NUE010101AB1")
    bus.clientes_cambiados.emit()
    assert w.cliente_combo.count() == antes + 1


def test_editar_factura_carga_datos(qtbot, datos_demo):
    from ui.factura import FormularioFactura
    fid = r.guardar_factura(2, [{"producto_id": 1, "cantidad": "1.5"}], 8)
    w = FormularioFactura(fid)
    qtbot.addWidget(w)
    assert w.cliente_combo.currentData() == 2
    assert w.iva.value() == 8
    assert w.partidas[0]["cantidad"] == Decimal("1.5")


def test_correo_prellena_email_del_cliente(qtbot, datos_demo):
    """Regresión del error E3 (se usaba la dirección como email)."""
    from ui.correo import DialogoCorreo
    fid = r.guardar_factura(1, [{"producto_id": 1, "cantidad": 1}])
    d = DialogoCorreo(r.obtener_factura(fid))
    qtbot.addWidget(d)
    assert d.para.text() == "publico@ejemplo.com"


def test_modo_oscuro_sincroniza_ventanas(qtbot, datos_demo):
    from ui.cliente import ListadoClientes
    from ui.producto import ListadoProductos
    from ui.tema import gestor_tema
    a, b = ListadoClientes(), ListadoProductos()
    qtbot.addWidget(a)
    qtbot.addWidget(b)
    a.toggle_modo.setChecked(not gestor_tema.oscuro)
    assert b.toggle_modo.isChecked() == a.toggle_modo.isChecked() == gestor_tema.oscuro
    a.toggle_modo.setChecked(False)


def test_dialogo_cliente_valida_rfc(qtbot, sin_dialogos):
    from ui.cliente import DialogoCliente
    d = DialogoCliente()
    qtbot.addWidget(d)
    d.nombre.setText("Ana")
    d.rfc.setText("MAL")
    d.guardar()
    assert sin_dialogos[-1][0] == "warning"
    assert r.obtener_clientes() == []
