"""Componentes y utilidades reutilizables de la interfaz."""
import logging

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QHeaderView, QMessageBox, QPushButton, QTableWidget,
    QTableWidgetItem, QWidget,
)

from core.excepciones import ErrorFacturacion, ErrorNegocio, ErrorValidacion, RegistroNoEncontrado

log = logging.getLogger(__name__)


def crear_boton(texto, variante="primario", al_pulsar=None, tooltip=None, en_tabla=False):
    boton = QPushButton(texto)
    boton.setProperty("variante", variante)
    if en_tabla:
        boton.setProperty("tabla", True)
    boton.setCursor(Qt.PointingHandCursor)
    if tooltip:
        boton.setToolTip(tooltip)
    if al_pulsar:
        boton.clicked.connect(al_pulsar)
    return boton


def contenedor_botones(*botones):
    """Agrupa varios botones en una sola celda de tabla."""
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(2, 2, 2, 2)
    lay.setSpacing(4)
    for b in botones:
        lay.addWidget(b)
    return w


def crear_tabla(encabezados, columnas_estiradas=(1,)):
    tabla = QTableWidget(0, len(encabezados))
    tabla.setHorizontalHeaderLabels(encabezados)
    tabla.setAlternatingRowColors(True)
    tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
    tabla.setSelectionBehavior(QAbstractItemView.SelectRows)
    tabla.verticalHeader().setVisible(False)
    cab = tabla.horizontalHeader()
    cab.setSectionResizeMode(QHeaderView.ResizeToContents)
    for col in columnas_estiradas:
        cab.setSectionResizeMode(col, QHeaderView.Stretch)
    return tabla


def celda(texto, alinear_derecha=False):
    item = QTableWidgetItem(str(texto))
    if alinear_derecha:
        item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
    return item


def filtrar_tabla(tabla, texto, columnas=None):
    """Oculta las filas cuyo texto (en las columnas indicadas) no contenga ``texto``."""
    texto = texto.strip().lower()
    columnas = columnas if columnas is not None else range(tabla.columnCount())
    for fila in range(tabla.rowCount()):
        coincide = not texto or any(
            (it := tabla.item(fila, col)) is not None and texto in it.text().lower()
            for col in columnas
        )
        tabla.setRowHidden(fila, not coincide)


def mostrar_error(padre, error, titulo="Error"):
    """Muestra una excepción al usuario con el nivel adecuado."""
    if isinstance(error, (ErrorValidacion, ErrorNegocio, RegistroNoEncontrado)):
        QMessageBox.warning(padre, "Atención", str(error))
    elif isinstance(error, ErrorFacturacion):
        QMessageBox.critical(padre, titulo, str(error))
    else:
        log.exception("Error inesperado", exc_info=error)
        QMessageBox.critical(padre, titulo, f"Ocurrió un error inesperado:\n{error}")


def confirmar(padre, titulo, mensaje) -> bool:
    return QMessageBox.question(padre, titulo, mensaje, QMessageBox.Yes | QMessageBox.No,
                                QMessageBox.No) == QMessageBox.Yes
