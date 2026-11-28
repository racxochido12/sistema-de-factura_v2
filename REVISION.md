# Revisión técnica — Sistema de Facturación v2

> Revisión del código contenido en `facturacion_mejorado_v2.zip` (≈2,500 líneas de Python: PyQt5 + SQLite + ReportLab).
> Los errores marcados con ✅ se **reprodujeron ejecutando la aplicación** (Qt en modo *offscreen*), no solo leyendo el código.

> **Estado (v2.1):** las mejoras 1–22, 24 y 25 de la sección 7 ya están aplicadas, y los
> errores E1–E14 están corregidos (varios con pruebas de regresión en `tests/`). La mejora 23
> (CFDI 4.0) se descartó a propósito: es un proyecto de portafolio. El código revisado abajo
> corresponde a la versión anterior (ZIP con PyQt5). Ver la sección 9.

---

## 1. Resumen

| Aspecto | Valoración |
|---|---|
| Funcionalidad cubierta | Buena: CRUD de clientes/productos/facturas, PDF, XML, correo, modo oscuro |
| Organización del código | Aceptable: separación `db/`, `ui/`, `utils/` |
| Calidad / mantenibilidad | Baja: mucho código duplicado, sin pruebas |
| Robustez | Baja: hay un error que **rompe el listado de facturas** |
| Validez fiscal (SAT/CFDI) | No apta: el XML no es un CFDI 4.0 |

---

## 2. Diagrama de flujo de funciones

```mermaid
flowchart TD
    A([python main.py]) --> B[verificar_directorios]
    B --> C[inicializar_db<br/>create_tables]
    C --> D[MenuPrincipal]

    D -->|CLIENTES| CL[ListadoClientes<br/>cargar_clientes]
    D -->|PRODUCTOS| PL[ListadoProductos<br/>cargar_productos]
    D -->|FACTURAS| FL[ListadoFacturas<br/>cargar_facturas]
    D -->|CREAR FACTURA| CF[CrearFactura]
    D -->|SALIR| Z([Fin])

    %% Clientes
    CL -->|buscar| CL1[filtrar_clientes]
    CL -->|➕| CL2[ClienteForm]
    CL -->|✏️| CL3[editar_cliente → ClienteForm edición]
    CL -->|🗑️| CL4{¿Tiene facturas?}
    CL2 & CL3 --> CL5[validar_datos] --> CL6[(agregar_cliente /<br/>actualizar_cliente)]
    CL4 -->|Sí| CLX[Error: no se elimina]
    CL4 -->|No| CL7[(DELETE clientes)]

    %% Productos
    PL -->|buscar| PL1[filtrar_productos]
    PL -->|➕ / ✏️| PL2[ProductoForm] --> PL3[validar_datos] --> PL4[(agregar_producto /<br/>actualizar_producto)]
    PL -->|🗑️| PL5{¿Está en facturas?}
    PL5 -->|No| PL6[(DELETE productos)]
    PL5 -->|Sí| PLX[Error: no se elimina]

    %% Facturas
    FL --> FLQ[(obtener_facturas_con_productos)]
    FL -->|📄 PDF| F1[QFileDialog → generar_pdf_factura]
    FL -->|📊 XML| F2[QFileDialog → generar_xml_factura]
    FL -->|👁️| F3[vista_previa_factura HTML]
    FL -->|✏️| F4[EditarFactura] --> F4a[cargar_datos_factura] --> F4b[(actualizar_factura)]
    FL -->|📧| F5[Diálogo correo] --> F5a[genera PDF/XML temporales] --> F5b[ConfiguracionEmail SMTP] --> F5c[enviar_email]
    FL -->|🗑️| F6[(eliminar_factura)]
    FL -->|➕| CF

    %% Crear factura
    CF --> CF1[Seleccionar cliente]
    CF1 --> CF2[agregar_producto_a_tabla] --> CF3[actualizar_totales]
    CF3 --> CF2
    CF3 -->|💾| CF4{¿Hay productos?}
    CF4 -->|No| CFX[Aviso]
    CF4 -->|Sí| CF5[(guardar_factura<br/>facturas + factura_detalle)]
    CF5 --> CF6{¿Generar PDF?}
    CF6 -->|Sí| F1

    F1 & F2 & F5a --> DET[(obtener_factura_detalle)]

    classDef bug fill:#ffcdd2,stroke:#c62828,color:#000;
    class FL,FLQ,F5,CF2 bug;
```

Los nodos en **rojo** son las funciones donde hay errores confirmados (ver sección 5).

### Modelo de datos

```mermaid
erDiagram
    clientes ||--o{ facturas : "emite"
    facturas ||--|{ factura_detalle : "contiene"
    productos ||--o{ factura_detalle : "aparece en"
    clientes {
        int id PK
        text nombre
        text rfc UK
        text direccion
        text email
    }
    productos {
        int id PK
        text nombre
        text descripcion
        real precio
        text unidad
        text clave_sat
    }
    facturas {
        int id PK
        int cliente_id FK
        text fecha
        real subtotal
        real iva
        real total
    }
    factura_detalle {
        int id PK
        int factura_id FK
        int producto_id FK
        int cantidad
        real precio_unitario
        real subtotal
    }
```

---

## 3. Fortalezas

1. **Estructura en capas** clara (`db`, `ui`, `utils`) — fácil de ubicar cada responsabilidad.
2. **Consultas parametrizadas** (`?`) en todo el módulo de BD → no hay inyección SQL.
3. **Transacciones** con `commit/rollback` al guardar, actualizar y eliminar facturas.
4. **Integridad referencial**: `PRAGMA foreign_keys = ON`, RFC `UNIQUE`, y se impide borrar clientes/productos usados en facturas.
5. **El precio se congela** en `factura_detalle.precio_unitario`: cambiar el precio de un producto no altera facturas pasadas (decisión correcta).
6. **Clase base `BaseWindow`** que centraliza cabecera, estilos y modo oscuro.
7. **La contraseña SMTP no se guarda en disco** (buena práctica de seguridad).
8. UX cuidada: buscadores en tiempo real, confirmación antes de borrar, diálogo para elegir dónde guardar PDF/XML, vista previa.

## 4. Debilidades

1. **Código duplicado masivo**: `CrearFactura` y `EditarFactura` comparten ~250 líneas casi idénticas; los estilos de botones (verde/rojo) se repiten más de 10 veces; el toggle de modo oscuro se copia en cada ventana.
2. **Rutas relativas al directorio actual** (`assets/logo.png`, `facturacion.db`, `config/`): si se ejecuta desde otra carpeta, se crea una BD vacía nueva y no aparece el logo.
3. **Dinero con `float`** (`REAL`): `3 × 0.10` se guarda como `0.30000000000000004` ✅.
4. **Lógica de negocio dentro de la UI** (cálculo de totales duplicado en la UI y en la BD).
5. **Datos en la tabla Qt como fuente de verdad**: se leen precios/cantidades parseando texto de las celdas.
6. **Sin pruebas automatizadas**, sin `requirements.txt`, sin `.gitignore`.
7. **El código fuente está dentro de un ZIP** en el repositorio: Git no puede mostrar diferencias ni historial por archivo.
8. **Operaciones bloqueantes en el hilo de la UI** (envío SMTP sin `timeout`): la ventana se congela.
9. **Conexión a BD creada al importar el módulo** (`db = DatabaseManager()`), dificulta pruebas y configuración.
10. **Licencia contradictoria**: `LICENSE` es GPL‑3.0 (software libre) pero el README dice “propiedad de su creador y protegido por derechos de autor”.

## 5. Errores encontrados

| # | Severidad | Archivo | Error | Estado |
|---|---|---|---|---|
| E1 | 🔴 Crítico | `ui/factura.py:120` | Falta `import QWidget`. Al existir **cualquier** factura, el listado lanza `NameError` y muestra *“No se pudieron cargar las facturas: name 'QWidget' is not defined”*. Los botones PDF/XML/editar/eliminar de la lista no funcionan. | ✅ Reproducido |
| E2 | 🔴 Alto | `ui/factura.py:680, 950, 1016` | El botón 🗑️ de cada fila guarda el **índice de fila al crearse** (`lambda r=row`). Tras borrar una fila, los índices se desplazan: los botones borran la fila equivocada o **no hacen nada**. | ✅ Reproducido |
| E3 | 🟠 Medio | `ui/factura.py:376-378` | El correo del cliente se toma del índice 4, que es la **dirección**, no el email (la consulta `obtener_factura_detalle` ni siquiera selecciona `email`). El campo “Para:” se rellena con la dirección postal. | ✅ Reproducido |
| E4 | 🟠 Medio | `utils/pdf_generator.py:770` | Los textos se pasan a `Paragraph` sin escapar: un cliente llamado `Pérez <Hijos> & Cía` aparece en el PDF como `Pérez & Cía` (se pierde texto; con otros caracteres puede fallar). Lo mismo en la vista previa HTML. | ✅ Reproducido |
| E5 | 🟠 Medio | `ui/factura.py:707` | Si no hay clientes, `currentData()` es `None` → error crudo de SQLite *“NOT NULL constraint failed”*. No se valida antes. | ✅ Reproducido |
| E6 | 🟡 Bajo | `db/database.py:299` | `subtotal` se guarda sin redondear (ver Debilidad 3). | ✅ Reproducido |
| E7 | 🟡 Bajo | `db/database.py:204-210` | El mensaje se envuelve dos veces: *“No se pudo eliminar el cliente: Error al eliminar cliente: No se puede…”*. | ✅ Reproducido |
| E8 | 🟡 Bajo | `ui/base.py`, `ui/*.py` | Modo oscuro incompleto: las tablas tienen `background-color: white` en línea y las etiquetas `color:#0D47A1`, que sobrescriben el tema oscuro. Además, al propagar el modo a otras ventanas su casilla no se marca (estado inconsistente). | Por lectura |
| E9 | 🟡 Bajo | `ui/cliente.py`, `ui/producto.py`, `ui/factura.py` | Las listas solo se recargan si se pulsa “VOLVER AL MENÚ”; si el formulario se cierra con la X o con `self.close()` (EditarFactura), la lista queda desactualizada. | Por lectura |
| E10 | 🟡 Bajo | `ui/factura.py` (CrearFactura) | Clientes/productos se cargan una sola vez: los creados después no aparecen hasta reabrir la ventana. | Por lectura |
| E11 | 🟡 Bajo | `ui/menu.py:267` | Reabrir un módulo sustituye `self.ventana_x`; la ventana anterior pierde su referencia y Qt la destruye. | Por lectura |
| E12 | 🟡 Bajo | `ui/cliente.py:425` | `obtener_cliente_por_id` puede lanzar excepción sin `try` → cierre inesperado. | Por lectura |
| E13 | 🟡 Bajo | `ui/cliente.py:541` | En modo edición, tras guardar se vacían los campos pero la ventana sigue en modo edición del mismo ID. | Por lectura |
| E14 | ⚪ Info | `main.py:9` | `verificar_directorios` crea `ui/`, `db/`, `utils/` vacíos si faltan — inútil, porque los `import` ya habrían fallado antes. | Por lectura |

## 6. Ventajas y desventajas de la tecnología elegida

| | Ventajas | Desventajas |
|---|---|---|
| **PyQt5** | Interfaz nativa, rica en widgets, sin servidor | Licencia GPL/comercial; PyQt6/PySide6 ya son la versión actual; app solo de escritorio |
| **SQLite** | Cero configuración, un solo archivo, transaccional | Un solo usuario a la vez; sin tipo decimal nativo |
| **ReportLab** | PDF de calidad, control total del diseño | API verbosa; `Paragraph` interpreta marcado (requiere escapar) |
| **SMTP directo** | Sin dependencias externas | Pide contraseña cada vez; con Gmail requiere “contraseña de aplicación”; bloquea la UI |
| **XML propio** | Simple de generar | No es CFDI 4.0: sin validez ante el SAT (falta emisor, régimen, uso CFDI, timbrado PAC, sello) |

---

## 7. Listado de mejoras (priorizado)

### 🔴 Prioridad alta — corregir ya
1. **Importar `QWidget`** en `ui/factura.py` (E1). Una línea arregla todo el listado de facturas.
2. **Borrado de filas por botón**: obtener la fila real en el momento del clic, p. ej. `row = self.tabla.indexAt(btn.pos()).row()` o buscar por `producto_id` (E2).
3. **Incluir `c.email`** en `obtener_factura_detalle` y usarlo en el diálogo de correo (E3).
4. **Escapar texto** con `xml.sax.saxutils.escape()` en PDF y `html.escape()` en la vista previa (E4).
5. **Validar** que haya cliente seleccionado antes de guardar factura (E5).
6. **Rutas absolutas** basadas en `Path(__file__).resolve().parent` para BD, assets y config.

### 🟠 Prioridad media — calidad y mantenibilidad
7. **Unificar `CrearFactura` y `EditarFactura`** en una clase `FormularioFactura(factura_id=None)`.
8. **Mover el modo oscuro a `BaseWindow`** (crear el checkbox ahí) y guardar la preferencia con `QSettings`; aplicar el tema con `QApplication.setStyleSheet()` una sola vez en lugar de por ventana.
9. **Centralizar estilos** en un archivo `.qss` o en un módulo `ui/estilos.py` (eliminar los >10 bloques CSS repetidos).
10. **Usar `Decimal`** para importes y guardarlos como enteros en centavos (o `TEXT`) en SQLite; redondear con `ROUND_HALF_UP`.
11. **Capa de servicios**: mover el cálculo de subtotal/IVA/total a una función única (`calcular_totales(items, iva)`) usada por UI y BD.
12. **Refrescar listas con señales Qt**: emitir una señal `guardado = pyqtSignal()` desde los formularios y conectarla a `cargar_*`.
13. **Envío de correo en un `QThread`** y `smtplib.SMTP(..., timeout=30)`; soportar SSL (puerto 465).
14. **Excepciones propias** (`ErrorNegocio`) en vez de `Exception` genérica re‑envuelta; usar `logging` en vez de `print`.
15. **Validaciones**: formato de RFC (regex de 12/13 caracteres), formato de email, cantidades decimales (kg, horas).

### 🟡 Prioridad baja — proyecto y crecimiento
16. **Descomprimir el ZIP en el repositorio** y versionar el código fuente directamente.
17. Añadir `requirements.txt`, `.gitignore` (`*.db`, `__pycache__/`, `config/email_config.json`).
18. **Pruebas con `pytest`** para `db/database.py` (usar BD en memoria `:memory:`) y `pytest-qt` para la UI.
19. **Resolver la licencia**: elegir GPL‑3.0 o “todos los derechos reservados” y alinear README y `LICENSE`.
20. **Cancelar en vez de borrar facturas** (campo `estado`), para no dejar huecos en el folio — práctica habitual en facturación.
21. Datos del **emisor** (empresa) configurables y mostrados en PDF/XML.
22. Índices en `facturas(cliente_id)` y `factura_detalle(factura_id)`; evitar el patrón N+1 de `obtener_facturas_con_productos` con `GROUP_CONCAT`.
23. **Ruta futura a CFDI 4.0**: estructura oficial del SAT, catálogos (`c_ClaveProdServ`, `c_ClaveUnidad`), régimen fiscal, uso CFDI y timbrado con un PAC.
24. Migrar a **PySide6** (licencia LGPL, más permisiva) o PyQt6.
25. Empaquetar con **PyInstaller** para distribuir un ejecutable.

---

## 8. Conceptos que vale la pena llevar a futuros proyectos

- **Cierres (lambdas) en bucles**: capturar un valor con `lambda r=row` congela ese valor; si los datos cambian (filas que se borran), el valor queda obsoleto → buscar el dato en el momento del clic.
- **Nunca `float` para dinero** → `Decimal` o centavos enteros.
- **Escapar siempre** los datos del usuario al insertarlos en HTML, XML o marcado de PDF.
- **Rutas relativas a `__file__`**, no al directorio de trabajo.
- **DRY** (*Don’t Repeat Yourself*): si dos clases son 90 % iguales, deben ser una con parámetros.
- **Señales y slots** de Qt para comunicar ventanas en lugar de depender de un botón concreto.
- **No bloquear el hilo de la UI** con red o disco lento (`QThread`, `QThreadPool`).

---

## 9. Mejoras aplicadas (v2.1)

| # | Mejora | Dónde |
|---|---|---|
| 1 | Error de `QWidget` eliminado (nueva UI); prueba de regresión | `ui/factura.py`, `tests/test_ui.py` |
| 2 | Las partidas viven en una lista; el botón quitar usa el `producto_id` | `FormularioFactura.quitar_partida` |
| 3 | El email del cliente se usa en el diálogo de correo | `ui/correo.py` |
| 4 | Escape en PDF (`saxutils.escape`), HTML (`html.escape`) y XML (ElementTree) | `utils/` |
| 5 | Validación de cliente, partidas, cantidad e IVA antes de guardar | `db/repositorio.py` |
| 6 | Rutas absolutas (compatibles con PyInstaller) | `core/rutas.py` |
| 7 | `CrearFactura` + `EditarFactura` → `FormularioFactura(factura_id=None)` | `ui/factura.py` |
| 8 | Tema global con `QSettings` y señal `cambiado` sincronizada | `ui/tema.py`, `ui/base.py` |
| 9 | QSS centralizado con variantes de botón; sin estilos en línea | `ui/estilos.py` |
| 10 | `Decimal` + centavos enteros en BD, `ROUND_HALF_UP` | `core/dinero.py` |
| 11 | `calcular_totales()` único para UI y BD | `core/servicios.py` |
| 12 | Bus de señales `clientes/productos/facturas_cambiados` | `ui/eventos.py` |
| 13 | Correo en `QThread`, `timeout=30`, STARTTLS o SSL | `ui/correo.py`, `utils/email_sender.py` |
| 14 | Excepciones propias y `logging` con rotación | `core/excepciones.py`, `core/registro.py` |
| 15 | Validación de RFC y email; cantidades con 3 decimales | `core/validaciones.py` |
| 16 | Código fuera del ZIP, versionado directamente | raíz del repo |
| 17 | `requirements.txt`, `requirements-dev.txt`, `.gitignore` | raíz |
| 18 | 48 pruebas con `pytest` y `pytest-qt` | `tests/` |
| 19 | Licencia unificada: MIT en README y `LICENSE` (antes GPL‑3.0) | `LICENSE`, `README.md` |
| 20 | Cancelación con motivo y fecha; el folio se conserva | `cancelar_factura()` |
| 21 | Datos del emisor configurables (PDF, XML, vista previa) | `ui/emisor.py` |
| 22 | Índices + `GROUP_CONCAT` (una sola consulta para el listado) | `db/conexion.py`, `obtener_facturas()` |
| 23 | *Descartada (CFDI 4.0)* | — |
| 24 | Migración a PySide6 (LGPL) | `ui/` |
| 25 | Empaquetado con PyInstaller | `facturacion.spec` |

Extra: migración automática de bases de datos de la versión anterior (`PRAGMA user_version`).
