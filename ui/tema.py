"""Gestor del tema claro/oscuro.

Un único objeto (``gestor_tema``) guarda la preferencia con ``QSettings`` (persiste
entre sesiones) y emite la señal ``cambiado`` para que todas las casillas de
"Modo oscuro" de todas las ventanas se mantengan sincronizadas.
"""
from PySide6.QtCore import QObject, QSettings, Signal
from PySide6.QtWidgets import QApplication

from ui.estilos import hoja_de_estilo

CLAVE = "apariencia/modo_oscuro"


class GestorTema(QObject):
    cambiado = Signal(bool)

    def __init__(self):
        super().__init__()
        self._oscuro = None

    @property
    def oscuro(self) -> bool:
        if self._oscuro is None:
            self._oscuro = QSettings().value(CLAVE, False, type=bool)
        return self._oscuro

    def aplicar(self):
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(hoja_de_estilo("oscuro" if self.oscuro else "claro"))

    def establecer(self, oscuro: bool):
        if oscuro == self.oscuro:
            return
        self._oscuro = oscuro
        QSettings().setValue(CLAVE, oscuro)
        self.aplicar()
        self.cambiado.emit(oscuro)


gestor_tema = GestorTema()
