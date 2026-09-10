from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from fastapi import FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.auth import cerrar_sesion, destino_inicio, flash, iniciar_sesion, usuario_sesion
from app.contexto import pagina
from app.rutas import router
from persistencia.almacen import Almacen
from persistencia.bd import inicializar_bd
from persistencia.rutas import STATIC
from persistencia.seed import asegurar_secreto

inicializar_bd()
SECRETO = asegurar_secreto()

app = FastAPI(title="Sabores de Casa", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    SessionMiddleware,
    secret_key=SECRETO,
    session_cookie="sabores_sesion",
    same_site="lax",
    https_only=False,
    max_age=60 * 60 * 12,
    path="/",
)
app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")
app.include_router(router)
almacen_auth = Almacen()


@app.middleware("http")
async def sin_cache_de_negocio(request: Request, call_next):
    respuesta = await call_next(request)
    ruta = request.url.path
    if not ruta.startswith("/static"):
        respuesta.headers["Cache-Control"] = "no-store"
        respuesta.headers["Pragma"] = "no-cache"
    return respuesta


@app.get("/login")
def login_form(request: Request):
    if usuario_sesion(request):
        user = usuario_sesion(request)
        return RedirectResponse(destino_inicio(user["rol"]), status_code=303)
    return pagina(request, "login.html", titulo="Entrar", error=None)


@app.post("/login")
def login(request: Request, usuario: str = Form(...), password: str = Form(...)):
    ok = iniciar_sesion(request, almacen_auth, usuario.strip(), password)
    if not ok:
        return pagina(
            request,
            "login.html",
            titulo="Entrar",
            error="Usuario o contraseña incorrectos.",
            usuario_intento=usuario.strip(),
        )
    user = usuario_sesion(request)
    return RedirectResponse(destino_inicio(user["rol"]), status_code=303)


@app.get("/logout")
def logout(request: Request):
    cerrar_sesion(request)
    flash(request, "Sesión cerrada.", "ok")
    return RedirectResponse("/login", status_code=303)


@app.get("/health")
def health():
    return {"ok": True, "app": "sabores_casa_web"}
