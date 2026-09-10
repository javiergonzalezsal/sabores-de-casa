from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import Request
from fastapi.templating import Jinja2Templates

from analisis.formato import fmt_delta_pct, fmt_entero, fmt_mxn, fmt_pct
from app.auth import tomar_flash, usuario_sesion
from persistencia.rutas import TEMPLATES

templates = Jinja2Templates(directory=str(TEMPLATES))
templates.env.filters["mxn"] = fmt_mxn
templates.env.filters["entero"] = fmt_entero
templates.env.filters["pct"] = fmt_pct
templates.env.filters["delta"] = fmt_delta_pct
templates.env.autoescape = True

NAV_GERENTE = [
    ("/tablero", "Tablero", "tablero"),
    ("/comanda", "Comanda", "comanda"),
    ("/menu", "Menú", "menu"),
    ("/reportes", "Reportes", "reportes"),
    ("/decisiones", "Decisiones", "decisiones"),
]
NAV_CAJA = [
    ("/comanda", "Comanda", "comanda"),
    ("/menu", "Menú", "menu"),
]


def pagina(request: Request, nombre: str, **kwargs: Any):
    user = usuario_sesion(request)
    rol = user["rol"] if user else None
    ctx = {
        "request": request,
        "usuario": user,
        "rol": rol,
        "nav": NAV_GERENTE if rol == "gerente" else NAV_CAJA if rol == "caja" else [],
        "flash": tomar_flash(request),
        "ahora": datetime.now(),
        "es_gerente": rol == "gerente",
        "es_caja": rol == "caja",
    }
    ctx.update(kwargs)
    return templates.TemplateResponse(nombre, ctx)
