# Arquitectura — Sabores de Casa

Sistema **web local**: el navegador habla con FastAPI en `127.0.0.1:8000`, FastAPI lee y escribe SQLite, y el PDF se arma en la misma PC.

## Flujo

```text
  Navegador (HTML/CSS/Chart.js)
            │  HTTP en 127.0.0.1:8000
            ▼
     FastAPI + Jinja2
       │         │
       │         ├── análisis/   KPIs (venta, inversión, ganancia, piezas, margen), ranking, hora pico, insights
       │         └── reportes/   PDF (reportlab + matplotlib)
       ▼
     persistencia/
       SQLite  datos/sabores_casa.db
       tablas: usuarios, platillos, comandas, decisiones
```

## De la pantalla a la base

| Pantalla | Rol | Ruta FastAPI | Qué toca |
|----------|-----|--------------|----------|
| Entrar | cualquiera | `GET/POST /login` | Cookie de sesión; verifica hash en `usuarios` |
| Tablero | gerente | `GET /tablero` | Lee `comandas` + `platillos`; calcula KPIs (incluida inversión) y gráfica |
| Comanda | gerente y caja | `GET/POST /comanda` | Inserta en `comandas` (precio y costo congelados) |
| Menú | gerente (costos) / caja (precio) | `GET /menu` | Lee `platillos` |
| Reportes | gerente | `GET /reportes` y `/reportes/pdf` | Mismos números del tablero (incluida inversión) → PDF |
| Decisiones | gerente | `/decisiones/*` | Alta, retiro o precio; escribe `platillos` y `decisiones` |

Cada ruta de negocio pide sesión. Las de gerencia (`/tablero`, `/reportes`, `/decisiones`) rechazan a caja y lo mandan a Comanda.

## Capas

1. **Plantillas** (`templates/`) — pantallas. No calculan ventas; reciben datos ya armados.
2. **Rutas** (`app/`) — login, control de rol, formularios, respuesta HTML o PDF.
3. **Análisis** (`analisis/`) — totales, inversión, margen, ranking, hora pico, notas del periodo. Lee listas de la base.
4. **Persistencia** (`persistencia/`) — SQLite con consultas parametrizadas. CSV solo como importación inicial si la tabla está vacía.
5. **Reportes** (`reportes/`) — PDF con los mismos KPIs (incluida inversión); las gráficas se dibujan en disco (matplotlib), no en internet.

## KPI de inversión

Flujo: **comandas (costo congelado al registrar)** → `analisis/tablero.py` (`resumen_periodo`) → KPI **inversión** en Tablero, Reportes y PDF.

Inversión = Σ (cantidad × `costo_unitario` de cada comanda del periodo). No se recaptura a mano ni se recalcula con el costo actual del menú. Venta − inversión ≈ ganancia. Caja no ve este KPI.

## Por qué SQLite y no un servidor

Un archivo `.db` en la carpeta del proyecto. Sin MySQL, sin PostgreSQL, sin nube. Si no hay internet, el restaurante sigue vendiendo. El esquema está en `persistencia/bd.py` (`inicializar_bd()`).

## Sesión

Cookie `sabores_sesion`, HttpOnly, SameSite=Lax, 12 horas. La clave se guarda en `datos/secreto_sesion.txt` (generada en local, **no** va a Git). Contraseñas solo como hash bcrypt.

## PDF

`reportes/pdf.py` arma un documento letter con KPIs (venta, inversión, ganancia, piezas y margen), hasta tres gráficas, ranking, conocimiento del periodo y una acción. Sale por `/reportes/pdf` (ver en pestaña o descargar). No se guarda un PDF permanente en el repo.

## Qué queda fuera

No hay API pública, Docker, OAuth ni pagos en línea. Chart.js va en `static/js/` para trabajar sin CDN.
