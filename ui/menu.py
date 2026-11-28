"""Menú principal: punto de entrada a todos los módulos."""
from PySide6.QtWidgets import QApplication, QLabel, QSizePolicy, QSpacerItem
from PySide6.QtCore import Qt

from ui.base import BaseWindow
from ui.widgets import crear_boton


class MenuPrincipal(BaseWindow):
    def __init__(self):
        super().__init__("SISTEMA DE FACTURACIÓN", (560, 620), mostrar_volver=False)
        self._ventanas = {}  # una instancia por módulo; se reutiliza al reabrir

        subtitulo = QLabel("Seleccione un módulo")
        subtitulo.setObjectName("suave")
        subtitulo.setAlignment(Qt.AlignCenter)
        self.content_layout.addWidget(subtitulo)
        self.content_layout.addSpacerItem(QSpacerItem(10, 10, QSizePolicy.Minimum, QSizePolicy.Expanding))

        opciones = [
            ("👤  CLIENTES", "clientes", "primario"),
            ("📦  PRODUCTOS", "productos", "primario"),
            ("📄  FACTURAS", "facturas", "primario"),
            ("📝  CREAR FACTURA", "crear_factura", "exito"),
            ("🏢  DATOS DEL EMISOR", "emisor", "neutro"),
        ]
        self.botones = {}
        for texto, clave, variante in opciones:
            boton = crear_boton(texto, variante, lambda _=False, c=clave: self.abrir_modulo(c))
            boton.setMinimumHeight(44)
            self.botones[clave] = boton
            self.content_layout.addWidget(boton)

        self.content_layout.addSpacerItem(QSpacerItem(10, 10, QSizePolicy.Minimum, QSizePolicy.Expanding))
        self.content_layout.addWidget(crear_boton("❌  SALIR", "peligro", QApplication.quit))

    def _fabrica(self, clave):
        # Importaciones diferidas: cada módulo se carga solo cuando se usa
        if clave == "clientes":
            from ui.cliente import ListadoClientes
            return ListadoClientes()
        if clave == "productos":
            from ui.producto import ListadoProductos
            return ListadoProductos()
        if clave == "facturas":
            from ui.factura import ListadoFacturas
            return ListadoFacturas()
        if clave == "crear_factura":
            from ui.factura import FormularioFactura
            return FormularioFactura()
        raise ValueError(clave)

    def abrir_modulo(self, clave):
        if clave == "emisor":
            from ui.emisor import DialogoEmisor
            DialogoEmisor(self).exec()
            return
        ventana = self._ventanas.get(clave)
        if ventana is None:
            ventana = self._ventanas[clave] = self._fabrica(clave)
        ventana.show()
        ventana.raise_()
        ventana.activateWindow()
        return ventana

    def closeEvent(self, evento):
        # Cerrar el menú cierra toda la aplicación
        QApplication.quit()
        super().closeEvent(evento)
