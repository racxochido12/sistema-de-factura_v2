"""Diálogo para capturar los datos de la empresa emisora (aparecen en PDF y XML)."""
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLineEdit, QMessageBox

from core.validaciones import email_valido, rfc_valido
from db import repositorio
from ui.eventos import bus
from ui.widgets import mostrar_error


class DialogoEmisor(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Datos del emisor")
        self.setMinimumWidth(480)
        form = QFormLayout(self)
        datos = repositorio.obtener_emisor()
        self.campos = {}
        for clave, etiqueta in [("nombre", "Razón social:"), ("rfc", "RFC:"),
                                ("direccion", "Dirección:"), ("email", "Email:"),
                                ("telefono", "Teléfono:")]:
            campo = QLineEdit(datos[clave])
            self.campos[clave] = campo
            form.addRow(etiqueta, campo)
        botones = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        botones.accepted.connect(self.guardar)
        botones.rejected.connect(self.reject)
        form.addRow(botones)

    def valores(self):
        return {k: c.text() for k, c in self.campos.items()}

    def guardar(self):
        v = self.valores()
        avisos = []
        if v["rfc"].strip() and not rfc_valido(v["rfc"]):
            avisos.append("El RFC no tiene un formato válido.")
        if v["email"].strip() and not email_valido(v["email"]):
            avisos.append("El email no tiene un formato válido.")
        if avisos:
            QMessageBox.warning(self, "Atención", "\n".join(avisos))
            return
        try:
            repositorio.guardar_emisor(**v)
            bus.emisor_cambiado.emit()
            self.accept()
        except Exception as e:
            mostrar_error(self, e)
