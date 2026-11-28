"""Rutas absolutas del proyecto.

Todas las rutas se calculan a partir de la ubicación de este archivo (o del
ejecutable, si la app fue empaquetada con PyInstaller), nunca a partir del
directorio de trabajo actual. Así la app funciona igual sin importar desde qué
carpeta se ejecute.
"""
import os
import sys
from pathlib import Path

# ¿Se está ejecutando como ejecutable generado por PyInstaller?
EMPAQUETADO = getattr(sys, "frozen", False)

# Carpeta del código fuente / recursos de solo lectura (logo, etc.)
if EMPAQUETADO:
    DIR_RECURSOS = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    DIR_BASE = Path(sys.executable).resolve().parent
else:
    DIR_BASE = Path(__file__).resolve().parent.parent
    DIR_RECURSOS = DIR_BASE

DIR_ASSETS = DIR_RECURSOS / "assets"
LOGO = DIR_ASSETS / "logo.png"

# Carpeta de datos escribibles (base de datos y logs).
# Se puede cambiar con la variable de entorno FACTURACION_DATA (útil en pruebas).
DIR_DATOS = Path(os.environ.get("FACTURACION_DATA", DIR_BASE / "data"))
DIR_LOGS = DIR_DATOS / "logs"
RUTA_DB = DIR_DATOS / "facturacion.db"


def asegurar_directorios():
    """Crea las carpetas de datos si no existen."""
    DIR_DATOS.mkdir(parents=True, exist_ok=True)
    DIR_LOGS.mkdir(parents=True, exist_ok=True)
