"""Excepciones propias del sistema.

Usar excepciones específicas permite a la interfaz distinguir entre un error
del usuario (datos inválidos), una regla de negocio y un fallo técnico, y
mostrar mensajes claros sin envolver el mismo texto varias veces.
"""


class ErrorFacturacion(Exception):
    """Clase base de todos los errores de la aplicación."""


class ErrorValidacion(ErrorFacturacion):
    """Los datos capturados por el usuario no son válidos."""


class ErrorNegocio(ErrorFacturacion):
    """La operación viola una regla de negocio (p. ej. borrar un cliente con facturas)."""


class RegistroNoEncontrado(ErrorFacturacion):
    """El registro solicitado no existe en la base de datos."""


class ErrorCorreo(ErrorFacturacion):
    """Fallo al enviar un correo electrónico."""
