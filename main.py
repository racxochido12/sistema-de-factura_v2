"""Punto de entrada del Sistema de Facturación."""
import logging
import sys

from PySide6.QtCore import QCoreApplication
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from core import rutas
from core.registro import configurar_logging
from db import conexion, repositorio

log = logging.getLogger("facturacion")


def manejar_excepcion_no_capturada(tipo, valor, traza):
    """Último recurso: registra el error y lo muestra en lugar de cerrar la app en silencio."""
    log.critical("Excepción no capturada", exc_info=(tipo, valor, traza))
    if QApplication.instance():
        QMessageBox.critical(None, "Error inesperado",
                             f"{valor}\n\nEl detalle quedó registrado en:\n{rutas.DIR_LOGS}")


def main():
    configurar_logging()
    sys.excepthook = manejar_excepcion_no_capturada

    QCoreApplication.setOrganizationName("Portafolio")
    QCoreApplication.setApplicationName("SistemaFacturacion")
    app = QApplication(sys.argv)
    if rutas.LOGO.exists():
        app.setWindowIcon(QIcon(str(rutas.LOGO)))

    conexion.obtener_conexion()  # crea / migra la base de datos
    if "--demo" in sys.argv and repositorio.insertar_datos_prueba():
        log.info("Datos de demostración cargados")

    from ui.menu import MenuPrincipal
    from ui.tema import gestor_tema
    gestor_tema.aplicar()

    ventana = MenuPrincipal()
    ventana.show()
    codigo = app.exec()
    conexion.cerrar()
    sys.exit(codigo)


if __name__ == "__main__":
    main()
