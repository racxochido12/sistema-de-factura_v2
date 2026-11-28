"""Módulo de facturas: listado, creación/edición (un solo formulario), vista
previa, exportación, envío por correo y cancelación."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QCompleter, QDialog, QDoubleSpinBox, QFileDialog, QGridLayout,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMessageBox, QTextBrowser, QVBoxLayout,
)

from core.excepciones import ErrorNegocio
from core.dinero import a_decimal, formato_cantidad, formato_moneda, redondear_cantidad
from core.servicios import IVA_POR_DEFECTO, calcular_totales, importe_partida
from db import repositorio
from ui.base import BaseWindow
from ui.eventos import bus
from ui.tema import gestor_tema
from ui.widgets import (
    celda, confirmar, contenedor_botones, crear_boton, crear_tabla, filtrar_tabla, mostrar_error,
)
from utils.pdf_generator import generar_pdf_factura
from utils.vista_previa import html_factura
from utils.xml_generator import generar_xml_factura


# ─────────────────────────── Acciones compartidas ────────────────────────────

def exportar(padre, factura_id, tipo):
    """Pide la ruta y genera el PDF o el XML."""
    filtros = {"pdf": "Archivos PDF (*.pdf)", "xml": "Archivos XML (*.xml)"}
    generadores = {"pdf": generar_pdf_factura, "xml": generar_xml_factura}
    ruta, _ = QFileDialog.getSaveFileName(padre, f"Guardar {tipo.upper()}",
                                          f"factura_{factura_id}.{tipo}", filtros[tipo])
    if not ruta:
        return None
    if not ruta.lower().endswith(f".{tipo}"):
        ruta += f".{tipo}"
    try:
        ruta = generadores[tipo](factura_id, ruta)
    except Exception as e:
        mostrar_error(padre, e)
        return None
    QMessageBox.information(padre, f"{tipo.upper()} generado",
                            f"Se generó el {tipo.upper()} de la factura #{factura_id}:\n{ruta}")
    return ruta


# ─────────────────────────────── Listado ─────────────────────────────────────

class ListadoFacturas(BaseWindow):
    COLUMNAS = ["Folio", "Cliente", "Fecha", "Productos", "Total", "Estado", "Acciones"]

    def __init__(self):
        super().__init__("FACTURAS", (1200, 640))
        self.editores = {}

        barra = QHBoxLayout()
        barra.addWidget(QLabel("Buscar:"))
        self.busqueda = QLineEdit(placeholderText="Folio, cliente, fecha, producto, total…")
        self.busqueda.textChanged.connect(self.filtrar)
        barra.addWidget(self.busqueda, 1)
        self.ver_canceladas = QCheckBox("Mostrar canceladas", checked=True)
        self.ver_canceladas.toggled.connect(self.filtrar)
        barra.addWidget(self.ver_canceladas)
        barra.addWidget(crear_boton("➕ CREAR FACTURA", "exito", self.crear))
        self.content_layout.addLayout(barra)

        self.tabla = crear_tabla(self.COLUMNAS, columnas_estiradas=(1, 3))
        self.content_layout.addWidget(self.tabla)

        bus.facturas_cambiadas.connect(self.cargar)
        bus.clientes_cambiados.connect(self.cargar)  # el nombre del cliente pudo cambiar
        self.cargar()

    def cargar(self):
        try:
            facturas = repositorio.obtener_facturas()
        except Exception as e:
            mostrar_error(self, e)
            return
        self.tabla.setRowCount(len(facturas))
        gris = QBrush(QColor("#9e9e9e"))
        for fila, f in enumerate(facturas):
            cancelada = f["estado"] == "cancelada"
            valores = [(f["id"], True), (f["cliente"], False), (f["fecha"], False),
                       (f["productos"], False), (formato_moneda(f["total"]), True),
                       ("CANCELADA" if cancelada else "Vigente", False)]
            for col, (valor, derecha) in enumerate(valores):
                item = celda(valor, derecha)
                if cancelada:
                    item.setForeground(gris)
                self.tabla.setItem(fila, col, item)

            fid = f["id"]
            editar = crear_boton("✏️", "aviso", lambda _=False, i=fid: self.editar(i), "Editar",
                                 en_tabla=True)
            cancelar = crear_boton("🚫", "peligro", lambda _=False, i=fid: self.cancelar(i),
                                   "Cancelar factura", en_tabla=True)
            editar.setEnabled(not cancelada)
            cancelar.setEnabled(not cancelada)
            self.tabla.setCellWidget(fila, 6, contenedor_botones(
                crear_boton("📄 PDF", "exito", lambda _=False, i=fid: exportar(self, i, "pdf"),
                            "Exportar PDF", en_tabla=True),
                crear_boton("📊 XML", "primario", lambda _=False, i=fid: exportar(self, i, "xml"),
                            "Exportar XML", en_tabla=True),
                crear_boton("👁️", "secundario", lambda _=False, i=fid: self.vista_previa(i),
                            "Vista previa", en_tabla=True),
                editar,
                crear_boton("📧", "info", lambda _=False, i=fid: self.enviar_correo(i),
                            "Enviar por correo", en_tabla=True),
                cancelar,
            ))
        self.filtrar()

    def filtrar(self):
        filtrar_tabla(self.tabla, self.busqueda.text(), columnas=range(6))
        if not self.ver_canceladas.isChecked():
            for fila in range(self.tabla.rowCount()):
                if self.tabla.item(fila, 5).text() == "CANCELADA":
                    self.tabla.setRowHidden(fila, True)

    def crear(self):
        from ui.menu import MenuPrincipal
        from PySide6.QtWidgets import QApplication
        menu = next((w for w in QApplication.topLevelWidgets() if isinstance(w, MenuPrincipal)), None)
        if menu:
            menu.abrir_modulo("crear_factura")
        else:
            self.editores[None] = FormularioFactura()
            self.editores[None].show()

    def editar(self, factura_id):
        editor = self.editores.get(factura_id)
        if editor is None or not editor.isVisible():
            try:
                editor = FormularioFactura(factura_id)
            except Exception as e:
                mostrar_error(self, e)
                return
            self.editores[factura_id] = editor
        editor.show()
        editor.raise_()
        editor.activateWindow()

    def vista_previa(self, factura_id):
        try:
            factura = repositorio.obtener_factura(factura_id)
        except Exception as e:
            mostrar_error(self, e)
            return
        dialogo = QDialog(self)
        dialogo.setWindowTitle(f"Vista previa — Factura #{factura_id}")
        dialogo.resize(760, 560)
        lay = QVBoxLayout(dialogo)
        navegador = QTextBrowser()
        navegador.setHtml(html_factura(factura, oscuro=gestor_tema.oscuro))
        lay.addWidget(navegador)
        botones = QHBoxLayout()
        botones.addStretch()
        botones.addWidget(crear_boton("📄 Exportar PDF", "exito",
                                      lambda: exportar(dialogo, factura_id, "pdf")))
        botones.addWidget(crear_boton("Cerrar", "neutro", dialogo.accept))
        lay.addLayout(botones)
        dialogo.exec()

    def enviar_correo(self, factura_id):
        from ui.correo import DialogoCorreo
        try:
            factura = repositorio.obtener_factura(factura_id)
        except Exception as e:
            mostrar_error(self, e)
            return
        DialogoCorreo(factura, self).exec()

    def cancelar(self, factura_id):
        motivo, ok = QInputDialog.getText(
            self, f"Cancelar factura #{factura_id}",
            "La factura no se borra: queda marcada como CANCELADA y conserva su folio.\n"
            "Motivo de la cancelación:")
        if not ok:
            return
        try:
            repositorio.cancelar_factura(factura_id, motivo)
        except Exception as e:
            mostrar_error(self, e)
            return
        bus.facturas_cambiadas.emit()


# ──────────────────────── Formulario crear / editar ──────────────────────────

class FormularioFactura(BaseWindow):
    """Un único formulario para crear (``factura_id=None``) o editar una factura.

    Las partidas se guardan en ``self.partidas`` (lista de dicts), que es la
    fuente de verdad; la tabla solo las *muestra* y se vuelve a dibujar en cada
    cambio. Así los botones de quitar siempre actúan sobre el producto correcto.
    """

    def __init__(self, factura_id=None):
        self.factura_id = factura_id
        titulo = f"EDITAR FACTURA #{factura_id}" if factura_id else "CREAR FACTURA"
        super().__init__(titulo, (980, 680))
        self.partidas = []
        self._productos = {}
        self._construir()
        self._cargar_catalogos()

        bus.clientes_cambiados.connect(self._cargar_clientes)
        bus.productos_cambiados.connect(self._cargar_productos)

        if factura_id:
            self._cargar_factura()

    # Construcción de la interfaz
    def _construir(self):
        rejilla = QGridLayout()
        etiqueta = QLabel("Cliente:", objectName="acento")
        self.cliente_combo = QComboBox()
        rejilla.addWidget(etiqueta, 0, 0)
        rejilla.addWidget(self.cliente_combo, 0, 1, 1, 4)

        self.producto_combo = QComboBox(editable=True)
        self.producto_combo.setInsertPolicy(QComboBox.NoInsert)
        self.producto_combo.completer().setFilterMode(Qt.MatchContains)
        self.producto_combo.completer().setCompletionMode(QCompleter.PopupCompletion)
        self.cantidad = QDoubleSpinBox(decimals=3, minimum=0.001, maximum=999_999, value=1)
        rejilla.addWidget(QLabel("Producto:", objectName="acento"), 1, 0)
        rejilla.addWidget(self.producto_combo, 1, 1)
        rejilla.addWidget(QLabel("Cantidad:", objectName="acento"), 1, 2)
        rejilla.addWidget(self.cantidad, 1, 3)
        rejilla.addWidget(crear_boton("➕ AGREGAR", "exito", self.agregar_partida), 1, 4)
        rejilla.setColumnStretch(1, 1)
        self.content_layout.addLayout(rejilla)

        self.tabla = crear_tabla(["Producto", "Unidad", "Precio unit.", "Cantidad", "Importe", ""],
                                 columnas_estiradas=(0,))
        self.content_layout.addWidget(self.tabla, 1)

        totales = QHBoxLayout()
        totales.addWidget(QLabel("IVA (%):", objectName="acento"))
        self.iva = QDoubleSpinBox(decimals=2, minimum=0, maximum=100, value=float(IVA_POR_DEFECTO))
        self.iva.valueChanged.connect(self._actualizar_totales)
        totales.addWidget(self.iva)
        totales.addStretch()
        self.lbl_subtotal = QLabel()
        self.lbl_iva = QLabel()
        self.lbl_total = QLabel(objectName="total")
        for w in (self.lbl_subtotal, self.lbl_iva, self.lbl_total):
            totales.addSpacing(16)
            totales.addWidget(w)
        self.content_layout.addLayout(totales)

        texto = "💾 GUARDAR CAMBIOS" if self.factura_id else "💾 GUARDAR FACTURA"
        self.btn_guardar = crear_boton(texto, "primario", self.guardar)
        self.btn_guardar.setMinimumHeight(42)
        self.content_layout.addWidget(self.btn_guardar)
        self._actualizar_totales()

    # Catálogos (se recargan solos cuando cambian clientes o productos)
    def _cargar_catalogos(self):
        self._cargar_clientes()
        self._cargar_productos()

    def _cargar_clientes(self):
        seleccionado = self.cliente_combo.currentData()
        self.cliente_combo.clear()
        try:
            for c in repositorio.obtener_clientes():
                self.cliente_combo.addItem(f"{c['nombre']} — {c['rfc']}", c["id"])
        except Exception as e:
            mostrar_error(self, e)
        self._seleccionar(self.cliente_combo, seleccionado)

    def _cargar_productos(self):
        seleccionado = self.producto_combo.currentData()
        self.producto_combo.clear()
        try:
            self._productos = {p["id"]: p for p in repositorio.obtener_productos()}
        except Exception as e:
            mostrar_error(self, e)
            return
        for p in self._productos.values():
            unidad = f" / {p['unidad']}" if p["unidad"] else ""
            self.producto_combo.addItem(f"{p['nombre']} — {formato_moneda(p['precio'])}{unidad}", p["id"])
        self._seleccionar(self.producto_combo, seleccionado)

    @staticmethod
    def _seleccionar(combo, dato):
        indice = combo.findData(dato) if dato is not None else -1
        combo.setCurrentIndex(indice if indice >= 0 else (0 if combo.count() else -1))

    def _cargar_factura(self):
        f = repositorio.obtener_factura(self.factura_id)
        if f["estado"] == "cancelada":
            raise ErrorNegocio("No se puede editar una factura cancelada.")
        self._seleccionar(self.cliente_combo, f["cliente"]["id"])
        self.iva.setValue(float(f["iva_tasa"]))
        # Se conserva el precio con que se facturó originalmente
        self.partidas = [dict(p) for p in f["partidas"]]
        self._dibujar_partidas()

    # Partidas
    def _producto_seleccionado(self):
        # Si el usuario escribió texto, se usa la coincidencia del autocompletado
        indice = self.producto_combo.findText(self.producto_combo.currentText())
        if indice >= 0:
            return self._productos.get(self.producto_combo.itemData(indice))
        return None

    def agregar_partida(self):
        producto = self._producto_seleccionado()
        if producto is None:
            QMessageBox.warning(self, "Atención", "Seleccione un producto de la lista.")
            return
        cantidad = redondear_cantidad(a_decimal(f"{self.cantidad.value():.3f}"))
        for p in self.partidas:  # si ya está, se suma la cantidad
            if p["producto_id"] == producto["id"]:
                p["cantidad"] += cantidad
                p["importe"] = importe_partida(p["precio"], p["cantidad"])
                break
        else:
            self.partidas.append({
                "producto_id": producto["id"], "descripcion": producto["nombre"],
                "unidad": producto["unidad"], "precio": producto["precio"], "cantidad": cantidad,
                "importe": importe_partida(producto["precio"], cantidad),
            })
        self.cantidad.setValue(1)
        self._dibujar_partidas()

    def quitar_partida(self, producto_id):
        self.partidas = [p for p in self.partidas if p["producto_id"] != producto_id]
        self._dibujar_partidas()

    def _dibujar_partidas(self):
        self.tabla.setRowCount(len(self.partidas))
        for fila, p in enumerate(self.partidas):
            self.tabla.setItem(fila, 0, celda(p["descripcion"]))
            self.tabla.setItem(fila, 1, celda(p["unidad"]))
            self.tabla.setItem(fila, 2, celda(formato_moneda(p["precio"]), True))
            self.tabla.setItem(fila, 3, celda(formato_cantidad(p["cantidad"]), True))
            self.tabla.setItem(fila, 4, celda(formato_moneda(p["importe"]), True))
            self.tabla.setCellWidget(fila, 5, contenedor_botones(crear_boton(
                "🗑️", "peligro", lambda _=False, i=p["producto_id"]: self.quitar_partida(i),
                "Quitar", en_tabla=True)))
        self._actualizar_totales()

    def _tasa_iva(self):
        return a_decimal(f"{self.iva.value():.2f}")

    def _actualizar_totales(self):
        t = calcular_totales(self.partidas, self._tasa_iva())
        self.lbl_subtotal.setText(f"Subtotal: {formato_moneda(t.subtotal)}")
        self.lbl_iva.setText(f"IVA: {formato_moneda(t.iva)}")
        self.lbl_total.setText(f"TOTAL: {formato_moneda(t.total)}")

    # Guardado
    def _items(self):
        return [{"producto_id": p["producto_id"], "cantidad": p["cantidad"], "precio": p["precio"],
                 "descripcion": p["descripcion"]} for p in self.partidas]

    def guardar(self):
        cliente_id = self.cliente_combo.currentData()
        try:
            if self.factura_id:
                repositorio.actualizar_factura(self.factura_id, cliente_id, self._items(),
                                               self._tasa_iva())
            else:
                nuevo_id = repositorio.guardar_factura(cliente_id, self._items(), self._tasa_iva())
        except Exception as e:
            mostrar_error(self, e)
            return
        bus.facturas_cambiadas.emit()

        if self.factura_id:
            QMessageBox.information(self, "Éxito", f"Factura #{self.factura_id} actualizada.")
            self.close()
            return

        if confirmar(self, "Factura guardada",
                     f"Factura #{nuevo_id} guardada correctamente.\n¿Desea generar el PDF ahora?"):
            exportar(self, nuevo_id, "pdf")
        self.partidas = []
        self._dibujar_partidas()
