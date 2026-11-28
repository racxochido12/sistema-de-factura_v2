"""Operaciones de datos (CRUD) de clientes, productos, facturas y emisor.

Todas las funciones devuelven ``dict`` con nombres de campo (no tuplas con
índices mágicos) e importes como ``Decimal``. Las reglas de negocio se validan
aquí antes de escribir, de modo que cualquier interfaz (escritorio, pruebas,
una futura API) se comporta igual.
"""
import logging
import sqlite3
from datetime import datetime

from core.dinero import a_centavos, a_decimal, de_centavos, formato_cantidad, redondear_cantidad
from core.excepciones import ErrorNegocio, ErrorValidacion, RegistroNoEncontrado
from core.servicios import IVA_POR_DEFECTO, calcular_totales, importe_partida
from core.validaciones import normalizar_rfc, validar_cantidad, validar_cliente, validar_producto
from db.conexion import obtener_conexion, transaccion

log = logging.getLogger(__name__)

SEPARADOR = "\x1f"  # separador para GROUP_CONCAT que no aparece en textos normales
MAX_PRODUCTOS_RESUMEN = 3


def _ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ─────────────────────────────── Clientes ────────────────────────────────

def _fila_cliente(f):
    return {"id": f["id"], "nombre": f["nombre"], "rfc": f["rfc"],
            "direccion": f["direccion"], "email": f["email"]}


def agregar_cliente(nombre, rfc, direccion="", email=""):
    validar_cliente(nombre, rfc, email)
    try:
        with transaccion() as conn:
            cur = conn.execute(
                "INSERT INTO clientes (nombre, rfc, direccion, email) VALUES (?, ?, ?, ?)",
                (nombre.strip(), normalizar_rfc(rfc), (direccion or "").strip(), (email or "").strip()),
            )
            return cur.lastrowid
    except sqlite3.IntegrityError as e:
        raise ErrorNegocio("Ya existe un cliente con ese RFC.") from e


def actualizar_cliente(cliente_id, nombre, rfc, direccion="", email=""):
    validar_cliente(nombre, rfc, email)
    obtener_cliente(cliente_id)
    try:
        with transaccion() as conn:
            conn.execute(
                "UPDATE clientes SET nombre = ?, rfc = ?, direccion = ?, email = ? WHERE id = ?",
                (nombre.strip(), normalizar_rfc(rfc), (direccion or "").strip(),
                 (email or "").strip(), cliente_id),
            )
    except sqlite3.IntegrityError as e:
        raise ErrorNegocio("Ya existe un cliente con ese RFC.") from e


def eliminar_cliente(cliente_id):
    conn = obtener_conexion()
    if conn.execute("SELECT 1 FROM facturas WHERE cliente_id = ? LIMIT 1", (cliente_id,)).fetchone():
        raise ErrorNegocio("No se puede eliminar el cliente porque tiene facturas asociadas.")
    with transaccion() as conn:
        conn.execute("DELETE FROM clientes WHERE id = ?", (cliente_id,))


def obtener_clientes():
    filas = obtener_conexion().execute("SELECT * FROM clientes ORDER BY nombre COLLATE NOCASE")
    return [_fila_cliente(f) for f in filas]


def obtener_cliente(cliente_id):
    f = obtener_conexion().execute("SELECT * FROM clientes WHERE id = ?", (cliente_id,)).fetchone()
    if not f:
        raise RegistroNoEncontrado(f"No existe el cliente con ID {cliente_id}.")
    return _fila_cliente(f)


# ─────────────────────────────── Productos ───────────────────────────────

def _fila_producto(f):
    return {"id": f["id"], "nombre": f["nombre"], "descripcion": f["descripcion"],
            "precio": de_centavos(f["precio_centavos"]), "unidad": f["unidad"],
            "clave_sat": f["clave_sat"]}


def agregar_producto(nombre, descripcion, precio, unidad="", clave_sat=""):
    validar_producto(nombre, precio)
    with transaccion() as conn:
        cur = conn.execute(
            "INSERT INTO productos (nombre, descripcion, precio_centavos, unidad, clave_sat) "
            "VALUES (?, ?, ?, ?, ?)",
            (nombre.strip(), (descripcion or "").strip(), a_centavos(precio),
             (unidad or "").strip(), (clave_sat or "").strip()),
        )
        return cur.lastrowid


def actualizar_producto(producto_id, nombre, descripcion, precio, unidad="", clave_sat=""):
    validar_producto(nombre, precio)
    obtener_producto(producto_id)
    with transaccion() as conn:
        conn.execute(
            "UPDATE productos SET nombre = ?, descripcion = ?, precio_centavos = ?, unidad = ?, "
            "clave_sat = ? WHERE id = ?",
            (nombre.strip(), (descripcion or "").strip(), a_centavos(precio),
             (unidad or "").strip(), (clave_sat or "").strip(), producto_id),
        )


def eliminar_producto(producto_id):
    conn = obtener_conexion()
    if conn.execute("SELECT 1 FROM factura_detalle WHERE producto_id = ? LIMIT 1",
                    (producto_id,)).fetchone():
        raise ErrorNegocio("No se puede eliminar el producto porque está incluido en facturas.")
    with transaccion() as conn:
        conn.execute("DELETE FROM productos WHERE id = ?", (producto_id,))


def obtener_productos():
    filas = obtener_conexion().execute("SELECT * FROM productos ORDER BY nombre COLLATE NOCASE")
    return [_fila_producto(f) for f in filas]


def obtener_producto(producto_id):
    f = obtener_conexion().execute("SELECT * FROM productos WHERE id = ?", (producto_id,)).fetchone()
    if not f:
        raise RegistroNoEncontrado(f"No existe el producto con ID {producto_id}.")
    return _fila_producto(f)


# ──────────────────────────────── Emisor ─────────────────────────────────

CAMPOS_EMISOR = ("nombre", "rfc", "direccion", "email", "telefono")


def obtener_emisor():
    f = obtener_conexion().execute("SELECT * FROM emisor WHERE id = 1").fetchone()
    return {c: (f[c] if f else "") for c in CAMPOS_EMISOR}


def guardar_emisor(nombre="", rfc="", direccion="", email="", telefono=""):
    with transaccion() as conn:
        conn.execute(
            "INSERT INTO emisor (id, nombre, rfc, direccion, email, telefono) "
            "VALUES (1, ?, ?, ?, ?, ?) "
            "ON CONFLICT(id) DO UPDATE SET nombre = excluded.nombre, rfc = excluded.rfc, "
            "direccion = excluded.direccion, email = excluded.email, telefono = excluded.telefono",
            (nombre.strip(), normalizar_rfc(rfc), direccion.strip(), email.strip(), telefono.strip()),
        )


# ─────────────────────────────── Facturas ────────────────────────────────

def _preparar_partidas(conn, cliente_id, items, iva_tasa):
    """Valida y normaliza las partidas. Devuelve (partidas, totales)."""
    if cliente_id is None:
        raise ErrorValidacion("Seleccione un cliente. Si no hay ninguno, regístrelo primero.")
    if not conn.execute("SELECT 1 FROM clientes WHERE id = ?", (cliente_id,)).fetchone():
        raise RegistroNoEncontrado(f"No existe el cliente con ID {cliente_id}.")
    if not items:
        raise ErrorValidacion("Debe agregar al menos un producto.")
    tasa = a_decimal(iva_tasa)
    if not (0 <= tasa <= 100):
        raise ErrorValidacion("La tasa de IVA debe estar entre 0 y 100.")

    partidas = []
    for item in items:
        validar_cantidad(item["cantidad"])
        prod = conn.execute("SELECT * FROM productos WHERE id = ?", (item["producto_id"],)).fetchone()
        if not prod:
            raise RegistroNoEncontrado(f"No existe el producto con ID {item['producto_id']}.")
        precio = a_decimal(item.get("precio", de_centavos(prod["precio_centavos"])))
        cantidad = redondear_cantidad(item["cantidad"])
        partidas.append({
            "producto_id": prod["id"],
            "descripcion": item.get("descripcion") or prod["nombre"],
            "unidad": prod["unidad"],
            "cantidad": cantidad,
            "precio": precio,
            "importe": importe_partida(precio, cantidad),
        })
    return partidas, calcular_totales(partidas, tasa)


def _insertar_partidas(conn, factura_id, partidas):
    conn.executemany(
        "INSERT INTO factura_detalle (factura_id, producto_id, descripcion, unidad, cantidad, "
        "precio_unitario_centavos, importe_centavos) VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(factura_id, p["producto_id"], p["descripcion"], p["unidad"], formato_cantidad(p["cantidad"]),
          a_centavos(p["precio"]), a_centavos(p["importe"])) for p in partidas],
    )


def guardar_factura(cliente_id, items, iva_tasa=IVA_POR_DEFECTO):
    """Crea una factura.

    ``items``: lista de dicts con ``producto_id``, ``cantidad`` y opcionalmente
    ``precio`` (si no se indica se usa el precio actual del producto).
    Devuelve el ID (folio) de la factura.
    """
    with transaccion() as conn:
        partidas, t = _preparar_partidas(conn, cliente_id, items, iva_tasa)
        cur = conn.execute(
            "INSERT INTO facturas (cliente_id, fecha, iva_tasa, subtotal_centavos, iva_centavos, "
            "total_centavos) VALUES (?, ?, ?, ?, ?, ?)",
            (cliente_id, _ahora(), str(a_decimal(iva_tasa).normalize()),
             a_centavos(t.subtotal), a_centavos(t.iva), a_centavos(t.total)),
        )
        factura_id = cur.lastrowid
        _insertar_partidas(conn, factura_id, partidas)
    log.info("Factura #%s creada (total %s)", factura_id, t.total)
    return factura_id


def actualizar_factura(factura_id, cliente_id, items, iva_tasa=IVA_POR_DEFECTO):
    if obtener_factura(factura_id)["estado"] != "vigente":
        raise ErrorNegocio("No se puede editar una factura cancelada.")
    with transaccion() as conn:
        partidas, t = _preparar_partidas(conn, cliente_id, items, iva_tasa)
        conn.execute(
            "UPDATE facturas SET cliente_id = ?, iva_tasa = ?, subtotal_centavos = ?, "
            "iva_centavos = ?, total_centavos = ? WHERE id = ?",
            (cliente_id, str(a_decimal(iva_tasa).normalize()), a_centavos(t.subtotal),
             a_centavos(t.iva), a_centavos(t.total), factura_id),
        )
        conn.execute("DELETE FROM factura_detalle WHERE factura_id = ?", (factura_id,))
        _insertar_partidas(conn, factura_id, partidas)
    log.info("Factura #%s actualizada", factura_id)


def cancelar_factura(factura_id, motivo):
    """Marca la factura como cancelada. Nunca se borra: el folio se conserva."""
    if not (motivo or "").strip():
        raise ErrorValidacion("Indique el motivo de la cancelación.")
    if obtener_factura(factura_id)["estado"] == "cancelada":
        raise ErrorNegocio("La factura ya está cancelada.")
    with transaccion() as conn:
        conn.execute(
            "UPDATE facturas SET estado = 'cancelada', fecha_cancelacion = ?, motivo_cancelacion = ? "
            "WHERE id = ?",
            (_ahora(), motivo.strip(), factura_id),
        )
    log.info("Factura #%s cancelada: %s", factura_id, motivo)


def obtener_facturas():
    """Listado de facturas con un resumen de productos (una sola consulta, sin N+1)."""
    filas = obtener_conexion().execute(f"""
        SELECT f.id, f.fecha, f.total_centavos, f.estado, c.nombre AS cliente, c.rfc,
               (SELECT GROUP_CONCAT(d.descripcion || ' (x' || d.cantidad || ')', '{SEPARADOR}')
                  FROM (SELECT descripcion, cantidad FROM factura_detalle
                         WHERE factura_id = f.id ORDER BY id) AS d) AS productos,
               (SELECT COUNT(*) FROM factura_detalle WHERE factura_id = f.id) AS num_productos
          FROM facturas f
          JOIN clientes c ON c.id = f.cliente_id
         ORDER BY f.id DESC
    """)
    resultado = []
    for f in filas:
        nombres = (f["productos"] or "").split(SEPARADOR) if f["productos"] else []
        resumen = ", ".join(nombres[:MAX_PRODUCTOS_RESUMEN]) or "Sin productos"
        if f["num_productos"] > MAX_PRODUCTOS_RESUMEN:
            resumen += f" y {f['num_productos'] - MAX_PRODUCTOS_RESUMEN} más"
        resultado.append({
            "id": f["id"], "fecha": f["fecha"], "cliente": f["cliente"], "rfc": f["rfc"],
            "total": de_centavos(f["total_centavos"]), "estado": f["estado"], "productos": resumen,
        })
    return resultado


def obtener_factura(factura_id):
    """Factura completa: cabecera, cliente, emisor y partidas."""
    conn = obtener_conexion()
    f = conn.execute("SELECT * FROM facturas WHERE id = ?", (factura_id,)).fetchone()
    if not f:
        raise RegistroNoEncontrado(f"No existe la factura con ID {factura_id}.")
    partidas = [{
        "producto_id": d["producto_id"], "descripcion": d["descripcion"], "unidad": d["unidad"],
        "cantidad": a_decimal(d["cantidad"]), "precio": de_centavos(d["precio_unitario_centavos"]),
        "importe": de_centavos(d["importe_centavos"]),
    } for d in conn.execute("SELECT * FROM factura_detalle WHERE factura_id = ? ORDER BY id",
                            (factura_id,))]
    return {
        "id": f["id"], "fecha": f["fecha"], "estado": f["estado"],
        "fecha_cancelacion": f["fecha_cancelacion"], "motivo_cancelacion": f["motivo_cancelacion"],
        "iva_tasa": a_decimal(f["iva_tasa"]),
        "subtotal": de_centavos(f["subtotal_centavos"]), "iva": de_centavos(f["iva_centavos"]),
        "total": de_centavos(f["total_centavos"]),
        "cliente": obtener_cliente(f["cliente_id"]),
        "emisor": obtener_emisor(),
        "partidas": partidas,
    }


# ─────────────────────────────── Utilidades ──────────────────────────────

def insertar_datos_prueba():
    """Carga clientes, productos y datos de emisor de ejemplo si la base está vacía."""
    if obtener_clientes():
        return False
    agregar_cliente("Público en General", "XAXX010101000", "Conocido", "publico@ejemplo.com")
    agregar_cliente("Comercializadora Ejemplo S.A. de C.V.", "CEJ0101019Z3",
                    "Av. Reforma 123, CDMX", "compras@ejemplo.com")
    agregar_producto("Consultoría", "Hora de consultoría técnica", "850.00", "hora", "80111600")
    agregar_producto("Laptop 14\"", "Equipo portátil 16 GB RAM", "15999.00", "pieza", "43211503")
    agregar_producto("Café de especialidad", "Café molido de altura", "320.50", "kg", "50201706")
    guardar_emisor("Mi Empresa Demo", "EKU9003173C9", "Calle Falsa 123, Guadalajara, Jal.",
                   "facturacion@miempresa.com", "33 1234 5678")
    return True
