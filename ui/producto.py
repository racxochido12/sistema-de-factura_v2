"""Módulo de productos: listado con buscador y formulario de alta/edición."""
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox,
)

from core.dinero import a_decimal, formato_moneda
from db import repositorio
from ui.base import BaseWindow
from ui.eventos import bus
from ui.widgets import (
    celda, confirmar, contenedor_botones, crear_boton, crear_tabla, filtrar_tabla, mostrar_error,
)


class ListadoProductos(BaseWindow):
    def __init__(self):
        super().__init__("PRODUCTOS", (1000, 600))

        barra = QHBoxLayout()
        barra.addWidget(QLabel("Buscar:"))
        self.busqueda = QLineEdit(placeholderText="Nombre, descripción, unidad o clave SAT…")
        self.busqueda.textChanged.connect(self.filtrar)
        barra.addWidget(self.busqueda, 1)
        barra.addWidget(crear_boton("➕ AGREGAR PRODUCTO", "exito", self.agregar))
        self.content_layout.addLayout(barra)

        self.tabla = crear_tabla(["ID", "Nombre", "Descripción", "Precio", "Unidad", "Clave SAT",
                                  "Acciones"], columnas_estiradas=(1, 2))
        self.content_layout.addWidget(self.tabla)

        bus.productos_cambiados.connect(self.cargar)
        self.cargar()

    def cargar(self):
        try:
            productos = repositorio.obtener_productos()
        except Exception as e:
            mostrar_error(self, e)
            return
        self.tabla.setRowCount(len(productos))
        for fila, p in enumerate(productos):
            self.tabla.setItem(fila, 0, celda(p["id"]))
            self.tabla.setItem(fila, 1, celda(p["nombre"]))
            self.tabla.setItem(fila, 2, celda(p["descripcion"]))
            self.tabla.setItem(fila, 3, celda(formato_moneda(p["precio"]), alinear_derecha=True))
            self.tabla.setItem(fila, 4, celda(p["unidad"]))
            self.tabla.setItem(fila, 5, celda(p["clave_sat"]))
            self.tabla.setCellWidget(fila, 6, contenedor_botones(
                crear_boton("✏️", "exito", lambda _=False, i=p["id"]: self.editar(i),
                            "Editar", en_tabla=True),
                crear_boton("🗑️", "peligro", lambda _=False, i=p["id"]: self.eliminar(i),
                            "Eliminar", en_tabla=True),
            ))
        self.filtrar()

    def filtrar(self):
        filtrar_tabla(self.tabla, self.busqueda.text(), columnas=(1, 2, 3, 4, 5))

    def agregar(self):
        DialogoProducto(self).exec()

    def editar(self, producto_id):
        try:
            producto = repositorio.obtener_producto(producto_id)
        except Exception as e:
            mostrar_error(self, e)
            return
        DialogoProducto(self, producto).exec()

    def eliminar(self, producto_id):
        if not confirmar(self, "Confirmar eliminación",
                         "¿Eliminar este producto? Esta acción no se puede deshacer."):
            return
        try:
            repositorio.eliminar_producto(producto_id)
            bus.productos_cambiados.emit()
        except Exception as e:
            mostrar_error(self, e)


class DialogoProducto(QDialog):
    """Alta (``producto=None``) o edición de un producto."""

    def __init__(self, parent=None, producto=None):
        super().__init__(parent)
        self.producto = producto
        self.setWindowTitle("Editar producto" if producto else "Nuevo producto")
        self.setMinimumWidth(460)

        form = QFormLayout(self)
        self.nombre = QLineEdit()
        self.descripcion = QLineEdit()
        self.precio = QDoubleSpinBox(prefix="$ ", decimals=2, maximum=99_999_999.99, singleStep=1)
        self.unidad = QLineEdit(placeholderText="pieza, kg, hora, servicio…")
        self.clave_sat = QLineEdit(placeholderText="Opcional, p. ej. 01010101")
        form.addRow("Nombre*:", self.nombre)
        form.addRow("Descripción:", self.descripcion)
        form.addRow("Precio*:", self.precio)
        form.addRow("Unidad:", self.unidad)
        form.addRow("Clave SAT:", self.clave_sat)

        if producto:
            self.nombre.setText(producto["nombre"])
            self.descripcion.setText(producto["descripcion"])
            self.precio.setValue(float(producto["precio"]))
            self.unidad.setText(producto["unidad"])
            self.clave_sat.setText(producto["clave_sat"])

        botones = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        botones.accepted.connect(self.guardar)
        botones.rejected.connect(self.reject)
        form.addRow(botones)

    def guardar(self):
        # El spin box entrega float: se convierte a Decimal con 2 decimales exactos
        precio = a_decimal(f"{self.precio.value():.2f}")
        datos = (self.nombre.text(), self.descripcion.text(), precio, self.unidad.text(),
                 self.clave_sat.text())
        try:
            if self.producto:
                repositorio.actualizar_producto(self.producto["id"], *datos)
            else:
                repositorio.agregar_producto(*datos)
        except Exception as e:
            mostrar_error(self, e)
            return
        bus.productos_cambiados.emit()
        QMessageBox.information(self, "Éxito", "Producto guardado correctamente.")
        self.accept()
