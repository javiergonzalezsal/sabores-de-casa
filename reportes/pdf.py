from __future__ import annotations

from io import BytesIO
from datetime import datetime
from typing import Any

from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)

from analisis.formato import fmt_entero, fmt_mxn, fmt_pct, fmt_delta_pct
from reportes.graficas import etiqueta_periodo, png_barras_horizontales, png_barras_verticales

CAFE = HexColor("#1c1410")
CAFE2 = HexColor("#2a1c14")
CREMA = HexColor("#f3e6d8")
NARANJA = HexColor("#e8893a")
TEXTO = HexColor("#241810")
MUTE = HexColor("#6b5344")
ROJO = HexColor("#c4453c")
LINEA = HexColor("#d9c4b0")
FONDO_KPI = HexColor("#f7efe6")


def construir_pdf(resumen: dict[str, Any], generado: datetime | None = None) -> bytes:
    generado = generado or datetime.now()
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.4 * cm,
        title=f"Reporte {resumen['periodo_etiqueta']} — Sabores de Casa",
        author="Sabores de Casa",
    )
    estilos = _estilos()
    story: list = []

    story.append(
        Table(
            [[Paragraph("SABORES DE CASA", estilos["marca"]), Paragraph("Reporte gerencial", estilos["marca_sub"])]],
            colWidths=[11 * cm, 7 * cm],
        )
    )
    cab_style = TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, -1), CAFE),
            ("TEXTCOLOR", (0, 0), (-1, -1), CREMA),
            ("LEFTPADDING", (0, 0), (-1, -1), 12),
            ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ("TOPPADDING", (0, 0), (-1, -1), 10),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ]
    )
    story[-1].setStyle(cab_style)
    story.append(Spacer(1, 8))

    periodo_txt = (
        f"<b>{resumen['periodo_etiqueta']}</b>  ·  {resumen['inicio']} a {resumen['fin']}"
        f"  ·  comparado con {resumen['etiqueta_comparacion']}"
    )
    story.append(Paragraph(periodo_txt, estilos["meta"]))
    story.append(Paragraph(f"Generado {generado.strftime('%Y-%m-%d %H:%M')}", estilos["meta_mute"]))
    story.append(Spacer(1, 10))

    k = resumen["kpis"]
    story.append(_tabla_kpis_dinero(k))
    story.append(Spacer(1, 6))
    story.append(_tabla_kpis_resto(k))
    story.append(Paragraph("Inversión: costo de lo vendido en el periodo.", estilos["pie_grafica"]))
    story.append(Spacer(1, 10))

    periodo_corto = etiqueta_periodo(resumen)
    grafica = resumen.get("grafica") or {"titulo": "Venta", "filas": [], "leyenda_pico": "Pico", "leyenda_resto": "Resto"}
    keep: list[BytesIO] = []

    def _imagen(png: bytes, alto_max=6.2 * cm) -> Image:
        bio = BytesIO(png)
        keep.append(bio)
        lector = ImageReader(bio)
        iw, ih = lector.getSize()
        ancho = 18 * cm
        alto = ancho * (ih / iw) if iw else alto_max
        if alto > alto_max:
            alto = alto_max
            ancho = alto * (iw / ih) if ih else ancho
        bio.seek(0)
        im = Image(bio, width=ancho, height=alto)
        im.hAlign = "CENTER"
        return im

    titulo_base = grafica.get("titulo") or "Venta"
    if periodo_corto and periodo_corto.casefold() not in titulo_base.casefold():
        titulo_ppal = f"{titulo_base} — {periodo_corto}"
    else:
        titulo_ppal = titulo_base
    png_ppal = png_barras_verticales(
        grafica.get("filas") or [],
        titulo_ppal,
        grafica.get("leyenda_pico") or "Pico",
        grafica.get("leyenda_resto") or "Resto",
    )
    if resumen.get("periodo") == "dia":
        pie_ppal = "Cada barra es una hora del día. Naranja = hora de mayor venta."
    elif resumen.get("periodo") == "semana":
        pie_ppal = "Cada barra es un día de la semana. Naranja = día de mayor venta."
    else:
        pie_ppal = "Cada barra es un día del mes. Naranja = día de mayor venta. Los días sin movimiento aparecen en $0."
    story.append(
        KeepTogether(
            [
                _imagen(png_ppal),
                Paragraph(pie_ppal, estilos["pie_grafica"]),
            ]
        )
    )
    story.append(Spacer(1, 10))

    if resumen.get("periodo") != "dia":
        gh = resumen.get("grafica_hora") or {}
        png_hora = png_barras_verticales(
            gh.get("filas") or [],
            f"Venta por hora — {periodo_corto}",
            gh.get("leyenda_pico") or "Hora pico",
            gh.get("leyenda_resto") or "Resto del servicio",
        )
        story.append(
            KeepTogether(
                [
                    _imagen(png_hora),
                    Paragraph(
                        "Suma de la venta a esa hora en todo el periodo. Naranja = hora pico.",
                        estilos["pie_grafica"],
                    ),
                ]
            )
        )
        story.append(Spacer(1, 10))

    top = resumen.get("ranking", {}).get("mas_pesos") or resumen.get("ranking", {}).get("mas_vendidos") or []
    png_top = png_barras_horizontales(top[:5], f"Más vendidos — {periodo_corto}")
    story.append(
        KeepTogether(
            [
                _imagen(png_top, 6.3 * cm),
                Paragraph(
                    "Los cinco platillos con más venta en pesos. Naranja = el de mayor monto.",
                    estilos["pie_grafica"],
                ),
            ]
        )
    )
    story.append(Spacer(1, 12))

    story.append(Paragraph("Ranking del periodo", estilos["h2"]))
    story.append(_tabla_ranking("Más vendidos", resumen["ranking"]["mas_vendidos"], estilos))
    story.append(Spacer(1, 8))
    story.append(_tabla_ranking("Menos vendidos", resumen["ranking"]["menos_vendidos"], estilos))
    story.append(Spacer(1, 8))
    story.append(_tabla_ranking("Más utilidad", resumen["ranking"]["mas_utilidad"], estilos, utilidad=True))
    story.append(Spacer(1, 14))

    conc = resumen["conocimiento"]
    story.append(Paragraph("Conocimiento del periodo", estilos["h2"]))
    notas = [
        [Paragraph(f"<b>{n['titulo']}</b><br/>{n['dato']}<br/>{n['texto']}", estilos["celda"]) for n in conc["notas"]]
    ]
    if notas[0]:
        tnotas = Table(notas, colWidths=[6 * cm] * len(notas[0]))
        tnotas.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), FONDO_KPI),
                    ("BOX", (0, 0), (-1, -1), 0.4, LINEA),
                    ("INNERGRID", (0, 0), (-1, -1), 0.3, LINEA),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(tnotas)
        story.append(Spacer(1, 8))

    accion_tabla = Table(
        [
            [Paragraph("Acción concreta", estilos["h3_naranja"])],
            [Paragraph(conc["accion"], estilos["accion"])],
        ],
        colWidths=[18 * cm],
    )
    accion_tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), FONDO_KPI),
                ("LINEBEFORE", (0, 0), (0, -1), 3, NARANJA),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, 0), 8),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 8),
            ]
        )
    )
    story.append(KeepTogether([accion_tabla]))

    def _encabezado(canvas, doc_):
        canvas.saveState()
        canvas.setFillColor(CAFE)
        canvas.rect(0, letter[1] - 0.45 * cm, letter[0], 0.45 * cm, fill=1, stroke=0)
        canvas.setFillColor(NARANJA)
        canvas.rect(0, letter[1] - 0.52 * cm, letter[0], 0.07 * cm, fill=1, stroke=0)
        canvas.setFillColor(MUTE)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(1.5 * cm, 0.7 * cm, "Sabores de Casa  ·  uso interno  ·  no distribuir")
        canvas.drawRightString(letter[0] - 1.5 * cm, 0.7 * cm, f"Página {doc_.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=_encabezado, onLaterPages=_encabezado)
    return buf.getvalue()


def _kpi_cmds_base(claves: tuple[str, ...], k: dict[str, Any], filas_valor: int = 1) -> list:
    cmds = [
        ("BACKGROUND", (0, 0), (-1, -1), FONDO_KPI),
        ("BOX", (0, 0), (-1, -1), 0.8, NARANJA),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, LINEA),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, filas_valor), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTSIZE", (0, 1), (-1, filas_valor), 14),
        ("FONTSIZE", (0, filas_valor + 1), (-1, filas_valor + 1), 8),
        ("TEXTCOLOR", (0, 0), (-1, 0), MUTE),
        ("TEXTCOLOR", (0, 1), (-1, filas_valor), CAFE),
        ("TEXTCOLOR", (0, filas_valor + 1), (-1, filas_valor + 1), MUTE),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]
    fila_delta = filas_valor + 1
    for i, clave in enumerate(claves):
        if k[clave]["caida"]:
            cmds.append(("TEXTCOLOR", (i, fila_delta), (i, fila_delta), ROJO))
            cmds.append(("FONTNAME", (i, fila_delta), (i, fila_delta), "Helvetica-Bold"))
    return cmds


def _tabla_kpis_dinero(k: dict[str, Any]) -> Table:
    claves = ("venta", "inversion", "ganancia")
    tabla = Table(
        [
            ["VENTA", "INVERSIÓN", "GANANCIA"],
            [
                fmt_mxn(k["venta"]["valor"]),
                fmt_mxn(k["inversion"]["valor"]),
                fmt_mxn(k["ganancia"]["valor"]),
            ],
            [
                f"{fmt_delta_pct(k['venta']['delta_pct'])} vs anterior",
                f"{fmt_delta_pct(k['inversion']['delta_pct'])} vs anterior",
                f"{fmt_delta_pct(k['ganancia']['delta_pct'])} vs anterior",
            ],
        ],
        colWidths=[6 * cm] * 3,
    )
    cmds = _kpi_cmds_base(claves, k)
    cmds.append(("BACKGROUND", (1, 1), (1, 1), HexColor("#efe0d0")))
    cmds.append(("TEXTCOLOR", (1, 1), (1, 1), CAFE))
    tabla.setStyle(TableStyle(cmds))
    return tabla


def _tabla_kpis_resto(k: dict[str, Any]) -> Table:
    claves = ("piezas", "margen")
    tabla = Table(
        [
            ["PIEZAS", "MARGEN"],
            [
                fmt_entero(int(k["piezas"]["valor"])),
                fmt_pct(k["margen"]["valor"]),
            ],
            [
                f"{fmt_delta_pct(k['piezas']['delta_pct'])} vs anterior",
                f"{fmt_delta_pct(k['margen']['delta_pct'])} vs anterior",
            ],
        ],
        colWidths=[9 * cm] * 2,
    )
    tabla.setStyle(TableStyle(_kpi_cmds_base(claves, k)))
    return tabla


def _estilos() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "marca": ParagraphStyle(
            "marca",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=16,
            textColor=CREMA,
            alignment=TA_LEFT,
        ),
        "marca_sub": ParagraphStyle(
            "marca_sub",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=11,
            textColor=NARANJA,
            alignment=TA_RIGHT,
        ),
        "meta": ParagraphStyle(
            "meta",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10,
            textColor=TEXTO,
            leading=14,
        ),
        "meta_mute": ParagraphStyle(
            "meta_mute",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            textColor=MUTE,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=13,
            textColor=CAFE,
            spaceAfter=6,
        ),
        "h3_naranja": ParagraphStyle(
            "h3_naranja",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            textColor=NARANJA,
            spaceAfter=4,
        ),
        "kpi_label": ParagraphStyle(
            "kpi_label",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            textColor=MUTE,
            alignment=TA_LEFT,
        ),
        "kpi_valor": ParagraphStyle(
            "kpi_valor",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=14,
            textColor=CAFE,
            leading=18,
        ),
        "kpi_delta_ok": ParagraphStyle(
            "kpi_delta_ok",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            textColor=MUTE,
        ),
        "kpi_delta_down": ParagraphStyle(
            "kpi_delta_down",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            textColor=ROJO,
        ),
        "celda": ParagraphStyle(
            "celda",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            textColor=TEXTO,
            leading=12,
        ),
        "celda_b": ParagraphStyle(
            "celda_b",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            textColor=TEXTO,
        ),
        "th": ParagraphStyle(
            "th",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            textColor=CREMA,
        ),
        "accion": ParagraphStyle(
            "accion",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=11,
            textColor=TEXTO,
            leading=15,
        ),
        "pie_grafica": ParagraphStyle(
            "pie_grafica",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8,
            textColor=MUTE,
            leading=11,
            spaceBefore=4,
            spaceAfter=4,
        ),
    }


def _tabla_ranking(titulo: str, filas: list[dict], estilos: dict, utilidad: bool = False) -> Table:
    datos = [[titulo, "", "", ""], ["#", "Platillo", "Piezas", "Utilidad" if utilidad else "Venta"]]
    for i, f in enumerate(filas, start=1):
        monto = fmt_mxn(f["ganancia"] if utilidad else f["venta"])
        datos.append([str(i), f["nombre"], fmt_entero(int(f["piezas"])), monto])
    if len(datos) == 2:
        datos.append(["—", "Sin movimientos", "0", fmt_mxn(0)])
    t = Table(datos, colWidths=[1.2 * cm, 9.6 * cm, 3.2 * cm, 4 * cm])
    t.setStyle(
        TableStyle(
            [
                ("SPAN", (0, 0), (-1, 0)),
                ("BACKGROUND", (0, 0), (-1, 0), CAFE),
                ("TEXTCOLOR", (0, 0), (-1, 0), CREMA),
                ("FONTNAME", (0, 0), (0, 0), "Helvetica-Bold"),
                ("BACKGROUND", (0, 1), (-1, 1), CAFE2),
                ("TEXTCOLOR", (0, 1), (-1, 1), CREMA),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 1), (-1, -1), 9),
                ("TEXTCOLOR", (0, 2), (-1, -1), TEXTO),
                ("BACKGROUND", (0, 2), (-1, -1), HexColor("#fffaf4")),
                ("ROWBACKGROUNDS", (0, 2), (-1, -1), [HexColor("#fffaf4"), HexColor("#f3e6d8")]),
                ("GRID", (0, 1), (-1, -1), 0.3, LINEA),
                ("ALIGN", (0, 1), (0, -1), "CENTER"),
                ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return t


def _tabla_serie(grafica: dict, estilos: dict) -> Table:
    filas = grafica.get("filas") or []
    col0 = "Hora" if "hora" in (grafica.get("titulo") or "").lower() else "Día"
    pico = grafica.get("leyenda_pico") or "Pico"
    resto = grafica.get("leyenda_resto") or "Resto"
    datos = [[col0, "Venta", "Marca"]]
    for f in filas:
        marca = pico if f.get("pico") else resto
        datos.append([f.get("etiqueta") or f.get("hora") or "", fmt_mxn(f.get("venta") or 0), marca])
    t = Table(datos, colWidths=[3.2 * cm, 5.5 * cm, 9.3 * cm])
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), CAFE),
        ("TEXTCOLOR", (0, 0), (-1, 0), CREMA),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.3, LINEA),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("BACKGROUND", (0, 1), (-1, -1), HexColor("#fffaf4")),
        ("TEXTCOLOR", (0, 1), (-1, -1), TEXTO),
    ]
    for i, f in enumerate(filas, start=1):
        if f.get("pico"):
            style_cmds.append(("BACKGROUND", (0, i), (-1, i), HexColor("#f3d3b0")))
            style_cmds.append(("TEXTCOLOR", (2, i), (2, i), NARANJA))
            style_cmds.append(("FONTNAME", (0, i), (-1, i), "Helvetica-Bold"))
    t.setStyle(TableStyle(style_cmds))
    return t


def _estilo_tabla_simple() -> TableStyle:
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), CAFE),
            ("TEXTCOLOR", (0, 0), (-1, 0), CREMA),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("TEXTCOLOR", (0, 1), (-1, -1), TEXTO),
            ("BACKGROUND", (0, 1), (-1, -1), HexColor("#fffaf4")),
            ("GRID", (0, 0), (-1, -1), 0.3, LINEA),
            ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]
    )
