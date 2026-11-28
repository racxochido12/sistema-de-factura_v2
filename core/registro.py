"""Configuración de ``logging`` (sustituye a los ``print`` dispersos)."""
import logging
from logging.handlers import RotatingFileHandler

from core import rutas


def configurar_logging(nivel=logging.INFO):
    rutas.asegurar_directorios()
    formato = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")

    archivo = RotatingFileHandler(
        rutas.DIR_LOGS / "facturacion.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    archivo.setFormatter(formato)
    consola = logging.StreamHandler()
    consola.setFormatter(formato)

    raiz = logging.getLogger()
    raiz.setLevel(nivel)
    raiz.handlers[:] = [archivo, consola]
