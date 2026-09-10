from __future__ import annotations

from collections import defaultdict
from calendar import monthrange
from datetime import date, datetime, time, timedelta
from typing import Any

from modelos.comanda import Comanda
from modelos.platillo import Platillo

HORAS_SERVICIO = list(range(8, 23))
DIAS_ES = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
DIAS_CORTOS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
MESES_LARGOS = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]
PERIODOS = ("dia", "semana", "mes")
PISO_MES = date(2020, 1, 1)


def nombre_mes(ref: date, capital: bool = False) -> str:
    nombre = MESES_LARGOS[ref.month - 1]
    if capital:
        nombre = nombre.capitalize()
    return f"{nombre} {ref.year}"


def fecha_mes_desplazado(ref: date, delta: int, tope: date) -> date:
    """Mueve la fecha de referencia un mes. Meses cerrados usan el último día."""
    y = ref.year
    m = ref.month + int(delta)
    while m < 1:
        m += 12
        y -= 1
    while m > 12:
        m -= 12
        y += 1
    if (y, m) > (tope.year, tope.month):
        return tope
    ultimo = monthrange(y, m)[1]
    if (y, m) < (tope.year, tope.month):
        return date(y, m, ultimo)
    return date(y, m, min(tope.day, ultimo))


def etiqueta_nav(clave: str, ref: date) -> str:
    if clave == "dia":
        return f"{DIAS_ES[ref.weekday()].capitalize()} {ref.day} {MESES_CORTOS[ref.month - 1]} {ref.year}"
    if clave == "semana":
        inicio, fin = rango_periodo("semana", ref)
        if inicio.month == fin.month and inicio.year == fin.year:
            return f"{inicio.day} – {fin.day} {MESES_CORTOS[fin.month - 1]} {fin.year}"
        if inicio.year == fin.year:
            return (
                f"{inicio.day} {MESES_CORTOS[inicio.month - 1]} – "
                f"{fin.day} {MESES_CORTOS[fin.month - 1]} {fin.year}"
            )
        return (
            f"{inicio.day} {MESES_CORTOS[inicio.month - 1]} {inicio.year} – "
            f"{fin.day} {MESES_CORTOS[fin.month - 1]} {fin.year}"
        )
    return nombre_mes(ref, capital=True)


def fecha_periodo_desplazado(clave: str, ref: date, delta: int, tope: date) -> date:
    """Un paso del filtro activo: 1 día, 7 días o 1 mes. Nunca pasa de hoy."""
    if clave == "mes":
        return fecha_mes_desplazado(ref, delta, tope)
    salto = 7 if clave == "semana" else 1
    candidato = ref + timedelta(days=salto * int(delta))
    if candidato > tope:
        return tope
    if candidato < PISO_MES:
        return PISO_MES
    return candidato


def armar_nav_periodo(clave: str, ref: date, tope: date) -> dict[str, Any]:
    prev = fecha_periodo_desplazado(clave, ref, -1, tope)
    nxt = fecha_periodo_desplazado(clave, ref, 1, tope)
    if clave == "mes":
        puede_prev = (prev.year, prev.month) < (ref.year, ref.month)
        puede_siguiente = (ref.year, ref.month) < (tope.year, tope.month)
    elif clave == "semana":
        puede_prev = prev < ref
        puede_siguiente = nxt > ref and (nxt - timedelta(days=6)) <= tope
    else:
        puede_prev = prev < ref
        puede_siguiente = nxt > ref
    return {
        "titulo": etiqueta_nav(clave, ref),
        "prev_fecha": prev.isoformat(),
        "next_fecha": nxt.isoformat(),
        "puede_prev": puede_prev and prev >= PISO_MES,
        "puede_siguiente": puede_siguiente,
    }


def armar_nav_mes(ref: date, tope: date) -> dict[str, Any]:
    return armar_nav_periodo("mes", ref, tope)


def parse_fecha(texto: str) -> date:
    return date.fromisoformat(texto[:10])


def parse_hora(texto: str) -> time:
    partes = texto.strip().split(":")
    return time(int(partes[0]), int(partes[1]) if len(partes) > 1 else 0)


def etiquetar_periodo(clave: str) -> str:
    return {"dia": "Día", "semana": "Semana", "mes": "Mes"}[clave]


def rango_periodo(clave: str, ref: date) -> tuple[date, date]:
    if clave == "dia":
        return ref, ref
    if clave == "semana":
        return ref - timedelta(days=6), ref
    inicio = date(ref.year, ref.month, 1)
    return inicio, ref


def rango_mes_completo(ref: date) -> tuple[date, date]:
    ultimo = monthrange(ref.year, ref.month)[1]
    return date(ref.year, ref.month, 1), date(ref.year, ref.month, ultimo)


def rango_anterior(clave: str, inicio: date, fin: date) -> tuple[date, date]:
    if clave == "dia":
        previo = inicio - timedelta(days=1)
        return previo, previo
    if clave == "semana":
        return inicio - timedelta(days=7), inicio - timedelta(days=1)
    # mismo número de días del mes anterior
    dias = (fin - inicio).days + 1
    if inicio.month == 1:
        prev_inicio = date(inicio.year - 1, 12, 1)
    else:
        prev_inicio = date(inicio.year, inicio.month - 1, 1)
    ultimo = monthrange(prev_inicio.year, prev_inicio.month)[1]
    prev_fin = prev_inicio + timedelta(days=dias - 1)
    if prev_fin.day > ultimo or prev_fin.month != prev_inicio.month:
        prev_fin = date(prev_inicio.year, prev_inicio.month, ultimo)
    return prev_inicio, prev_fin


def filtrar(
    comandas: list[Comanda],
    inicio: date,
    fin: date,
    hasta_hora: time | None = None,
) -> list[Comanda]:
    out: list[Comanda] = []
    for c in comandas:
        f = parse_fecha(c.fecha)
        if f < inicio or f > fin:
            continue
        if hasta_hora is not None and f == fin and parse_hora(c.hora) > hasta_hora:
            continue
        out.append(c)
    return out


def _totales(comandas: list[Comanda]) -> dict[str, float]:
    venta = sum(c.venta for c in comandas)
    inversion = sum(c.costo_total for c in comandas)
    ganancia = sum(c.ganancia for c in comandas)
    piezas = sum(c.cantidad for c in comandas)
    margen = (ganancia / venta * 100.0) if venta else 0.0
    return {
        "venta": venta,
        "inversion": inversion,
        "ganancia": ganancia,
        "piezas": float(piezas),
        "margen": margen,
    }


def _delta(actual: float, anterior: float) -> dict[str, Any]:
    if anterior == 0 and actual == 0:
        pct = 0.0
    elif anterior == 0:
        pct = 100.0
    else:
        pct = (actual - anterior) / anterior * 100.0
    return {
        "valor": actual,
        "anterior": anterior,
        "delta": actual - anterior,
        "delta_pct": pct,
        "caida": pct < -0.05,
        "sube": pct > 0.05,
    }


CATEGORIAS_COMIDA = {"Desayuno", "Guisado", "Caldo", "Antojito"}


def _ranking(comandas: list[Comanda], platillos: list[Platillo], tope: int = 5) -> dict[str, list[dict]]:
    agg: dict[int, dict[str, Any]] = {}
    nombres = {p.id: p.nombre for p in platillos}
    categorias = {p.id: p.categoria for p in platillos}
    for c in comandas:
        item = agg.setdefault(
            c.platillo_id,
            {
                "platillo_id": c.platillo_id,
                "nombre": c.nombre_platillo or nombres.get(c.platillo_id, f"#{c.platillo_id}"),
                "categoria": categorias.get(c.platillo_id, ""),
                "piezas": 0,
                "venta": 0.0,
                "ganancia": 0.0,
            },
        )
        item["piezas"] += c.cantidad
        item["venta"] += c.venta
        item["ganancia"] += c.ganancia

    vendidos = list(agg.values())
    por_piezas = sorted(vendidos, key=lambda x: (x["piezas"], x["venta"]), reverse=True)
    por_utilidad = sorted(vendidos, key=lambda x: (x["ganancia"], x["venta"]), reverse=True)
    por_pesos = sorted(vendidos, key=lambda x: (x["venta"], x["piezas"]), reverse=True)

    comida = [x for x in vendidos if x.get("categoria") in CATEGORIAS_COMIDA]
    ceros = []
    for p in platillos:
        if p.activo and p.id not in agg and p.categoria in CATEGORIAS_COMIDA:
            ceros.append(
                {
                    "platillo_id": p.id,
                    "nombre": p.nombre,
                    "categoria": p.categoria,
                    "piezas": 0,
                    "venta": 0.0,
                    "ganancia": 0.0,
                }
            )
    base_menos = comida if comida else vendidos
    menos = sorted(base_menos, key=lambda x: (x["piezas"], x["venta"])) + ceros
    return {
        "mas_vendidos": por_piezas[:tope],
        "menos_vendidos": menos[:tope],
        "mas_utilidad": por_utilidad[:tope],
        "mas_pesos": por_pesos[:tope],
    }


def _ventas_hora(comandas: list[Comanda]) -> list[dict[str, Any]]:
    por_hora = defaultdict(float)
    for c in comandas:
        por_hora[parse_hora(c.hora).hour] += c.venta
    pico_hora = None
    pico_monto = -1.0
    for h in HORAS_SERVICIO:
        if por_hora[h] > pico_monto:
            pico_monto = por_hora[h]
            pico_hora = h
    filas = []
    for h in HORAS_SERVICIO:
        filas.append(
            {
                "hora": f"{h:02d}:00",
                "hora_num": h,
                "venta": round(por_hora[h], 2),
                "pico": h == pico_hora and pico_monto > 0,
            }
        )
    return filas


def _marcar_pico(filas: list[dict[str, Any]]) -> None:
    if not filas:
        return
    tope = max(f["venta"] for f in filas)
    if tope <= 0:
        for f in filas:
            f["pico"] = False
        return
    ya = False
    for f in filas:
        if not ya and f["venta"] == tope:
            f["pico"] = True
            ya = True
        else:
            f["pico"] = False


def _etiquetas_visibles(filas: list[dict[str, Any]]) -> None:
    n = len(filas)
    if n <= 14:
        paso = 1
    elif n <= 21:
        paso = 2
    else:
        paso = 3
    pico_i = next((i for i, f in enumerate(filas) if f.get("pico")), None)
    for i, f in enumerate(filas):
        mostrar = i == 0 or i == n - 1 or i % paso == 0 or f.get("pico", False)
        if pico_i is not None and abs(i - pico_i) == 1 and not f.get("pico") and i not in (0, n - 1):
            mostrar = False
        f["mostrar_etiqueta"] = mostrar


def _serie_grafica(
    comandas: list[Comanda],
    clave: str,
    inicio: date,
    fin: date,
) -> dict[str, Any]:
    if clave == "dia":
        filas = []
        for h in _ventas_hora(comandas):
            filas.append(
                {
                    "etiqueta": h["hora"],
                    "etiqueta_hover": h["hora"],
                    "venta": h["venta"],
                    "pico": h["pico"],
                    "mostrar_etiqueta": True,
                }
            )
        return {
            "titulo": "Venta por hora",
            "leyenda_pico": "Hora pico",
            "leyenda_resto": "Resto del servicio",
            "filas": filas,
        }

    por_dia: dict[date, float] = defaultdict(float)
    for c in comandas:
        por_dia[parse_fecha(c.fecha)] += c.venta

    filas = []
    dia = inicio
    while dia <= fin:
        venta = round(por_dia.get(dia, 0.0), 2)
        if clave == "semana":
            etiqueta = f"{DIAS_CORTOS[dia.weekday()]} {dia.day:02d}"
        else:
            etiqueta = f"{dia.day} {MESES_CORTOS[dia.month - 1]}"
        hover = f"{DIAS_ES[dia.weekday()].capitalize()} {dia.day} {MESES_CORTOS[dia.month - 1]}"
        if clave == "mes":
            hover = (
                f"{DIAS_ES[dia.weekday()].capitalize()} {dia.day} "
                f"de {MESES_LARGOS[dia.month - 1]} {dia.year}"
            )
        filas.append(
            {
                "etiqueta": etiqueta,
                "etiqueta_hover": hover,
                "venta": venta,
                "pico": False,
                "mostrar_etiqueta": True,
            }
        )
        dia += timedelta(days=1)
    _marcar_pico(filas)
    if clave == "mes":
        _etiquetas_visibles(filas)
    resto = "Resto de la semana" if clave == "semana" else "Resto del mes"
    titulo = "Venta por día"
    if clave == "mes":
        titulo = f"Venta por día — {nombre_mes(inicio, capital=False)}"
    return {
        "titulo": titulo,
        "leyenda_pico": "Día pico",
        "leyenda_resto": resto,
        "filas": filas,
    }


def _conocimiento(
    comandas: list[Comanda],
    platillos: list[Platillo],
    clave: str,
    ranking: dict[str, list[dict]],
    grafica: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if not comandas:
        return {
            "hora_pico": "—",
            "hora_floja": "—",
            "dia_pico": "—",
            "platillo_ancla": "—",
            "accion": "Aún no hay ventas en este periodo. Captura comandas en caja para ver el pulso del negocio.",
            "notas": [],
        }

    por_hora = defaultdict(float)
    por_dia = defaultdict(float)
    for c in comandas:
        por_hora[parse_hora(c.hora).hour] += c.venta
        por_dia[parse_fecha(c.fecha).weekday()] += c.venta

    horas_con_venta = [h for h in HORAS_SERVICIO if por_hora[h] > 0]
    hora_pico = max(HORAS_SERVICIO, key=lambda h: por_hora[h])
    if horas_con_venta:
        hora_floja = min(horas_con_venta, key=lambda h: por_hora[h])
    else:
        hora_floja = min(HORAS_SERVICIO, key=lambda h: por_hora[h])
    dia_pico = max(range(7), key=lambda d: por_dia[d])
    dia_flojo = min(range(7), key=lambda d: por_dia[d] if d in por_dia else 10**12)

    venta_total = sum(por_hora.values()) or 1.0
    pct_pico = por_hora[hora_pico] / venta_total * 100.0
    ancla = "—"
    for item in ranking["mas_vendidos"]:
        if item.get("categoria") in CATEGORIAS_COMIDA:
            ancla = item["nombre"]
            break
    if ancla == "—" and ranking["mas_vendidos"]:
        ancla = ranking["mas_vendidos"][0]["nombre"]

    notas = [
        {
            "titulo": "Hora pico",
            "dato": f"{hora_pico:02d}:00",
            "texto": f"Ahí se concentra el {pct_pico:.0f}% de la venta del periodo.",
        },
        {
            "titulo": "Hora floja",
            "dato": f"{hora_floja:02d}:00",
            "texto": f"Venta de {_fmt_corta(por_hora[hora_floja])} en esa hora.",
        },
        {
            "titulo": "Día pico",
            "dato": DIAS_ES[dia_pico].capitalize(),
            "texto": f"El {DIAS_ES[dia_pico]} lidera con {_fmt_corta(por_dia[dia_pico])}.",
        },
    ]
    dia_pico_txt = DIAS_ES[dia_pico].capitalize()
    if clave == "mes" and grafica:
        pico_fila = next((f for f in grafica.get("filas", []) if f.get("pico")), None)
        if pico_fila:
            dia_pico_txt = pico_fila.get("etiqueta_hover") or pico_fila.get("etiqueta") or dia_pico_txt
            notas[2] = {
                "titulo": "Día pico",
                "dato": dia_pico_txt,
                "texto": f"Lidera con {_fmt_corta(pico_fila.get('venta') or 0)}.",
            }

    accion = (
        f"Ten cubierto cocina y caja entre {hora_pico:02d}:00 y {hora_pico + 1:02d}:00: "
        f"es la hora más fuerte y mueve {pct_pico:.0f}% de la venta."
    )
    if ranking["menos_vendidos"]:
        flojo = ranking["menos_vendidos"][0]
        if flojo["piezas"] <= 8:
            margen_map = {p.nombre: p.margen for p in platillos}
            margen = margen_map.get(flojo["nombre"])
            if margen is not None and margen < 45:
                accion = (
                    f"Revisa {flojo['nombre']}: solo {flojo['piezas']} piezas en el periodo "
                    f"y margen bajo. Retíralo o baja $10 el precio y mide la semana siguiente."
                )
            else:
                accion = (
                    f"{flojo['nombre']} casi no se pide ({flojo['piezas']} pieza{'s' if flojo['piezas'] != 1 else ''}). "
                    f"Ofrécelo como sugerencia junto a {ancla}, o retíralo si no mejora."
                )
    if clave != "dia" and por_dia[dia_flojo] < por_dia[dia_pico] * 0.55:
        ancla_txt = ancla if ancla != "—" else "el guisado más pedido"
        accion = (
            f"El {DIAS_ES[dia_flojo]} es el día más flojo. Arma un combo de {ancla_txt} "
            f"con agua de jamaica y anúncialo ese día en caja."
        )

    return {
        "hora_pico": f"{hora_pico:02d}:00",
        "hora_floja": f"{hora_floja:02d}:00",
        "dia_pico": dia_pico_txt,
        "platillo_ancla": ancla,
        "accion": accion,
        "notas": notas,
    }


def _fmt_corta(valor: float) -> str:
    return f"${valor:,.0f}"


def resumen_periodo(
    comandas: list[Comanda],
    platillos: list[Platillo],
    clave: str,
    ref: date,
    ahora: datetime | None = None,
) -> dict[str, Any]:
    if clave not in PERIODOS:
        clave = "dia"
    ahora = ahora or datetime.now()
    inicio, fin = rango_periodo(clave, ref)
    prev_inicio, prev_fin = rango_anterior(clave, inicio, fin)

    hasta_hora = None
    etiqueta_comparacion = "periodo anterior"
    if clave == "dia":
        if ref == ahora.date():
            hasta_hora = ahora.time().replace(second=0, microsecond=0)
            etiqueta_comparacion = "ayer a la misma hora"
        else:
            etiqueta_comparacion = "el día anterior"

    actuales = filtrar(comandas, inicio, fin, hasta_hora if clave == "dia" and ref == ahora.date() else None)
    anteriores = filtrar(
        comandas,
        prev_inicio,
        prev_fin,
        hasta_hora if clave == "dia" else None,
    )

    t_act = _totales(actuales)
    t_ant = _totales(anteriores)
    ranking = _ranking(actuales, platillos)
    if clave == "mes":
        g_inicio, g_fin = rango_mes_completo(ref)
        comandas_grafica = filtrar(comandas, g_inicio, g_fin)
    else:
        g_inicio, g_fin = inicio, fin
        comandas_grafica = actuales
    grafica = _serie_grafica(comandas_grafica, clave, g_inicio, g_fin)
    hora_src = _ventas_hora(comandas_grafica if clave == "mes" else actuales)
    grafica_hora = {
        "titulo": "Venta por hora",
        "leyenda_pico": "Hora pico",
        "leyenda_resto": "Resto del servicio",
        "filas": [
            {
                "etiqueta": h["hora"],
                "etiqueta_hover": h["hora"],
                "venta": h["venta"],
                "pico": h["pico"],
                "mostrar_etiqueta": True,
            }
            for h in hora_src
        ],
    }
    conocimiento = _conocimiento(
        comandas_grafica if clave == "mes" else actuales,
        platillos,
        clave,
        ranking,
        grafica=grafica,
    )

    kpis = {
        "venta": _delta(t_act["venta"], t_ant["venta"]),
        "inversion": _delta(t_act["inversion"], t_ant["inversion"]),
        "ganancia": _delta(t_act["ganancia"], t_ant["ganancia"]),
        "piezas": _delta(t_act["piezas"], t_ant["piezas"]),
        "margen": _delta(t_act["margen"], t_ant["margen"]),
    }

    return {
        "periodo": clave,
        "periodo_etiqueta": etiquetar_periodo(clave),
        "inicio": inicio.isoformat(),
        "fin": fin.isoformat(),
        "prev_inicio": prev_inicio.isoformat(),
        "prev_fin": prev_fin.isoformat(),
        "etiqueta_comparacion": etiqueta_comparacion,
        "kpis": kpis,
        "ranking": ranking,
        "grafica": grafica,
        "grafica_hora": grafica_hora,
        "ventas_hora": grafica["filas"],
        "conocimiento": conocimiento,
        "comandas_periodo": len(actuales),
        "metodos": _metodos(actuales),
        "nav_periodo": armar_nav_periodo(clave, ref, ahora.date()),
        "nav_mes": armar_nav_periodo("mes", ref, ahora.date()) if clave == "mes" else None,
    }


def _metodos(comandas: list[Comanda]) -> list[dict[str, Any]]:
    agg: dict[str, float] = defaultdict(float)
    for c in comandas:
        agg[c.metodo_pago] += c.venta
    total = sum(agg.values()) or 1.0
    orden = ["Efectivo", "Tarjeta", "Transferencia"]
    out = []
    for nombre in orden:
        monto = agg.get(nombre, 0.0)
        out.append({"nombre": nombre, "venta": monto, "pct": monto / total * 100.0})
    for nombre, monto in agg.items():
        if nombre not in orden:
            out.append({"nombre": nombre, "venta": monto, "pct": monto / total * 100.0})
    return out
