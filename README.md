# Sabores de Casa

Sistema gerencial de ventas para un restaurante: corre en la PC del negocio, se abre en el navegador y no depende de la nube.

Dirección local: [http://127.0.0.1:8000](http://127.0.0.1:8000)

> Proyecto personal de portafolio. No está publicado en internet. Sirve para mostrar, en una entrevista, un sistema completo con roles, persistencia, análisis y PDF.

---

## En dos minutos

Un gerente necesita ver **qué se vendió, cuánto se ganó y qué conviene hacer**. La caja necesita **capturar comandas rápido**, sin ver costos. En muchos restaurantes pequeños eso vive en cuadernos, Excel o una app de escritorio incómoda.

Sabores de Casa resuelve las dos puntas en una sola aplicación web local:

- Caja registra platillo, cantidad, hora y método de pago.
- Gerente ve tablero (Día / Semana / Mes), ranking, hora pico, reportes PDF y puede retirar platillos o cambiar precios.

El costo del platillo sale del menú; caja no lo escribe. El cambio de precio o el retiro se refleja en las ventas **siguientes**, no reescribe el historial.

**Inversión** = suma del costo de lo vendido en el periodo (cantidad × costo congelado en cada comanda). No se captura a mano. Sale en Tablero, Reportes y PDF, con el mismo número. Relación: venta − inversión ≈ ganancia. **Caja no ve inversión ni costos.**

---

## Pantallas

| Pantalla | Quién la usa | Qué se ve |
|----------|--------------|-----------|
| **Entrar** | Gerente y caja | Usuario y contraseña. Sin sesión no hay pantallas de negocio. |
| **Tablero** | Solo gerente | KPIs de venta, **inversión**, ganancia, piezas y margen; comparación vs el periodo anterior; más/menos vendidos y más utilidad; gráfica por hora o por día; notas del periodo y una acción concreta. Filtro Día / Semana / Mes. |
| **Comanda** | Gerente y caja | Alta rápida: elige platillo, cantidad y pago (efectivo, tarjeta, transferencia). El costo se toma del menú. |
| **Menú** | Ambos (con distinto detalle) | Caja ve nombre y precio. Gerente ve además costo, ganancia, margen y si está retirado. |
| **Reportes** | Solo gerente | Los mismos números del tablero (incluida la inversión), listos para **ver PDF** o **descargar PDF**. |
| **Decisiones** | Solo gerente | Alta de platillo, retiro/reactivación y ajuste de precio. Queda historial en la base. |
| **Cambiar clave** | Cada quien la suya | Mínimo 8 caracteres. El gerente no administra la clave de caja. |

Si caja pide una URL de gerencia (`/tablero`, `/reportes`, `/decisiones`), el sistema lo manda a Comanda. **Cerrar sesión** está siempre visible.

---

## El problema que resuelve

| Rol | Necesidad | Qué hace el sistema |
|-----|-----------|---------------------|
| **Gerente** | Ver el pulso del día/semana/mes y decidir (precio, retiro, qué empujar) | Tablero, PDF, menú con costos, decisiones |
| **Caja** | Cobrar sin fricción y sin ver márgenes | Solo comanda y menú de trabajo (precio de venta) |

Restricción de negocio: **sin nube**. El restaurante debe poder operar si se cae internet. Por eso es una web local con SQLite, no un SaaS.

---

## Stack

| Capa | Tecnología |
|------|------------|
| Lenguaje | Python 3.12 |
| API / servidor | FastAPI + Uvicorn |
| Pantallas | Jinja2, HTML, CSS propio |
| Gráficas en pantalla | Chart.js (archivo local, sin CDN) |
| Base de datos | SQLite (`datos/sabores_casa.db`) |
| PDF | reportlab |
| Gráficas del PDF | matplotlib |
| Contraseñas | bcrypt (solo hash en la base) |
| Sesión | cookie firmada (`itsdangerous` / Starlette) |

Dependencias pinneadas en `requirements.txt`.

No usa Tkinter, Django, MySQL/PostgreSQL de servidor, Docker, OAuth ni pasarela de pagos.

---

## Roles

Hay **dos usuarios fijos** de demostración. No hay panel para crear más cuentas: con gerente y caja alcanza para el restaurante.

| Usuario | Contraseña de ejemplo | Rol | Al entrar va a |
|---------|------------------------|-----|----------------|
| `gerente` | `CasaGerente26` | Gerente | Tablero |
| `caja` | `CasaCaja26` | Caja | Comanda |

Son cuentas de ejemplo para clonar y probar. Cámbialas en **Cambiar clave** si vas a usar el sistema de verdad. Las contraseñas **no** se guardan en texto plano.

---

## Cómo instalar y correr en local

Hace falta **Python 3.12** (en Windows, marca *Add python.exe to PATH*). Internet solo la primera vez, para bajar librerías. Chart.js ya viene en `static/js/`.

### 1. Clonar

```text
git clone https://github.com/javiergonzalezsal/sabores-de-casa.git
cd sabores-de-casa
```

### 2. Entorno e instalación

Windows:

```text
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Linux o macOS:

```text
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

### 3. Arrancar

- Windows: doble clic en `iniciar.bat` (crea el entorno si falta, levanta Uvicorn y abre el navegador).
- Linux/macOS: `chmod +x iniciar.sh` y `./iniciar.sh`.

A mano:

```text
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Abre [http://127.0.0.1:8000](http://127.0.0.1:8000). Cierra la consola para detener el servidor.

La primera vez se crean las tablas SQLite, un secreto de sesión local y datos de demostración (19 platillos y comandas de muestra, incluido septiembre 2026 completo) para que el tablero no salga vacío.

---

## Cómo se crea y se ve la base

Todo cabe en un archivo:

```text
datos/sabores_casa.db
```

No hay que instalar MySQL ni PostgreSQL. SQLite viaja con Python.

| Tabla | Contenido |
|-------|-----------|
| `usuarios` | Gerente y caja. Contraseña solo en hash |
| `platillos` | Menú: nombre, categoría, precio, costo, activo/retirado |
| `comandas` | Ventas. Precio y costo se congelan al registrar |
| `decisiones` | Alta, retiro o cambio de precio, con fecha y usuario |

**Crear o regenerar** (borra el negocio de demostración y lo vuelve a sembrar):

```text
.venv\Scripts\python.exe -m persistencia.seed
```

También puedes borrar `datos/sabores_casa.db` y arrancar de nuevo: se recrea solo.

**Ver las tablas** (Windows):

1. Instala [DB Browser for SQLite](https://sqlitebrowser.org/) (gratis), por ejemplo:
   `winget install -e --id DBBrowserForSQLite.DBBrowserForSQLite`
2. Doble clic en `ver_base.bat`.
3. Pestaña **Examinar datos** → `usuarios`, `platillos`, `comandas` o `decisiones`.

Si vas a editar filas a mano, cierra antes `iniciar.bat` para no pisar datos. En `usuarios` verás un hash, no la clave.

El `.db` local, el secreto de sesión y los CSV de respaldo **no van a Git**. El script `persistencia/seed.py` es la fuente de la demostración.

---

## Estructura del proyecto

```text
app/              Rutas, login, control de rol, arranque FastAPI
modelos/          Platillo, comanda, usuario, decisión
persistencia/     SQLite, consultas, semilla de demostración
analisis/         KPIs (venta, inversión, ganancia, piezas, margen), ranking, hora pico, insights (el HTML no calcula ventas)
reportes/         PDF (reportlab) y gráficas (matplotlib)
templates/        Pantallas Jinja2 (login, tablero, comanda, menú, reportes, decisiones)
static/           CSS y Chart.js local
datos/            Base y secreto de sesión (locales; ver datos/README.md)
docs/             Arquitectura, manual de uso y documento de herramientas
iniciar.bat       Arranque en Windows
iniciar.sh        Arranque en Linux/macOS
ver_base.bat      Abre el .db con DB Browser
requirements.txt  Dependencias pinneadas
```

Detalle del flujo: [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md).

---

## Decisiones de diseño

**Web local, no app de escritorio.** Una versión anterior existió en Tkinter. El navegador es más cómodo para caja (una PC, un atajo) y para mostrar el tablero. FastAPI + Jinja2 alcanza: no hace falta React ni un build de frontend.

**SQLite, no servidor de base de datos.** Un restaurante chico no va a administrar PostgreSQL. Un archivo en disco sobrevive sin internet y se puede copiar de respaldo. Las consultas van parametrizadas; no hay SQL armado con texto del usuario.

**Gráficas Día / Semana / Mes.** El gerente no piensa en “datetime range”: piensa en el turno de hoy, la semana y el mes. El tablero y el PDF usan el mismo filtro y los mismos números, para que lo que se ve en pantalla sea lo que se imprime.

**Costo fuera de caja.** El margen es decisión de gerencia. Caja solo cobra. Precio y costo se congelan en la comanda: un ajuste posterior no reescribe el pasado. La **inversión** del periodo es la suma de esos costos; caja no la ve.

**PDF en la PC.** reportlab + matplotlib, sin servicios externos. Chart.js también va embebido, así el sistema queda usable al 100 % offline después de instalar.

**Dos roles fijos.** Menos superficie de error que un ABM de usuarios. Cada persona cambia su clave.

---

## Qué no es

- No es un sitio público ni un producto en la nube.
- No procesa pagos ni se conecta a una terminal bancaria.
- No reemplaza un POS comercial (inventario, mesas, facturación fiscal).
- No incluye la app Tkinter anterior: este repositorio es solo la versión web.

Si alguien lo expone a internet, deja de ser el diseño previsto (sesión sin HTTPS forzado, sin rate limit de login, usuarios de demo).

---

## Documentación extra

- [docs/ARQUITECTURA.md](docs/ARQUITECTURA.md) — pantallas → FastAPI → SQLite → PDF
- [docs/Manual_Sabores_de_Casa.docx](docs/Manual_Sabores_de_Casa.docx) — manual de uso
- [docs/Herramientas_Sabores_de_Casa.docx](docs/Herramientas_Sabores_de_Casa.docx) — herramientas y cómo se armó

---

## Cómo exportar un PDF

1. Entra como **gerente**.
2. **Reportes** → Día / Semana / Mes y una fecha.
3. **Ver PDF** o **Descargar PDF**.

Incluye KPIs (venta, inversión, ganancia, piezas y margen), gráficas, ranking, conocimiento del periodo y una acción. La inversión del PDF es la misma que en pantalla. Las gráficas se dibujan en la computadora.

---

## Licencia

[MIT](LICENSE). Proyecto personal de portafolio.

---

## Estado

Proyecto personal **terminado a nivel de demostración**: se clona, se instala y se recorre gerente/caja en local. No hay roadmap de producto ni despliegue en servidor.
