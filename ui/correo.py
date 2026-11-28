"""Diálogo de envío de factura por correo.

El envío se hace en un ``QThread`` para que la interfaz no se congele mientras
se conecta al servidor SMTP. La configuración (servidor, puerto, usuario, SSL)
se recuerda con ``QSettings``; la contraseña **nunca** se guarda.
"""
import tempfile
from pathlib import Path

from PySide6.QtCore import QSettings, QThread, Signal
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QFormLayout, QGroupBox, QHBoxLayout, QLineEdit, QMessageBox, QSpinBox,
    QTextEdit, QVBoxLayout,
)

from core.validaciones import email_valido
from utils.email_sender import ConfigSMTP, enviar_correo
from utils.pdf_generator import generar_pdf_factura
from utils.xml_generator import generar_xml_factura
from ui.widgets import crear_boton, mostrar_error


class HiloEnvio(QThread):
    """Ejecuta ``enviar_correo`` fuera del hilo de la interfaz."""
    terminado = Signal(bool, str)  # (éxito, mensaje de error)

    def __init__(self, config, destinatario, asunto, cuerpo, adjuntos, parent=None):
        super().__init__(parent)
        self.args = (config, destinatario, asunto, cuerpo, adjuntos)

    def run(self):
        try:
            enviar_correo(*self.args)
            self.terminado.emit(True, "")
        except Exception as e:  # se informa a la UI mediante la señal
            self.terminado.emit(False, str(e))


class DialogoCorreo(QDialog):
    def __init__(self, factura, parent=None):
        super().__init__(parent)
        self.factura = factura
        self.hilo = None
        self._dir_temporal = tempfile.TemporaryDirectory(prefix="facturacion_")
        self.setWindowTitle(f"Enviar factura #{factura['id']} por correo")
        self.setMinimumSize(540, 560)

        lay = QVBoxLayout(self)

        # Mensaje
        msg = QGroupBox("Mensaje")
        f = QFormLayout(msg)
        self.para = QLineEdit(factura["cliente"]["email"])
        self.asunto = QLineEdit(f"Factura #{factura['id']}")
        self.cuerpo = QTextEdit()
        self.cuerpo.setPlainText(
            f"Estimado(a) {factura['cliente']['nombre']}:\n\n"
            f"Adjunto encontrará la factura #{factura['id']} con fecha {factura['fecha']}.\n\n"
            f"Gracias por su preferencia.\n\nSaludos cordiales,\n"
            f"{factura['emisor']['nombre'] or 'Sistema de Facturación'}")
        self.adj_pdf = QCheckBox("Adjuntar PDF", checked=True)
        self.adj_xml = QCheckBox("Adjuntar XML", checked=True)
        adjuntos = QHBoxLayout()
        adjuntos.addWidget(self.adj_pdf)
        adjuntos.addWidget(self.adj_xml)
        adjuntos.addStretch()
        f.addRow("Para:", self.para)
        f.addRow("Asunto:", self.asunto)
        f.addRow("Mensaje:", self.cuerpo)
        f.addRow(adjuntos)
        lay.addWidget(msg)

        # Configuración SMTP
        s = QSettings()
        smtp = QGroupBox("Cuenta de envío (SMTP)")
        g = QFormLayout(smtp)
        self.servidor = QLineEdit(s.value("smtp/servidor", "smtp.gmail.com"))
        self.puerto = QSpinBox(minimum=1, maximum=65535)
        self.puerto.setValue(int(s.value("smtp/puerto", 587)))
        self.usuario = QLineEdit(s.value("smtp/usuario", ""))
        self.password = QLineEdit(echoMode=QLineEdit.Password,
                                  placeholderText="No se guarda. Gmail: contraseña de aplicación")
        self.ssl = QCheckBox("Usar SSL directo (puerto 465). Sin marcar: STARTTLS (587)")
        self.ssl.setChecked(s.value("smtp/ssl", False, type=bool))
        self.ssl.toggled.connect(lambda on: self.puerto.setValue(465 if on else 587))
        g.addRow("Servidor:", self.servidor)
        g.addRow("Puerto:", self.puerto)
        g.addRow("Usuario:", self.usuario)
        g.addRow("Contraseña:", self.password)
        g.addRow(self.ssl)
        lay.addWidget(smtp)

        botones = QHBoxLayout()
        botones.addStretch()
        botones.addWidget(crear_boton("Cancelar", "neutro", self.reject))
        self.btn_enviar = crear_boton("📧 Enviar", "exito", self.enviar)
        botones.addWidget(self.btn_enviar)
        lay.addLayout(botones)

    def _guardar_preferencias(self):
        s = QSettings()
        s.setValue("smtp/servidor", self.servidor.text().strip())
        s.setValue("smtp/puerto", self.puerto.value())
        s.setValue("smtp/usuario", self.usuario.text().strip())
        s.setValue("smtp/ssl", self.ssl.isChecked())

    def _validar(self):
        errores = []
        if not email_valido(self.para.text()):
            errores.append("Ingrese un email de destino válido.")
        if not self.servidor.text().strip():
            errores.append("Indique el servidor SMTP.")
        if not email_valido(self.usuario.text()):
            errores.append("Indique el usuario (email) de la cuenta de envío.")
        if not self.password.text():
            errores.append("Indique la contraseña de la cuenta de envío.")
        return errores

    def enviar(self):
        errores = self._validar()
        if errores:
            QMessageBox.warning(self, "Atención", "\n".join(errores))
            return
        try:
            carpeta = Path(self._dir_temporal.name)
            adjuntos = []
            fid = self.factura["id"]
            if self.adj_pdf.isChecked():
                adjuntos.append(generar_pdf_factura(fid, carpeta / f"factura_{fid}.pdf"))
            if self.adj_xml.isChecked():
                adjuntos.append(generar_xml_factura(fid, carpeta / f"factura_{fid}.xml"))
        except Exception as e:
            mostrar_error(self, e)
            return

        self._guardar_preferencias()
        config = ConfigSMTP(self.servidor.text().strip(), self.puerto.value(),
                            self.usuario.text().strip(), self.password.text(), self.ssl.isChecked())
        self.btn_enviar.setEnabled(False)
        self.btn_enviar.setText("Enviando…")
        self.hilo = HiloEnvio(config, self.para.text().strip(), self.asunto.text(),
                              self.cuerpo.toPlainText(), adjuntos, self)
        self.hilo.terminado.connect(self._al_terminar)
        self.hilo.start()

    def _al_terminar(self, ok, error):
        self.btn_enviar.setEnabled(True)
        self.btn_enviar.setText("📧 Enviar")
        if ok:
            QMessageBox.information(self, "Éxito", "Correo enviado correctamente.")
            self.accept()
        else:
            QMessageBox.critical(self, "Error", error)

    def done(self, resultado):
        # No cerrar el diálogo mientras el hilo sigue trabajando
        if self.hilo is not None and self.hilo.isRunning():
            QMessageBox.information(self, "Espere", "El correo se está enviando…")
            return
        self._dir_temporal.cleanup()
        super().done(resultado)
