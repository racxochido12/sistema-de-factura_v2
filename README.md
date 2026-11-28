# Sistema de Facturación v2

Aplicación de escritorio en **Python + PySide6 (Qt 6)** para gestionar clientes, productos y
facturas, con exportación a **PDF** y **XML**, envío por **correo** y **modo oscuro**.

> Proyecto de portafolio y aprendizaje. Los documentos generados **no tienen validez fiscal**
> (no son CFDI timbrados ante el SAT).

![Listado de facturas](docs/capturas/facturas_light.png)

## Características

- **Clientes**: alta, edición, eliminación y búsqueda; validación de RFC y email.
- **Productos**: precio exacto (sin errores de `float`), unidad y clave SAT.
- **Facturas**: un solo formulario para crear y editar, cantidades decimales (kg, horas),
  tasa de IVA configurable y totales calculados con `Decimal`.
- **Cancelación** en lugar de borrado: el folio se conserva y queda el motivo.
- **Exportación** a PDF (ReportLab) y XML, con los datos del **emisor** configurables.
- **Envío por correo** (SMTP con STARTTLS o SSL) en segundo plano, sin congelar la ventana.
- **Modo oscuro** que se aplica a toda la app, se sincroniza entre ventanas y se recuerda.
- **Pruebas automatizadas** con `pytest` y `pytest-qt` (48 pruebas).
- **Ejecutable** distribuible con PyInstaller.

## Inicio rápido

```bash
pip install -r requirements.txt
```

```bash
python main.py --demo
```

`--demo` carga clientes y productos de ejemplo la primera vez. Instrucciones completas,
tecnologías y guía de uso en el **[Manual](MANUAL.md)**.

## Estructura

```
main.py            Punto de entrada
core/              Lógica pura: dinero (Decimal), validaciones, totales, rutas, excepciones, logging
db/                SQLite: conexión, migraciones (PRAGMA user_version) y repositorio CRUD
utils/             Generadores de PDF, XML, vista previa HTML y envío de correo
ui/                Ventanas PySide6, estilos QSS, tema y bus de eventos (señales)
tests/             Pruebas con pytest / pytest-qt
assets/            Logo e imágenes
docs/capturas/     Capturas de pantalla
facturacion.spec   Configuración de PyInstaller
```

## Pruebas

```bash
pip install -r requirements-dev.txt
```

```bash
python -m pytest
```

## Documentación

- [MANUAL.md](MANUAL.md) — tecnologías, instalación y manual de uso.
- [REVISION.md](REVISION.md) — revisión técnica de la versión anterior y mejoras aplicadas.

## Licencia

Distribuido bajo la licencia **GNU GPL v3.0**. Consulta el archivo [LICENSE](LICENSE).
