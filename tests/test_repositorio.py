import sqlite3
from decimal import Decimal

import pytest

from core.excepciones import ErrorNegocio, ErrorValidacion, RegistroNoEncontrado
from db import conexion, repositorio as r


def test_crud_cliente():
    cid = r.agregar_cliente("Ana", "xaxx010101000", "Calle 1", "ana@x.com")
    assert r.obtener_cliente(cid)["rfc"] == "XAXX010101000"  # se normaliza a mayúsculas
    r.actualizar_cliente(cid, "Ana María", "XAXX010101000", "", "")
    assert r.obtener_cliente(cid)["nombre"] == "Ana María"
    r.eliminar_cliente(cid)
    with pytest.raises(RegistroNoEncontrado):
        r.obtener_cliente(cid)


def test_rfc_duplicado():
    r.agregar_cliente("A", "XAXX010101000")
    with pytest.raises(ErrorNegocio, match="RFC"):
        r.agregar_cliente("B", "XAXX010101000")


def test_mensaje_de_error_no_se_duplica(datos_demo):
    r.guardar_factura(1, [{"producto_id": 1, "cantidad": 1}])
    with pytest.raises(ErrorNegocio) as e:
        r.eliminar_cliente(1)
    assert str(e.value) == "No se puede eliminar el cliente porque tiene facturas asociadas."


def test_producto_precio_en_centavos():
    pid = r.agregar_producto("Café", "", Decimal("0.10"), "kg")
    assert r.obtener_producto(pid)["precio"] == Decimal("0.10")
    fila = conexion.obtener_conexion().execute("SELECT precio_centavos FROM productos").fetchone()
    assert fila[0] == 10


def test_no_borrar_producto_facturado(datos_demo):
    r.guardar_factura(1, [{"producto_id": 2, "cantidad": 1}])
    with pytest.raises(ErrorNegocio):
        r.eliminar_producto(2)


def test_guardar_factura_totales_exactos(datos_demo):
    pid = r.agregar_producto("Clip", "", "0.10", "pieza")
    fid = r.guardar_factura(1, [{"producto_id": pid, "cantidad": 3}], 16)
    f = r.obtener_factura(fid)
    assert f["subtotal"] == Decimal("0.30")
    assert f["iva"] == Decimal("0.05")
    assert f["total"] == Decimal("0.35")


def test_cantidades_decimales(datos_demo):
    fid = r.guardar_factura(1, [{"producto_id": 3, "cantidad": "1.25"}])  # 320.50 / kg
    p = r.obtener_factura(fid)["partidas"][0]
    assert p["cantidad"] == Decimal("1.25")
    assert p["importe"] == Decimal("400.63")


def test_factura_sin_cliente_o_sin_productos(datos_demo):
    with pytest.raises(ErrorValidacion, match="cliente"):
        r.guardar_factura(None, [{"producto_id": 1, "cantidad": 1}])
    with pytest.raises(ErrorValidacion, match="producto"):
        r.guardar_factura(1, [])
    with pytest.raises(ErrorValidacion, match="cantidad"):
        r.guardar_factura(1, [{"producto_id": 1, "cantidad": 0}])


def test_precio_y_nombre_se_congelan(datos_demo):
    fid = r.guardar_factura(1, [{"producto_id": 1, "cantidad": 1}])
    r.actualizar_producto(1, "Otro nombre", "", "1.00")
    p = r.obtener_factura(fid)["partidas"][0]
    assert p["descripcion"] == "Consultoría"
    assert p["precio"] == Decimal("850.00")


def test_actualizar_factura(datos_demo):
    fid = r.guardar_factura(1, [{"producto_id": 1, "cantidad": 1}])
    r.actualizar_factura(fid, 2, [{"producto_id": 2, "cantidad": 2}], 8)
    f = r.obtener_factura(fid)
    assert f["cliente"]["id"] == 2
    assert f["iva_tasa"] == Decimal("8")
    assert len(f["partidas"]) == 1 and f["partidas"][0]["producto_id"] == 2


def test_cancelar_en_lugar_de_borrar(datos_demo):
    fid = r.guardar_factura(1, [{"producto_id": 1, "cantidad": 1}])
    with pytest.raises(ErrorValidacion):
        r.cancelar_factura(fid, "  ")
    r.cancelar_factura(fid, "Error en datos")
    f = r.obtener_factura(fid)
    assert f["estado"] == "cancelada" and f["motivo_cancelacion"] == "Error en datos"
    with pytest.raises(ErrorNegocio):
        r.actualizar_factura(fid, 1, [{"producto_id": 1, "cantidad": 1}])
    with pytest.raises(ErrorNegocio):
        r.cancelar_factura(fid, "otra vez")
    assert [x["id"] for x in r.obtener_facturas()] == [fid]  # sigue existiendo


def test_listado_resumen_productos(datos_demo):
    extra = [r.agregar_producto(f"P{i}", "", "1") for i in range(3)]
    items = [{"producto_id": i, "cantidad": 1} for i in [1, 2, 3, *extra]]
    r.guardar_factura(1, items)
    resumen = r.obtener_facturas()[0]["productos"]
    assert resumen.startswith("Consultoría (x1), Laptop")
    assert resumen.endswith("y 3 más")


def test_emisor():
    assert r.obtener_emisor()["nombre"] == ""
    r.guardar_emisor("Mi Empresa", "eku9003173c9", "Dir", "a@b.com", "123")
    r.guardar_emisor("Mi Empresa 2", "EKU9003173C9", "Dir", "a@b.com", "123")
    assert r.obtener_emisor()["nombre"] == "Mi Empresa 2"


def test_migracion_base_antigua(tmp_path):
    """Una base de la versión anterior (importes REAL) se migra a centavos."""
    ruta = tmp_path / "vieja.db"
    vieja = sqlite3.connect(ruta)
    vieja.executescript("""
        CREATE TABLE clientes (id INTEGER PRIMARY KEY, nombre TEXT, rfc TEXT UNIQUE, direccion TEXT, email TEXT);
        CREATE TABLE productos (id INTEGER PRIMARY KEY, nombre TEXT, descripcion TEXT, precio REAL, unidad TEXT, clave_sat TEXT);
        CREATE TABLE facturas (id INTEGER PRIMARY KEY, cliente_id INTEGER, fecha TEXT, subtotal REAL, iva REAL, total REAL);
        CREATE TABLE factura_detalle (id INTEGER PRIMARY KEY, factura_id INTEGER, producto_id INTEGER, cantidad INTEGER, precio_unitario REAL, subtotal REAL);
        INSERT INTO clientes VALUES (1, 'Viejo', 'XAXX010101000', NULL, NULL);
        INSERT INTO productos VALUES (1, 'Lápiz', NULL, 0.1, 'pieza', NULL);
        INSERT INTO facturas VALUES (1, 1, '2024-01-01 10:00:00', 0.30000000000000004, 0.048, 0.348);
        INSERT INTO factura_detalle VALUES (1, 1, 1, 3, 0.1, 0.30000000000000004);
    """)
    vieja.commit()
    vieja.close()

    conexion.configurar(ruta)
    f = r.obtener_factura(1)
    assert f["subtotal"] == Decimal("0.30")
    assert f["iva_tasa"] == Decimal("16")
    assert f["partidas"][0]["descripcion"] == "Lápiz"
    assert r.obtener_producto(1)["precio"] == Decimal("0.10")
