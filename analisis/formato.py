from __future__ import annotations


def fmt_mxn(valor: float | int | None) -> str:
    n = 0.0 if valor is None else float(valor)
    return f"${n:,.2f}"


def fmt_entero(valor: float | int | None) -> str:
    n = 0 if valor is None else int(round(float(valor)))
    return f"{n:,}"


def fmt_pct(valor: float | None) -> str:
    n = 0.0 if valor is None else float(valor)
    return f"{n:.1f}%"


def fmt_delta_pct(valor: float | None) -> str:
    n = 0.0 if valor is None else float(valor)
    if abs(n) < 0.05:
        return "0%"
    signo = "+" if n > 0 else ""
    return f"{signo}{n:.1f}%"
