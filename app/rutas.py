from __future__ import annotations

from datetime import date, datetime, timedelta
from urllib.parse import quote

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse, Response

from analisis.tablero import PERIODOS, resumen_periodo
from app.auth import exige_gerente, exige_sesion, flash, usuario_sesion
from app.contexto import pagina
from modelos.comanda import Comanda
from modelos.decision import Decision
from modelos.platillo import CATEGORIAS, Platillo, normalizar_nombre
from persistencia.almacen import Almacen
from persistencia.seguridad import hashear_password, verificar_password
from reportes.pdf import construir_pdf

router = APIRouter()
almacen = Almacen()


def _fecha_ref(texto: str | None) -> date:
    hoy = datetime.now().date()
    if texto:
        try:
            ref = date.fromisoformat(texto[:10])
            return ref if ref <= hoy else hoy
        except ValueError:
            pass
    ahora = datetime.now()
    if ahora.hour < 8:
        return ahora.date() - timedelta(days=1)
    return ahora.date()


def _periodo(texto: str | None) -> str:
    if texto in PERIODOS:
        return texto
    return "dia"


def _resumen(periodo: str, fecha: date):
    return resumen_periodo(almacen.comandas(), almacen.platillos(), periodo, fecha)


@router.get("/")
def inicio(request: Request):
    redir = exige_sesion(request)
    if redir:
        return redir
    user = usuario_sesion(request)
    destino = "/tablero" if user and user["rol"] == "gerente" else "/comanda"
    return RedirectResponse(destino, status_code=303)


@router.get("/tablero")
def tablero(request: Request, periodo: str = "dia", fecha: str | None = None):
    redir = exige_gerente(request)
    if redir:
        return redir
    clave = _periodo(periodo)
    ref = _fecha_ref(fecha)
    data = _resumen(clave, ref)
    return pagina(
        request,
        "tablero.html",
        activo="tablero",
        titulo="Tablero",
        fecha=ref.isoformat(),
        data=data,
    )


@router.get("/comanda")
def comanda(request: Request):
    redir = exige_sesion(request)
    if redir:
        return redir
    user = usuario_sesion(request)
    hoy = date.today().isoformat()
    recientes = [c for c in reversed(almacen.comandas()) if c.fecha == hoy][:12]
    ahora = datetime.now()
    return pagina(
        request,
        "comanda.html",
        activo="comanda",
        titulo="Comanda",
        platillos=almacen.platillos_activos(),
        categorias=CATEGORIAS,
        recientes=recientes,
        hora_actual=ahora.strftime("%H:%M"),
        fecha_actual=hoy,
        mostrar_costo=user["rol"] == "gerente" if user else False,
    )


@router.post("/comanda")
def alta_comanda(
    request: Request,
    platillo_id: int = Form(...),
    cantidad: int = Form(...),
    metodo_pago: str = Form(...),
    hora: str = Form(""),
    fecha: str = Form(""),
):
    redir = exige_sesion(request)
    if redir:
        return redir
    user = usuario_sesion(request)
    platillo = almacen.platillo(platillo_id)
    if platillo is None or not platillo.activo:
        flash(request, "Ese platillo no está a la venta.", "error")
        return RedirectResponse("/comanda", status_code=303)
    if cantidad < 1 or cantidad > 50:
        flash(request, "La cantidad debe ser entre 1 y 50.", "error")
        return RedirectResponse("/comanda", status_code=303)
    metodo = metodo_pago.strip()
    if metodo not in {"Efectivo", "Tarjeta", "Transferencia"}:
        flash(request, "Elige un método de pago.", "error")
        return RedirectResponse("/comanda", status_code=303)
    ahora = datetime.now()
    fecha_uso = fecha.strip() or ahora.date().isoformat()
    try:
        date.fromisoformat(fecha_uso)
    except ValueError:
        fecha_uso = ahora.date().isoformat()
    hora_uso = (hora.strip() or ahora.strftime("%H:%M"))[:5]
    comanda = Comanda(
        id=0,
        fecha=fecha_uso,
        hora=hora_uso,
        platillo_id=platillo.id,
        nombre_platillo=platillo.nombre,
        cantidad=cantidad,
        precio_unitario=platillo.precio_venta,
        costo_unitario=platillo.costo,
        metodo_pago=metodo,
        usuario=user["usuario"] if user else "",
    )
    almacen.agregar_comanda(comanda)
    total = comanda.venta
    from analisis.formato import fmt_mxn

    flash(
        request,
        f"Registrado: {cantidad} × {platillo.nombre} · {fmt_mxn(total)} · {metodo}",
        "ok",
    )
    return RedirectResponse("/comanda", status_code=303)


@router.get("/menu")
def menu(request: Request):
    redir = exige_sesion(request)
    if redir:
        return redir
    user = usuario_sesion(request)
    lista = almacen.platillos()
    if user and user["rol"] == "caja":
        lista = [p for p in lista if p.activo]
    return pagina(
        request,
        "menu.html",
        activo="menu",
        titulo="Menú",
        platillos=lista,
        ver_costos=bool(user and user["rol"] == "gerente"),
    )


@router.get("/reportes")
def reportes(request: Request, periodo: str = "dia", fecha: str | None = None):
    redir = exige_gerente(request)
    if redir:
        return redir
    clave = _periodo(periodo)
    ref = _fecha_ref(fecha)
    data = _resumen(clave, ref)
    return pagina(
        request,
        "reportes.html",
        activo="reportes",
        titulo="Reportes",
        fecha=ref.isoformat(),
        data=data,
    )


@router.get("/reportes/pdf")
def reportes_pdf(request: Request, periodo: str = "dia", fecha: str | None = None, ver: int = 0):
    redir = exige_gerente(request)
    if redir:
        return redir
    clave = _periodo(periodo)
    ref = _fecha_ref(fecha)
    data = _resumen(clave, ref)
    pdf = construir_pdf(data)
    nombre = f"reporte_sabores_{clave}_{data['inicio']}_{data['fin']}.pdf"
    disposicion = "inline" if ver else "attachment"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'{disposicion}; filename="{quote(nombre)}"'},
    )


def _pagina_decisiones(request: Request, alta_id: int | None = None, form_alta: dict | None = None):
    return pagina(
        request,
        "decisiones.html",
        activo="decisiones",
        titulo="Decisiones",
        platillos=almacen.platillos(),
        historial=almacen.decisiones()[:40],
        categorias=CATEGORIAS,
        alta_id=alta_id,
        form_alta=form_alta or {},
    )


def _parse_dinero(texto: str) -> float | None:
    bruto = (texto or "").strip().replace(",", ".").replace("$", "")
    if not bruto:
        return None
    try:
        return round(float(bruto), 2)
    except ValueError:
        return None


@router.get("/decisiones")
def decisiones(request: Request, alta: int | None = None):
    redir = exige_gerente(request)
    if redir:
        return redir
    return _pagina_decisiones(request, alta_id=alta)


@router.post("/decisiones/alta")
def alta_platillo(
    request: Request,
    nombre: str = Form(""),
    categoria: str = Form(""),
    precio_venta: str = Form(""),
    costo: str = Form(""),
):
    redir = exige_gerente(request)
    if redir:
        return redir
    user = usuario_sesion(request)
    nombre_limpio = normalizar_nombre(nombre)
    categoria_limpia = categoria.strip()
    form_alta = {
        "nombre": nombre_limpio,
        "categoria": categoria_limpia,
        "precio_venta": (precio_venta or "").strip(),
        "costo": (costo or "").strip(),
    }
    precio = _parse_dinero(precio_venta)
    costo_val = _parse_dinero(costo)

    if not nombre_limpio:
        flash(request, "Escribe el nombre del platillo.", "error")
        return _pagina_decisiones(request, form_alta=form_alta)
    if len(nombre_limpio) > 80:
        flash(request, "El nombre es demasiado largo.", "error")
        return _pagina_decisiones(request, form_alta=form_alta)
    if categoria_limpia not in CATEGORIAS:
        flash(request, "Elige una categoría de la lista.", "error")
        return _pagina_decisiones(request, form_alta=form_alta)
    if precio is None or costo_val is None:
        flash(request, "Precio y costo deben ser números.", "error")
        return _pagina_decisiones(request, form_alta=form_alta)
    if precio < 0 or costo_val < 0:
        flash(request, "Precio y costo no pueden ser negativos.", "error")
        return _pagina_decisiones(request, form_alta=form_alta)
    if precio > 9999 or costo_val > 9999:
        flash(request, "Precio o costo fuera de rango.", "error")
        return _pagina_decisiones(request, form_alta=form_alta)
    if precio <= costo_val:
        flash(request, "El precio de venta debe ser mayor que el costo. No se guardó.", "error")
        return _pagina_decisiones(request, form_alta=form_alta)
    if almacen.nombre_ocupado(nombre_limpio):
        flash(request, f"Ya existe un platillo llamado {nombre_limpio}.", "error")
        return _pagina_decisiones(request, form_alta=form_alta)

    platillo = almacen.agregar_platillo(
        Platillo(
            id=0,
            nombre=nombre_limpio,
            categoria=categoria_limpia,
            precio_venta=precio,
            costo=costo_val,
            activo=True,
        )
    )
    ahora = datetime.now()
    almacen.agregar_decision(
        Decision(
            id=0,
            fecha=ahora.date().isoformat(),
            hora=ahora.strftime("%H:%M"),
            tipo="alta",
            platillo_id=platillo.id,
            detalle=(
                f"Alta en menú: {platillo.nombre} · {platillo.categoria} · "
                f"${platillo.precio_venta:.2f} / costo ${platillo.costo:.2f}"
            ),
            usuario=user["usuario"] if user else "gerente",
        )
    )
    flash(request, f"{platillo.nombre} quedó en venta. Caja ya lo ve en Comanda.", "ok")
    return RedirectResponse(f"/decisiones?alta={platillo.id}", status_code=303)


@router.post("/decisiones/precio")
def ajustar_precio(
    request: Request,
    platillo_id: int = Form(...),
    precio_venta: float = Form(...),
):
    redir = exige_gerente(request)
    if redir:
        return redir
    user = usuario_sesion(request)
    platillo = almacen.platillo(platillo_id)
    if platillo is None:
        flash(request, "No se encontró el platillo.", "error")
        return RedirectResponse("/decisiones", status_code=303)
    if precio_venta <= 0 or precio_venta > 9999:
        flash(request, "El precio no es válido.", "error")
        return RedirectResponse("/decisiones", status_code=303)
    anterior = platillo.precio_venta
    platillo.precio_venta = round(float(precio_venta), 2)
    almacen.actualizar_platillo(platillo)
    ahora = datetime.now()
    almacen.agregar_decision(
        Decision(
            id=0,
            fecha=ahora.date().isoformat(),
            hora=ahora.strftime("%H:%M"),
            tipo="ajustar_precio",
            platillo_id=platillo.id,
            detalle=f"{platillo.nombre}: ${anterior:.2f} → ${platillo.precio_venta:.2f}",
            usuario=user["usuario"] if user else "gerente",
        )
    )
    flash(request, f"Precio de {platillo.nombre} actualizado. Caja ya lo verá al vender.", "ok")
    return RedirectResponse("/decisiones", status_code=303)


@router.post("/decisiones/retirar")
def retirar_platillo(request: Request, platillo_id: int = Form(...)):
    redir = exige_gerente(request)
    if redir:
        return redir
    user = usuario_sesion(request)
    platillo = almacen.platillo(platillo_id)
    if platillo is None:
        flash(request, "No se encontró el platillo.", "error")
        return RedirectResponse("/decisiones", status_code=303)
    platillo.activo = False
    almacen.actualizar_platillo(platillo)
    ahora = datetime.now()
    almacen.agregar_decision(
        Decision(
            id=0,
            fecha=ahora.date().isoformat(),
            hora=ahora.strftime("%H:%M"),
            tipo="retirar",
            platillo_id=platillo.id,
            detalle=f"Retirado del menú de venta: {platillo.nombre}",
            usuario=user["usuario"] if user else "gerente",
        )
    )
    flash(request, f"{platillo.nombre} ya no aparece en caja. Las ventas pasadas se conservan.", "ok")
    return RedirectResponse("/decisiones", status_code=303)


@router.post("/decisiones/reactivar")
def reactivar_platillo(request: Request, platillo_id: int = Form(...)):
    redir = exige_gerente(request)
    if redir:
        return redir
    user = usuario_sesion(request)
    platillo = almacen.platillo(platillo_id)
    if platillo is None:
        flash(request, "No se encontró el platillo.", "error")
        return RedirectResponse("/decisiones", status_code=303)
    platillo.activo = True
    almacen.actualizar_platillo(platillo)
    ahora = datetime.now()
    almacen.agregar_decision(
        Decision(
            id=0,
            fecha=ahora.date().isoformat(),
            hora=ahora.strftime("%H:%M"),
            tipo="reactivar",
            platillo_id=platillo.id,
            detalle=f"Reactivado en el menú de venta: {platillo.nombre}",
            usuario=user["usuario"] if user else "gerente",
        )
    )
    flash(request, f"{platillo.nombre} volvió al menú de caja.", "ok")
    return RedirectResponse("/decisiones", status_code=303)


@router.get("/contrasena")
def form_contrasena(request: Request):
    redir = exige_sesion(request)
    if redir:
        return redir
    return pagina(request, "contrasena.html", activo="", titulo="Cambiar clave")


@router.post("/contrasena")
def cambiar_contrasena(
    request: Request,
    actual: str = Form(...),
    nueva: str = Form(...),
    confirmar: str = Form(...),
):
    redir = exige_sesion(request)
    if redir:
        return redir
    user = usuario_sesion(request)
    registro = almacen.usuario_por_nombre(user["usuario"]) if user else None
    if registro is None:
        return RedirectResponse("/login", status_code=303)
    if not verificar_password(actual, registro.password_hash):
        flash(request, "La clave actual no coincide.", "error")
        return RedirectResponse("/contrasena", status_code=303)
    if len(nueva) < 8:
        flash(request, "La clave nueva debe tener al menos 8 caracteres.", "error")
        return RedirectResponse("/contrasena", status_code=303)
    if nueva != confirmar:
        flash(request, "La clave nueva y la confirmación no coinciden.", "error")
        return RedirectResponse("/contrasena", status_code=303)
    if nueva == actual:
        flash(request, "Elige una clave distinta a la actual.", "error")
        return RedirectResponse("/contrasena", status_code=303)
    registro.password_hash = hashear_password(nueva)
    almacen.actualizar_usuario(registro)
    flash(request, "Clave actualizada. Úsala en el próximo inicio de sesión.", "ok")
    destino = "/decisiones" if user and user["rol"] == "gerente" else "/comanda"
    return RedirectResponse(destino, status_code=303)
