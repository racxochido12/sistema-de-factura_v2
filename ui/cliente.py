"""Módulo de clientes: listado con buscador y formulario de alta/edición."""
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
)

from db import repositorio
from ui.base import BaseWindow
from ui.eventos import bus
from ui.widgets import (
    celda, confirmar, contenedor_botones, crear_boton, crear_tabla, filtrar_tabla, mostrar_error,
)


class ListadoClientes(BaseWindow):
    def __init__(self):
        super().__init__("CLIENTES", (900, 600))

        barra = QHBoxLayout()
        barra.addWidget(QLabel("Buscar:"))
        self.busqueda = QLineEdit(placeholderText="Nombre, RFC o email…")
        self.busqueda.textChanged.connect(self.filtrar)
        barra.addWidget(self.busqueda, 1)
        barra.addWidget(crear_boton("➕ AGREGAR CLIENTE", "exito", self.agregar))
        self.content_layout.addLayout(barra)

        self.tabla = crear_tabla(["ID", "Nombre", "RFC", "Email", "Acciones"], columnas_estiradas=(1, 3))
        self.content_layout.addWidget(self.tabla)

        bus.clientes_cambiados.connect(self.cargar)
        self.cargar()

    def cargar(self):
        try:
            clientes = repositorio.obtener_clientes()
        except Exception as e:
            mostrar_error(self, e)
            return
        self.tabla.setRowCount(len(clientes))
        for fila, c in enumerate(clientes):
            for col, valor in enumerate((c["id"], c["nombre"], c["rfc"], c["email"])):
                self.tabla.setItem(fila, col, celda(valor))
            self.tabla.setCellWidget(fila, 4, contenedor_botones(
                crear_boton("✏️", "exito", lambda _=False, i=c["id"]: self.editar(i),
                            "Editar", en_tabla=True),
                crear_boton("🗑️", "peligro", lambda _=False, i=c["id"]: self.eliminar(i),
                            "Eliminar", en_tabla=True),
            ))
        self.filtrar()

    def filtrar(self):
        filtrar_tabla(self.tabla, self.busqueda.text(), columnas=(1, 2, 3))

    def agregar(self):
        DialogoCliente(self).exec()

    def editar(self, cliente_id):
        try:
            cliente = repositorio.obtener_cliente(cliente_id)
        except Exception as e:
            mostrar_error(self, e)
            return
        DialogoCliente(self, cliente).exec()

    def eliminar(self, cliente_id):
        if not confirmar(self, "Confirmar eliminación",
                         "¿Eliminar este cliente? Esta acción no se puede deshacer."):
            return
        try:
            repositorio.eliminar_cliente(cliente_id)
            bus.clientes_cambiados.emit()
        except Exception as e:
            mostrar_error(self, e)


class DialogoCliente(QDialog):
    """Alta (``cliente=None``) o edición de un cliente."""

    def __init__(self, parent=None, cliente=None):
        super().__init__(parent)
        self.cliente = cliente
        self.setWindowTitle("Editar cliente" if cliente else "Nuevo cliente")
        self.setMinimumWidth(460)

        form = QFormLayout(self)
        self.nombre = QLineEdit()
        self.rfc = QLineEdit(placeholderText="12 o 13 caracteres, p. ej. XAXX010101000")
        self.rfc.setMaxLength(13)
        self.direccion = QLineEdit()
        self.email = QLineEdit(placeholderText="cliente@dominio.com")
        form.addRow("Nombre*:", self.nombre)
        form.addRow("RFC*:", self.rfc)
        form.addRow("Dirección:", self.direccion)
        form.addRow("Email:", self.email)

        if cliente:
            self.nombre.setText(cliente["nombre"])
            self.rfc.setText(cliente["rfc"])
            self.direccion.setText(cliente["direccion"])
            self.email.setText(cliente["email"])

        botones = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        botones.accepted.connect(self.guardar)
        botones.rejected.connect(self.reject)
        form.addRow(botones)

    def guardar(self):
        datos = (self.nombre.text(), self.rfc.text(), self.direccion.text(), self.email.text())
        try:
            if self.cliente:
                repositorio.actualizar_cliente(self.cliente["id"], *datos)
            else:
                repositorio.agregar_cliente(*datos)
        except Exception as e:
            mostrar_error(self, e)
            return
        bus.clientes_cambiados.emit()
        QMessageBox.information(self, "Éxito", "Cliente guardado correctamente.")
        self.accept()
