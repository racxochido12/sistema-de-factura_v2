"""Bus de eventos de la aplicación (patrón *publicador/suscriptor* con señales Qt).

Cuando un formulario guarda datos emite una señal; cualquier ventana interesada
(listados, formulario de factura) se conecta y se actualiza sola, sin importar
cómo se cerró el formulario.
"""
from PySide6.QtCore import QObject, Signal


class BusEventos(QObject):
    clientes_cambiados = Signal()
    productos_cambiados = Signal()
    facturas_cambiadas = Signal()
    emisor_cambiado = Signal()


bus = BusEventos()
