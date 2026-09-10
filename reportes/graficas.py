from __future__ import annotations

from io import BytesIO
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter

FONDO = "#1c1410"
CREMA = "#f3e6d8"
NARANJA = "#e8893a"
RESTO = "#6a4634"
DIM = "#d7c3ae"
EJE = "#c4b09a"
REJILLA = "#3a2a22"

MESES = [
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


def etiqueta_periodo(resumen: dict[str, Any]) -> str:
    clave = resumen.get("periodo")
    inicio = resumen.get("inicio", "")
    fin = resumen.get("fin", "")
    try:
        y, m, d = [int(x) for x in str(inicio)[:10].split("-")]
        y2, m2, d2 = [int(x) for x in str(fin)[:10].split("-")]
    except ValueError:
        return resumen.get("periodo_etiqueta") or ""
    if clave == "mes":
        return f"{MESES[m - 1]} {y}"
    if clave == "semana":
        if m == m2:
            return f"{d} a {d2} {MESES[m - 1][:3]} {y2}"
        return f"{d} {MESES[m - 1][:3]} a {d2} {MESES[m2 - 1][:3]} {y2}"
    return f"{d} de {MESES[m - 1]} {y}"


def png_barras_verticales(
    filas: list[dict[str, Any]],
    titulo: str,
    leyenda_pico: str,
    leyenda_resto: str,
) -> bytes:
    fig, ax = _lienzo(10.4, 3.35)
    if not filas:
        ax.text(0.5, 0.5, "Sin ventas para graficar", ha="center", va="center", color=DIM, fontsize=11)
        ax.set_axis_off()
        return _a_png(fig)

    xs = list(range(len(filas)))
    ys = [float(f.get("venta") or 0) for f in filas]
    colores = [NARANJA if f.get("pico") else RESTO for f in filas]
    ax.bar(xs, ys, color=colores, width=0.72, zorder=3)
    ax.set_title(titulo, color=CREMA, fontsize=11, fontweight="bold", loc="left", pad=8)
    etiquetas = []
    for f in filas:
        if f.get("mostrar_etiqueta", True):
            etiquetas.append(str(f.get("etiqueta") or ""))
        else:
            etiquetas.append("")
    ax.set_xticks(xs)
    ax.set_xticklabels(etiquetas, color=EJE, fontsize=8)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"${v:,.0f}"))
    ax.tick_params(colors=EJE, labelsize=8)
    _eje(ax)
    _leyenda(ax, leyenda_pico, leyenda_resto)
    return _a_png(fig)


def png_barras_horizontales(items: list[dict[str, Any]], titulo: str) -> bytes:
    fig, ax = _lienzo(10.4, 3.55)
    if not items:
        ax.text(0.5, 0.5, "Sin ventas para graficar", ha="center", va="center", color=DIM, fontsize=11)
        ax.set_axis_off()
        return _a_png(fig)

    nombres = [str(i.get("nombre") or "") for i in reversed(items)]
    montos = [float(i.get("venta") or 0) for i in reversed(items)]
    colores = [NARANJA if n == len(items) - 1 else RESTO for n in range(len(items))]
    ax.barh(range(len(nombres)), montos, color=colores, height=0.64, zorder=3)
    ax.set_yticks(range(len(nombres)))
    ax.set_yticklabels(nombres, color=CREMA, fontsize=9)
    ax.set_title(titulo, color=CREMA, fontsize=11, fontweight="bold", loc="left", pad=8)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"${v:,.0f}"))
    ax.tick_params(axis="x", colors=EJE, labelsize=8)
    ax.tick_params(axis="y", length=0)
    _eje(ax)
    return _a_png(fig)


def _lienzo(ancho: float, alto: float):
    fig, ax = plt.subplots(figsize=(ancho, alto), dpi=140)
    fig.patch.set_facecolor(FONDO)
    ax.set_facecolor(FONDO)
    return fig, ax


def _eje(ax) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(REJILLA)
    ax.spines["bottom"].set_color(REJILLA)
    ax.yaxis.grid(True, color=REJILLA, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", length=0)


def _leyenda(ax, pico: str, resto: str) -> None:
    leg = ax.legend(
        handles=[
            Patch(facecolor=NARANJA, edgecolor=NARANJA, label=pico),
            Patch(facecolor=RESTO, edgecolor=RESTO, label=resto),
        ],
        loc="upper right",
        fontsize=8,
        frameon=True,
        labelcolor=CREMA,
        borderpad=0.5,
    )
    marco = leg.get_frame()
    marco.set_facecolor(FONDO)
    marco.set_edgecolor(REJILLA)


def _a_png(fig) -> bytes:
    buf = BytesIO()
    fig.savefig(buf, format="png", facecolor=fig.get_facecolor(), bbox_inches="tight", pad_inches=0.16)
    plt.close(fig)
    return buf.getvalue()
