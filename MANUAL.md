# Manual del Sistema de Facturación v2

Este manual tiene tres partes:

1. [Tecnologías utilizadas](#1-tecnologías-utilizadas)
2. [Instalación](#2-instalación)
3. [Manual de uso](#3-manual-de-uso)

> ⚠️ Proyecto de portafolio. Los PDF y XML que genera **no son facturas fiscales** (CFDI): no
> están timbrados por un PAC ni tienen validez ante el SAT.

---

## 1. Tecnologías utilizadas

### 1.1 Lenguaje y bibliotecas principales

| Tecnología | Versión | Para qué se usa en el proyecto |
|---|---|---|
| **Python** | 3.10 o superior | Lenguaje de todo el sistema |
| **PySide6** (Qt 6) | 6.6 o superior | Interfaz gráfica de escritorio: ventanas, tablas, formularios, diálogos, hilos (`QThread`), señales y preferencias (`QSettings`) |
| **SQLite** (`sqlite3`, incluido en Python) | — | Base de datos local en un solo archivo (`data/facturacion.db`) |
| **ReportLab** | 4.x | Generación de la factura en PDF |

### 1.2 Módulos de la biblioteca estándar de Python

| Módulo | Uso |
|---|---|
| `decimal` | Importes exactos con redondeo comercial (`ROUND_HALF_UP`); evita errores como `0.1 × 3 = 0.30000000000000004` |
| `xml.etree.ElementTree` | Exportación de la factura a XML (escapa automáticamente `&`, `<`, `>`) |
| `smtplib`, `ssl`, `email` | Envío de correos con PDF y XML adjuntos (STARTTLS o SSL) |
| `logging` | Registro de eventos y errores en `data/logs/facturacion.log` (con rotación) |
| `pathlib` | Rutas absolutas independientes de la carpeta desde la que se ejecuta |
| `dataclasses`, `re`, `html`, `tempfile` | Estructuras de datos, validación de RFC/email, escape de HTML y archivos temporales |

### 1.3 Herramientas de desarrollo

| Herramienta | Uso |
|---|---|
| **pytest** | Pruebas automatizadas (lógica, base de datos y documentos) |
| **pytest-qt** | Pruebas de la interfaz gráfica sin abrir ventanas |
| **pypdf** | Leer el texto de los PDF generados dentro de las pruebas |
| **PyInstaller** | Empaquetar la app como ejecutable que no necesita Python instalado |
| **Git / GitHub** | Control de versiones |

### 1.4 Arquitectura

La aplicación está organizada en **capas**: cada capa solo conoce a la de abajo.

```mermaid
flowchart TD
    UI["ui/ — Ventanas PySide6<br/>(menú, listados, formularios, diálogos)"]
    BUS["ui/eventos.py — Bus de señales<br/>clientes / productos / facturas cambiados"]
    UTILS["utils/ — PDF, XML, vista previa, correo"]
    REPO["db/repositorio.py — CRUD y reglas de negocio"]
    CORE["core/ — dinero, validaciones, totales,<br/>excepciones, rutas, logging"]
    CONN["db/conexion.py — conexión y migraciones"]
    DB[("SQLite<br/>data/facturacion.db")]

    UI --> BUS
    UI --> UTILS
    UI --> REPO
    UTILS --> REPO
    REPO --> CORE
    REPO --> CONN --> DB
    UTILS --> CORE
```

**Conceptos y patrones aplicados** (útiles para futuros proyectos):

| Concepto | Dónde verlo |
|---|---|
| Dinero como `Decimal` en memoria y **centavos enteros** en la base de datos | `core/dinero.py`, `db/conexion.py` |
| Lógica de negocio **en un solo lugar** (la UI y la BD calculan igual) | `core/servicios.py` → `calcular_totales()` |
| **Excepciones propias** para distinguir error del usuario, regla de negocio y fallo técnico | `core/excepciones.py`, `ui/widgets.py` → `mostrar_error()` |
| **Migraciones** de esquema con `PRAGMA user_version` (incluida la migración desde la v1) | `db/conexion.py` |
| **Publicador/suscriptor** con señales Qt: las ventanas se actualizan solas | `ui/eventos.py` |
| **Modelo como fuente de verdad**: la tabla solo dibuja `self.partidas` | `ui/factura.py` → `FormularioFactura` |
| **Hilos** para no congelar la interfaz durante operaciones de red | `ui/correo.py` → `HiloEnvio` |
| **Estilos centralizados** (QSS) con temas claro/oscuro y variantes de botón | `ui/estilos.py`, `ui/tema.py` |
| **Escape de datos** del usuario en HTML, XML y PDF | `utils/` |
| **Rutas absolutas** basadas en `__file__` (y compatibles con PyInstaller) | `core/rutas.py` |
| Borrado lógico: **cancelar** facturas en lugar de eliminarlas | `db/repositorio.py` → `cancelar_factura()` |

### 1.5 Modelo de datos

```mermaid
erDiagram
    clientes ||--o{ facturas : "recibe"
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
        int precio_centavos
        text unidad
        text clave_sat
    }
    facturas {
        int id PK
        int cliente_id FK
        text fecha
        text iva_tasa
        int subtotal_centavos
        int iva_centavos
        int total_centavos
        text estado
        text fecha_cancelacion
        text motivo_cancelacion
    }
    factura_detalle {
        int id PK
        int factura_id FK
        int producto_id FK
        text descripcion
        text unidad
        text cantidad
        int precio_unitario_centavos
        int importe_centavos
    }
    emisor {
        int id PK
        text nombre
        text rfc
        text direccion
        text email
        text telefono
    }
```

`factura_detalle` guarda una **copia** del nombre y del precio del producto: si después cambias
el producto, las facturas anteriores no se alteran.

---

## 2. Instalación

### 2.1 Requisitos

- **Python 3.10 o superior** — <https://www.python.org/downloads/>
  (en Windows marca la casilla **“Add Python to PATH”** durante la instalación).
- **Git** (opcional, para clonar el repositorio).
- Windows 10/11, macOS 12+ o Linux con entorno gráfico.

Comprueba la versión de Python:

```bash
python --version
```

> En macOS y Linux puede que el comando sea `python3` en lugar de `python`.

### 2.2 Obtener el código

```bash
git clone https://github.com/racxochido12/sistema-de-factura_v2.git
```

```bash
cd sistema-de-factura_v2
```

O descarga el ZIP desde GitHub (**Code → Download ZIP**) y descomprímelo.

**Comprueba que estás en la carpeta correcta** antes de continuar: deben aparecer
`main.py` y `requirements.txt`.

```bash
dir
```

> En macOS / Linux usa `ls`. Si solo ves `facturacion_mejorado_v2.zip`, `LICENSE` y `README.md`,
> descargaste la **versión anterior**: ver [Solución de problemas](#28-solución-de-problemas).

### 2.3 Crear un entorno virtual (recomendado)

Un entorno virtual mantiene las dependencias del proyecto separadas del resto del sistema.

```bash
python -m venv .venv
```

Actívalo:

- **Windows (PowerShell):**

  ```bash
  .venv\Scripts\Activate.ps1
  ```

- **Windows (CMD):**

  ```bash
  .venv\Scripts\activate.bat
  ```

- **macOS / Linux:**

  ```bash
  source .venv/bin/activate
  ```

### 2.4 Instalar dependencias

```bash
pip install -r requirements.txt
```

Para desarrollo (pruebas y empaquetado):

```bash
pip install -r requirements-dev.txt
```

### 2.5 Ejecutar la aplicación

Primera vez, con datos de demostración (2 clientes, 3 productos y datos del emisor):

```bash
python main.py --demo
```

Uso normal:

```bash
python main.py
```

La app crea automáticamente la carpeta `data/` junto al código, con:

| Archivo | Contenido |
|---|---|
| `data/facturacion.db` | Base de datos (respáldala copiando este archivo) |
| `data/logs/facturacion.log` | Registro de eventos y errores |

> Para usar otra carpeta de datos, define la variable de entorno `FACTURACION_DATA`
> (por ejemplo `FACTURACION_DATA=D:\MisFacturas`).

**Migración desde la versión anterior:** si copias el `facturacion.db` de la v1 a
`data/facturacion.db`, la app lo detecta y convierte los importes a centavos automáticamente.

### 2.6 Ejecutar las pruebas

```bash
python -m pytest
```

Resultado esperado: `48 passed`. Las pruebas usan una base de datos en memoria y no tocan tus datos.

### 2.7 Crear un ejecutable (opcional)

```bash
pyinstaller facturacion.spec
```

El resultado queda en `dist/SistemaFacturacion/`. Copia esa carpeta completa a otro equipo
y ejecuta `SistemaFacturacion.exe` (Windows) o `SistemaFacturacion` (Linux/macOS); no necesita
Python instalado. Los datos se guardan en `data/` junto al ejecutable.

> En Windows, para que el ejecutable use el logo como icono, instala también `pillow`
> (`pip install pillow`); PyInstaller convierte el PNG a `.ico` automáticamente.
> Hay que generar el ejecutable en el mismo sistema operativo en el que se usará.

### 2.8 Solución de problemas

| Problema | Solución |
|---|---|
| `Could not open requirements file: ... 'requirements.txt'` | No estás en la carpeta del proyecto (usa `cd` hasta la carpeta que contiene `main.py`) o tienes la versión anterior: ejecuta `git pull origin main` para descargar la versión actual |
| `ModuleNotFoundError: No module named 'PySide6'` | Activa el entorno virtual y repite `pip install -r requirements.txt` |
| `python` no se reconoce (Windows) | Reinstala Python marcando “Add Python to PATH”, o usa `py main.py` |
| Linux: `libEGL.so.1` / `xcb` no encontrado | `sudo apt install libegl1 libxkbcommon-x11-0 libxcb-cursor0` |
| Gmail rechaza el usuario o la contraseña | Usa una **contraseña de aplicación** (ver [3.7](#37-enviar-una-factura-por-correo)) |
| Algo falla sin explicación | Revisa `data/logs/facturacion.log` |

---

## 3. Manual de uso

### 3.1 Menú principal

![Menú principal](docs/capturas/menu_light.png)

| Botón | Acción |
|---|---|
| 👤 **Clientes** | Listado y gestión de clientes |
| 📦 **Productos** | Listado y gestión de productos |
| 📄 **Facturas** | Listado de facturas y todas sus acciones |
| 📝 **Crear factura** | Abre el formulario de nueva factura |
| 🏢 **Datos del emisor** | Datos de tu empresa que aparecen en PDF y XML |
| ❌ **Salir** | Cierra la aplicación y todas sus ventanas |

En todas las ventanas, abajo:

- **↩ Volver al menú** cierra la ventana actual y vuelve a mostrar el menú.
- **Modo oscuro** cambia el tema de **toda** la aplicación. Se recuerda al volver a abrirla.

> Si una ventana ya está abierta, volver a pulsar su botón en el menú la trae al frente
> en lugar de abrir otra.

**Orden recomendado la primera vez:** Datos del emisor → Clientes → Productos → Crear factura.

### 3.2 Datos del emisor

1. En el menú pulsa **🏢 Datos del emisor**.
2. Escribe razón social, RFC, dirección, email y teléfono de tu empresa.
3. Pulsa **Guardar**.

Estos datos aparecen en el bloque **EMISOR** del PDF, del XML y de la vista previa.

### 3.3 Clientes

![Clientes](docs/capturas/clientes_light.png)

- **Buscar:** escribe en el cuadro *Buscar*; filtra al instante por nombre, RFC o email.
- **Agregar:** pulsa **➕ Agregar cliente**, completa el formulario y pulsa **Guardar**.
- **Editar:** pulsa ✏️ en la fila del cliente.
- **Eliminar:** pulsa 🗑️ y confirma. Un cliente **con facturas no se puede eliminar**.

| Campo | Obligatorio | Regla |
|---|---|---|
| Nombre | Sí | — |
| RFC | Sí | 12 caracteres (persona moral) o 13 (persona física), p. ej. `XAXX010101000`. Se guarda en mayúsculas. No puede repetirse |
| Dirección | No | — |
| Email | No | Si se captura, debe ser válido. Se usa para enviar las facturas |

### 3.4 Productos

![Productos](docs/capturas/productos_dark.png)

Funciona igual que Clientes: buscar, ➕ agregar, ✏️ editar y 🗑️ eliminar.

| Campo | Obligatorio | Regla |
|---|---|---|
| Nombre | Sí | — |
| Descripción | No | — |
| Precio | Sí | Mayor a cero, 2 decimales |
| Unidad | No | `pieza`, `kg`, `hora`, `servicio`… |
| Clave SAT | No | Informativa |

- Un producto que ya está **en alguna factura no se puede eliminar**.
- Cambiar el precio o el nombre **no modifica** las facturas ya emitidas.

### 3.5 Crear una factura

![Crear factura](docs/capturas/crear_factura_dark.png)

1. Abre **📝 Crear factura** (desde el menú o desde el listado de facturas).
2. Elige el **Cliente**.
3. En **Producto** elige un producto. También puedes **escribir** parte del nombre y elegirlo
   de la lista de sugerencias.
4. Escribe la **Cantidad**. Admite hasta 3 decimales (p. ej. `2.5` horas o `1.250` kg).
5. Pulsa **➕ Agregar**. Si el producto ya estaba en la factura, se **suman** las cantidades.
6. Repite los pasos 3–5 para cada producto. Con 🗑️ quitas una partida.
7. Ajusta el **IVA (%)** si hace falta (16 % por defecto; 0 % para operaciones exentas).
8. Revisa **Subtotal, IVA y TOTAL**, que se actualizan al instante.
9. Pulsa **💾 Guardar factura**. La app te ofrece generar el PDF en ese momento.

Si das de alta un cliente o producto mientras el formulario está abierto, aparece en las
listas automáticamente.

**Cómo se calculan los importes:**

- Importe de cada partida = precio × cantidad, redondeado a centavos.
- Subtotal = suma de los importes de las partidas.
- IVA = subtotal × tasa ÷ 100, redondeado a centavos (redondeo comercial: 0.005 → 0.01).
- Total = subtotal + IVA.

### 3.6 Listado de facturas

![Facturas](docs/capturas/facturas_light.png)

- **Buscar:** filtra por folio, cliente, fecha, productos, total o estado.
- **Mostrar canceladas:** desmárcala para ocultar las facturas canceladas (aparecen en gris).
- **➕ Crear factura:** abre el formulario de nueva factura.

Acciones de cada fila:

| Botón | Acción |
|---|---|
| 📄 **PDF** | Elige dónde guardar el PDF y lo genera |
| 📊 **XML** | Elige dónde guardar el XML y lo genera |
| 👁️ | Vista previa de la factura (con botón para exportar el PDF) |
| ✏️ | Editar: abre el mismo formulario con los datos cargados; pulsa **💾 Guardar cambios** |
| 📧 | Enviar por correo (ver 3.7) |
| 🚫 | Cancelar la factura (ver 3.8) |

Las facturas canceladas no se pueden editar ni volver a cancelar, pero sí consultar,
exportar y enviar.

### 3.7 Enviar una factura por correo

1. En el listado de facturas pulsa 📧.
2. **Para:** se rellena con el email del cliente; puedes cambiarlo.
3. Revisa **Asunto** y **Mensaje**, y marca si adjuntas **PDF** y/o **XML**.
4. En **Cuenta de envío (SMTP)** captura los datos de **tu** cuenta de correo:

   | Proveedor | Servidor | Puerto | SSL |
   |---|---|---|---|
   | Gmail | `smtp.gmail.com` | 587 | No (STARTTLS) |
   | Outlook / Hotmail | `smtp-mail.outlook.com` | 587 | No (STARTTLS) |
   | Yahoo | `smtp.mail.yahoo.com` | 465 | Sí |

5. Pulsa **📧 Enviar**. El botón muestra *Enviando…* y puedes seguir usando la app.

**Gmail:** no acepta tu contraseña normal. Activa la verificación en dos pasos y crea una
**contraseña de aplicación** en *Cuenta de Google → Seguridad → Contraseñas de aplicaciones*;
usa esos 16 caracteres como contraseña.

La app recuerda servidor, puerto, usuario y SSL; **la contraseña no se guarda** por seguridad.

### 3.8 Cancelar una factura

1. En el listado pulsa 🚫 en la factura.
2. Escribe el **motivo** de la cancelación (obligatorio) y acepta.

La factura **no se borra**: queda marcada como **CANCELADA**, conserva su folio y guarda la
fecha y el motivo. El PDF y el XML de una factura cancelada lo indican claramente.

### 3.9 Respaldo y restauración

- **Respaldo:** cierra la app y copia `data/facturacion.db` a un lugar seguro.
- **Restaurar:** cierra la app y reemplaza `data/facturacion.db` por tu copia.

### 3.10 Preguntas frecuentes

**¿Por qué no puedo eliminar un cliente o producto?**
Porque está en al menos una factura. Así se protege la integridad del historial.

**¿Puedo cambiar el IVA de una factura ya guardada?**
Sí, si está vigente: edítala con ✏️, cambia el IVA y guarda los cambios.

**¿Dónde está mi base de datos?**
En la carpeta `data/` dentro de la carpeta del programa (o en la que indique `FACTURACION_DATA`).

**¿Los documentos tienen validez fiscal?**
No. Es un proyecto de portafolio; para facturar en México se necesita un CFDI 4.0 timbrado por
un PAC autorizado.
