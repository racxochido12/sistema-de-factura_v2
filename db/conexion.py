"""Conexión a SQLite y migraciones del esquema.

- La conexión se crea de forma *perezosa* (al primer uso), no al importar el
  módulo, así las pruebas pueden apuntar a otra base con ``configurar()``.
- El esquema se versiona con ``PRAGMA user_version``: cada migración sube la
  versión en uno y solo se aplican las que faltan.
"""
import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from core import rutas

log = logging.getLogger(__name__)

_ruta_db = None
_conexion = None

ESQUEMA_V1 = """
CREATE TABLE IF NOT EXISTS clientes (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre    TEXT NOT NULL,
    rfc       TEXT NOT NULL UNIQUE,
    direccion TEXT NOT NULL DEFAULT '',
    email     TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS productos (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre          TEXT NOT NULL,
    descripcion     TEXT NOT NULL DEFAULT '',
    precio_centavos INTEGER NOT NULL CHECK (precio_centavos > 0),
    unidad          TEXT NOT NULL DEFAULT '',
    clave_sat       TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS facturas (
    id                 INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id         INTEGER NOT NULL REFERENCES clientes(id),
    fecha              TEXT NOT NULL,
    iva_tasa           TEXT NOT NULL DEFAULT '16',
    subtotal_centavos  INTEGER NOT NULL,
    iva_centavos       INTEGER NOT NULL,
    total_centavos     INTEGER NOT NULL,
    estado             TEXT NOT NULL DEFAULT 'vigente' CHECK (estado IN ('vigente', 'cancelada')),
    fecha_cancelacion  TEXT,
    motivo_cancelacion TEXT
);

CREATE TABLE IF NOT EXISTS factura_detalle (
    id                       INTEGER PRIMARY KEY AUTOINCREMENT,
    factura_id               INTEGER NOT NULL REFERENCES facturas(id) ON DELETE CASCADE,
    producto_id              INTEGER NOT NULL REFERENCES productos(id),
    descripcion              TEXT NOT NULL,
    unidad                   TEXT NOT NULL DEFAULT '',
    cantidad                 TEXT NOT NULL,
    precio_unitario_centavos INTEGER NOT NULL,
    importe_centavos         INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS emisor (
    id        INTEGER PRIMARY KEY CHECK (id = 1),
    nombre    TEXT NOT NULL DEFAULT '',
    rfc       TEXT NOT NULL DEFAULT '',
    direccion TEXT NOT NULL DEFAULT '',
    email     TEXT NOT NULL DEFAULT '',
    telefono  TEXT NOT NULL DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_facturas_cliente   ON facturas(cliente_id);
CREATE INDEX IF NOT EXISTS idx_detalle_factura    ON factura_detalle(factura_id);
CREATE INDEX IF NOT EXISTS idx_detalle_producto   ON factura_detalle(producto_id);
"""

# Migración de la base de la versión anterior del proyecto (importes en REAL,
# sin estado ni emisor) al esquema v1. Solo se ejecuta si se detecta.
MIGRAR_LEGADO = """
ALTER TABLE clientes        RENAME TO _clientes_old;
ALTER TABLE productos       RENAME TO _productos_old;
ALTER TABLE facturas        RENAME TO _facturas_old;
ALTER TABLE factura_detalle RENAME TO _detalle_old;
{esquema}
INSERT INTO clientes (id, nombre, rfc, direccion, email)
    SELECT id, nombre, rfc, COALESCE(direccion, ''), COALESCE(email, '') FROM _clientes_old;
INSERT INTO productos (id, nombre, descripcion, precio_centavos, unidad, clave_sat)
    SELECT id, nombre, COALESCE(descripcion, ''), MAX(1, CAST(ROUND(precio * 100) AS INTEGER)),
           COALESCE(unidad, ''), COALESCE(clave_sat, '') FROM _productos_old;
INSERT INTO facturas (id, cliente_id, fecha, iva_tasa, subtotal_centavos, iva_centavos, total_centavos)
    SELECT id, cliente_id, fecha,
           CASE WHEN subtotal > 0 THEN CAST(ROUND(iva * 100.0 / subtotal) AS TEXT) ELSE '16' END,
           CAST(ROUND(subtotal * 100) AS INTEGER), CAST(ROUND(iva * 100) AS INTEGER),
           CAST(ROUND(total * 100) AS INTEGER) FROM _facturas_old;
INSERT INTO factura_detalle (id, factura_id, producto_id, descripcion, unidad, cantidad,
                             precio_unitario_centavos, importe_centavos)
    SELECT d.id, d.factura_id, d.producto_id, COALESCE(p.nombre, ''), COALESCE(p.unidad, ''),
           CAST(d.cantidad AS TEXT), CAST(ROUND(d.precio_unitario * 100) AS INTEGER),
           CAST(ROUND(d.subtotal * 100) AS INTEGER)
    FROM _detalle_old d LEFT JOIN _productos_old p ON p.id = d.producto_id;
DROP TABLE _detalle_old;
DROP TABLE _facturas_old;
DROP TABLE _productos_old;
DROP TABLE _clientes_old;
"""

VERSION_ESQUEMA = 1


def configurar(ruta):
    """Cambia la base de datos a usar (``':memory:'`` en pruebas)."""
    global _ruta_db
    cerrar()
    _ruta_db = ruta


def ruta_actual():
    return _ruta_db or rutas.RUTA_DB


def obtener_conexion() -> sqlite3.Connection:
    global _conexion
    if _conexion is None:
        ruta = ruta_actual()
        if ruta != ":memory:":
            Path(ruta).parent.mkdir(parents=True, exist_ok=True)
        log.info("Abriendo base de datos: %s", ruta)
        _conexion = sqlite3.connect(str(ruta))
        _conexion.row_factory = sqlite3.Row
        _conexion.execute("PRAGMA foreign_keys = ON")
        _migrar(_conexion)
    return _conexion


def cerrar():
    global _conexion
    if _conexion is not None:
        _conexion.close()
        _conexion = None


@contextmanager
def transaccion():
    """``with transaccion() as conn:`` → commit al salir, rollback si hay excepción."""
    conn = obtener_conexion()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def _columnas(conn, tabla):
    return {fila["name"] for fila in conn.execute(f"PRAGMA table_info({tabla})")}


def _migrar(conn):
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    if version >= VERSION_ESQUEMA:
        return

    es_legado = "facturas" in {
        r["name"] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    } and "total_centavos" not in _columnas(conn, "facturas")

    # foreign_keys debe desactivarse durante el renombrado de tablas
    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        if es_legado:
            log.warning("Base de datos de la versión anterior detectada: migrando importes a centavos")
            conn.executescript("BEGIN;" + MIGRAR_LEGADO.format(esquema=ESQUEMA_V1) + "COMMIT;")
        else:
            conn.executescript(ESQUEMA_V1)
        conn.execute(f"PRAGMA user_version = {VERSION_ESQUEMA}")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.execute("PRAGMA foreign_keys = ON")
