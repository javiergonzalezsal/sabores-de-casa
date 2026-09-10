from __future__ import annotations

from typing import Any

from fastapi import Request
from fastapi.responses import RedirectResponse

from persistencia.almacen import Almacen
from persistencia.seguridad import verificar_password


def usuario_sesion(request: Request) -> dict[str, Any] | None:
    usuario = request.session.get("usuario")
    rol = request.session.get("rol")
    if not usuario or rol not in {"gerente", "caja"}:
        return None
    return {
        "usuario": usuario,
        "rol": rol,
        "nombre": request.session.get("nombre") or usuario,
    }


def iniciar_sesion(request: Request, almacen: Almacen, usuario: str, password: str) -> bool:
    registro = almacen.usuario_por_nombre(usuario)
    if registro is None:
        return False
    if not verificar_password(password, registro.password_hash):
        return False
    request.session.clear()
    request.session["usuario"] = registro.usuario
    request.session["rol"] = registro.rol
    request.session["nombre"] = registro.nombre
    return True


def cerrar_sesion(request: Request) -> None:
    request.session.clear()


def destino_inicio(rol: str) -> str:
    return "/tablero" if rol == "gerente" else "/comanda"


def exige_sesion(request: Request) -> RedirectResponse | None:
    if usuario_sesion(request) is None:
        return RedirectResponse("/login", status_code=303)
    return None


def exige_gerente(request: Request) -> RedirectResponse | None:
    redir = exige_sesion(request)
    if redir:
        return redir
    if request.session.get("rol") != "gerente":
        return RedirectResponse("/comanda", status_code=303)
    return None


def flash(request: Request, texto: str, tipo: str = "ok") -> None:
    request.session["flash"] = {"texto": texto, "tipo": tipo}


def tomar_flash(request: Request) -> dict | None:
    return request.session.pop("flash", None)
