"""Ventana base: cabecera con logo y título, área de contenido y pie con el
botón "Volver" y la casilla de modo oscuro (sincronizada en todas las ventanas)."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QFrame, QHBoxLayout, QLabel, QMainWindow, QVBoxLayout, QWidget,
)

from core import rutas
from ui.tema import gestor_tema
from ui.widgets import crear_boton


class BaseWindow(QMainWindow):
    def __init__(self, titulo, tamano=(900, 620), mostrar_volver=True, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{titulo} — Facturación")
        self.resize(*tamano)
        if rutas.LOGO.exists():
            self.setWindowIcon(QIcon(str(rutas.LOGO)))

        central = QWidget()
        self.setCentralWidget(central)
        principal = QVBoxLayout(central)
        principal.setContentsMargins(20, 16, 20, 16)
        principal.setSpacing(12)

        # Cabecera
        cabecera = QHBoxLayout()
        self.logo = QLabel()
        if rutas.LOGO.exists():
            self.logo.setPixmap(QPixmap(str(rutas.LOGO)).scaled(
                72, 72, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.titulo = QLabel(titulo)
        self.titulo.setObjectName("titulo")
        self.titulo.setAlignment(Qt.AlignCenter)
        cabecera.addWidget(self.logo)
        cabecera.addWidget(self.titulo, 1)
        principal.addLayout(cabecera)

        separador = QFrame()
        separador.setObjectName("separador")
        separador.setFrameShape(QFrame.HLine)
        principal.addWidget(separador)

        # Contenido (cada ventana hija lo rellena)
        self.content_layout = QVBoxLayout()
        self.content_layout.setSpacing(10)
        principal.addLayout(self.content_layout, 1)

        # Pie: volver + modo oscuro
        pie = QHBoxLayout()
        self.btn_volver = crear_boton("↩ VOLVER AL MENÚ", "neutro", self.volver_menu)
        self.btn_volver.setVisible(mostrar_volver)
        pie.addWidget(self.btn_volver)
        pie.addStretch()
        self.toggle_modo = QCheckBox("Modo oscuro")
        self.toggle_modo.setChecked(gestor_tema.oscuro)
        self.toggle_modo.toggled.connect(gestor_tema.establecer)
        gestor_tema.cambiado.connect(self._sincronizar_toggle)
        pie.addWidget(self.toggle_modo)
        principal.addLayout(pie)

    def _sincronizar_toggle(self, oscuro):
        # blockSignals evita un bucle de señales al actualizar la casilla
        self.toggle_modo.blockSignals(True)
        self.toggle_modo.setChecked(oscuro)
        self.toggle_modo.blockSignals(False)

    def volver_menu(self):
        self.close()
        from ui.menu import MenuPrincipal
        for w in QApplication.topLevelWidgets():
            if isinstance(w, MenuPrincipal):
                w.showNormal()
                w.raise_()
                w.activateWindow()
                return
