# sistema-de-factura_v2
Estoy en la creación de un sistema de facturación para Futuros proyectos y aprendizaje.
Creado con Python 
# Sistema de Facturación Mejorado

Este es un sistema de facturación completo desarrollado en Python con PyQt5, diseñado para gestionar clientes, productos y facturas de manera eficiente.

## Características

- **Interfaz gráfica moderna** con soporte para modo oscuro
- **Gestión de clientes** con búsqueda, edición y eliminación
- **Gestión de productos** con búsqueda, descripción detallada, edición y eliminación
- **Gestión de facturas** con búsqueda, vista previa, edición y eliminación
- **Exportación de facturas** a PDF y XML con selección de ubicación
- **Envío de facturas** por correo electrónico
- **Base de datos SQLite** para almacenamiento persistente

## Requisitos

- Python 3.6 o superior
- PyQt5
- ReportLab (para generación de PDF)

## Instalación

1. Asegúrate de tener Python instalado en tu sistema
2. Instala las dependencias necesarias:

```
pip install PyQt5 reportlab
```

3. Ejecuta el programa:

```
python main.py
```

## Estructura del Proyecto

- **assets/**: Recursos gráficos (logo, imágenes)
- **db/**: Módulo de base de datos
- **ui/**: Interfaces de usuario
- **utils/**: Utilidades (generación de PDF, XML, envío de correos)
- **config/**: Archivos de configuración
- **main.py**: Punto de entrada principal

## Uso

### Menú Principal

El menú principal permite acceder a todas las funcionalidades del sistema:
- Gestión de clientes
- Gestión de productos
- Gestión de facturas
- Creación de facturas

### Clientes

- Ver listado de clientes con buscador
- Agregar nuevos clientes
- Editar datos de clientes existentes
- Eliminar clientes (si no tienen facturas asociadas)

### Productos

- Ver listado de productos con buscador
- Ver descripción detallada de productos
- Agregar nuevos productos
- Editar datos de productos existentes
- Eliminar productos (si no están en facturas)

### Facturas

- Ver listado de facturas con buscador
- Ver productos incluidos en cada factura
- Crear nuevas facturas
- Editar facturas existentes
- Eliminar facturas
- Exportar facturas a PDF y XML
- Ver vista previa de facturas
- Enviar facturas por correo electrónico

## Modo Oscuro

Todas las interfaces incluyen un toggle para activar/desactivar el modo oscuro, que se sincroniza entre todas las ventanas abiertas.

## Licencia

Este software es propiedad de su creador y está protegido por las leyes de derechos de autor.
