"""Envío de correo por SMTP (sin dependencias de la interfaz gráfica).

La función es *bloqueante*; la interfaz la ejecuta en un hilo aparte
(``ui/correo.py``) para que la ventana no se congele.
"""
import logging
import mimetypes
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path

from core.excepciones import ErrorCorreo

log = logging.getLogger(__name__)
TIMEOUT_SEGUNDOS = 30


@dataclass
class ConfigSMTP:
    servidor: str
    puerto: int
    usuario: str
    password: str
    usar_ssl: bool = False  # True → SMTP_SSL (puerto 465); False → STARTTLS (puerto 587)


def construir_mensaje(remitente, destinatario, asunto, cuerpo, adjuntos=()) -> EmailMessage:
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = remitente, destinatario, asunto
    msg.set_content(cuerpo)
    for ruta in map(Path, adjuntos):
        tipo, _ = mimetypes.guess_type(ruta.name)
        principal, secundario = (tipo or "application/octet-stream").split("/", 1)
        msg.add_attachment(ruta.read_bytes(), maintype=principal, subtype=secundario,
                           filename=ruta.name)
    return msg


def enviar_correo(config: ConfigSMTP, destinatario, asunto, cuerpo, adjuntos=()):
    """Envía el correo; lanza ErrorCorreo con un mensaje entendible si falla."""
    msg = construir_mensaje(config.usuario, destinatario, asunto, cuerpo, adjuntos)
    contexto = ssl.create_default_context()
    try:
        if config.usar_ssl:
            servidor = smtplib.SMTP_SSL(config.servidor, config.puerto, timeout=TIMEOUT_SEGUNDOS,
                                        context=contexto)
        else:
            servidor = smtplib.SMTP(config.servidor, config.puerto, timeout=TIMEOUT_SEGUNDOS)
        with servidor:
            if not config.usar_ssl:
                servidor.starttls(context=contexto)
            servidor.login(config.usuario, config.password)
            servidor.send_message(msg)
        log.info("Correo enviado a %s (%s)", destinatario, asunto)
    except smtplib.SMTPAuthenticationError as e:
        raise ErrorCorreo("Usuario o contraseña incorrectos. Con Gmail use una "
                          "'contraseña de aplicación'.") from e
    except (OSError, smtplib.SMTPException) as e:
        log.exception("Error al enviar correo")
        raise ErrorCorreo(f"No se pudo enviar el correo: {e}") from e
