from __future__ import annotations

import random
import secrets
from datetime import date, datetime, timedelta

from modelos.comanda import Comanda
from modelos.platillo import Platillo
from modelos.usuario import Usuario
from persistencia.almacen import Almacen
from persistencia.rutas import SECRETO_SESION
from persistencia.seguridad import hashear_password

CLAVE_GERENTE = "CasaGerente26"
CLAVE_CAJA = "CasaCaja26"

PLATILLOS_BASE = [
    Platillo(1, "Chilaquiles verdes", "Desayuno", 78.0, 29.0, True),
    Platillo(2, "Chilaquiles rojos", "Desayuno", 78.0, 29.0, True),
    Platillo(3, "Huevos a la mexicana", "Desayuno", 68.0, 24.0, True),
    Platillo(4, "Enchiladas suizas", "Guisado", 88.0, 34.0, True),
    Platillo(5, "Enchiladas de mole", "Guisado", 92.0, 36.0, True),
    Platillo(6, "Tinga de pollo", "Guisado", 82.0, 31.0, True),
    Platillo(7, "Picadillo", "Guisado", 80.0, 30.0, True),
    Platillo(8, "Rajas con crema", "Guisado", 78.0, 28.0, True),
    Platillo(9, "Mole de olla", "Caldo", 95.0, 38.0, True),
    Platillo(10, "Pozole rojo", "Caldo", 98.0, 39.0, True),
    Platillo(11, "Sopa de tortilla", "Caldo", 58.0, 20.0, True),
    Platillo(12, "Milanesa de res", "Guisado", 115.0, 52.0, True),
    Platillo(13, "Milanesa de pollo", "Guisado", 105.0, 45.0, True),
    Platillo(14, "Carne asada", "Guisado", 135.0, 62.0, True),
    Platillo(15, "Flautas de pollo", "Antojito", 82.0, 30.0, True),
    Platillo(16, "Quesadillas (3 pzas)", "Antojito", 55.0, 18.0, True),
    Platillo(17, "Agua de jamaica", "Bebida", 25.0, 6.0, True),
    Platillo(18, "Café de olla", "Bebida", 22.0, 5.0, True),
    Platillo(19, "Flan napolitano", "Postre", 38.0, 13.0, True),
]

PESO_PLATILLO = {
    1: 9,
    2: 8,
    3: 6,
    4: 10,
    5: 7,
    6: 9,
    7: 6,
    8: 4,
    9: 5,
    10: 8,
    11: 5,
    12: 7,
    13: 6,
    14: 4,
    15: 7,
    16: 8,
    17: 12,
    18: 7,
    19: 4,
}

PESO_HORA = {
    8: 4,
    9: 6,
    10: 7,
    11: 8,
    12: 13,
    13: 16,
    14: 17,
    15: 12,
    16: 6,
    17: 8,
    18: 15,
    19: 22,
    20: 14,
    21: 9,
    22: 4,
}

FIN_DEMO = date(2026, 9, 30)

PESO_DIA = {
    0: 0.88,  # lunes
    1: 0.78,  # martes (más flojo)
    2: 0.95,
    3: 1.08,  # jueves, pozole
    4: 1.12,
    5: 1.35,
    6: 1.22,
}

METODOS = [("Efectivo", 55), ("Tarjeta", 30), ("Transferencia", 15)]


def asegurar_secreto() -> str:
    if not SECRETO_SESION.exists() or not SECRETO_SESION.read_text(encoding="utf-8").strip():
        SECRETO_SESION.parent.mkdir(parents=True, exist_ok=True)
        SECRETO_SESION.write_text(secrets.token_hex(32), encoding="utf-8")
    return SECRETO_SESION.read_text(encoding="utf-8").strip()


def sembrar_usuarios(almacen: Almacen) -> None:
    almacen.guardar_usuarios(
        [
            Usuario("gerente", hashear_password(CLAVE_GERENTE), "gerente", "Gerencia"),
            Usuario("caja", hashear_password(CLAVE_CAJA), "caja", "Caja"),
        ]
    )


def sembrar_platillos(almacen: Almacen) -> None:
    almacen.guardar_platillos(PLATILLOS_BASE)


def sembrar_comandas(almacen: Almacen) -> None:
    rng = random.Random(20260905)
    inicio = date(2026, 6, 15)
    fin = max(date.today(), FIN_DEMO)
    filas: list[Comanda] = []
    cid = 1
    dia = inicio
    while dia <= fin:
        lote = _generar_dia(rng, dia, cid, recortar_hoy=False)
        filas.extend(lote)
        if lote:
            cid = lote[-1].id + 1
        dia += timedelta(days=1)
    almacen.reemplazar_comandas(filas)


def sembrar_demostracion(almacen: Almacen | None = None) -> None:
    almacen = almacen or Almacen()
    sembrar_usuarios(almacen)
    sembrar_platillos(almacen)
    sembrar_comandas(almacen)


def asegurar_datos(forzar: bool = False) -> None:
    from persistencia.bd import inicializar_bd

    inicializar_bd(forzar=forzar)


def _elegir(rng: random.Random, pares: list[tuple]) -> object:
    total = sum(p[1] for p in pares)
    tiro = rng.uniform(0, total)
    acum = 0.0
    for valor, peso in pares:
        acum += peso
        if tiro <= acum:
            return valor
    return pares[-1][0]


def _generar_dia(
    rng: random.Random,
    dia: date,
    cid_inicial: int,
    recortar_hoy: bool = False,
) -> list[Comanda]:
    platillos = {p.id: p for p in PLATILLOS_BASE}
    factor = PESO_DIA[dia.weekday()]
    n_tickets = max(14, int(rng.gauss(36 * factor, 5)))
    horas = list(PESO_HORA.keys())
    if recortar_hoy and dia == date.today():
        horas = [h for h in horas if h <= datetime.now().hour]
        if not horas:
            return []
    pesos_h = [PESO_HORA[h] for h in horas]
    ids = list(PESO_PLATILLO.keys())
    pesos_p = list(PESO_PLATILLO.values())
    if dia.weekday() == 3:
        pesos_p = [w * 2.2 if i == 10 else w for i, w in zip(ids, pesos_p)]
    if dia.weekday() == 1:
        pesos_p = [w * 0.7 if i in {12, 14} else w for i, w in zip(ids, pesos_p)]
    filas: list[Comanda] = []
    cid = cid_inicial
    for _ in range(n_tickets):
        hora = rng.choices(horas, weights=pesos_h, k=1)[0]
        minuto = rng.randint(0, 59)
        pid = rng.choices(ids, weights=pesos_p, k=1)[0]
        if hora <= 11:
            desayuno = [1, 2, 3, 18]
            if rng.random() < 0.55:
                pid = rng.choice(desayuno)
        if hora >= 12 and rng.random() < 0.22:
            pid = 17
        platillo = platillos[pid]
        cantidad = 1
        if platillo.categoria in {"Bebida", "Postre", "Antojito"} and rng.random() < 0.25:
            cantidad = 2
        elif rng.random() < 0.08:
            cantidad = 2
        metodo = _elegir(rng, METODOS)
        usuario = "caja" if rng.random() < 0.85 else "gerente"
        filas.append(
            Comanda(
                id=cid,
                fecha=dia.isoformat(),
                hora=f"{hora:02d}:{minuto:02d}",
                platillo_id=platillo.id,
                nombre_platillo=platillo.nombre,
                cantidad=cantidad,
                precio_unitario=platillo.precio_venta,
                costo_unitario=platillo.costo,
                metodo_pago=str(metodo),
                usuario=usuario,
            )
        )
        cid += 1
    return filas


def completar_hasta_hoy(almacen: Almacen) -> None:
    existentes = almacen.comandas()
    if not existentes:
        sembrar_comandas(almacen)
        return
    ultima = max(date.fromisoformat(c.fecha) for c in existentes)
    inicio = ultima + timedelta(days=1)
    if inicio > date.today():
        return
    rng = random.Random(20260905 + inicio.toordinal())
    cid = max(c.id for c in existentes) + 1
    extra: list[Comanda] = []
    dia = inicio
    while dia <= date.today():
        lote = _generar_dia(rng, dia, cid, recortar_hoy=False)
        extra.extend(lote)
        if lote:
            cid = lote[-1].id + 1
        dia += timedelta(days=1)
    if extra:
        almacen.agregar_comandas(extra)


def _dias_septiembre_2026(almacen: Almacen) -> set[str]:
    return {c.fecha for c in almacen.comandas() if c.fecha.startswith("2026-09-")}


def rellenar_septiembre_2026(almacen: Almacen) -> None:
    """Deja septiembre 2026 con movimiento los 30 días, sin borrar el resto del histórico."""
    esperados = {date(2026, 9, d).isoformat() for d in range(1, 31)}
    if esperados <= _dias_septiembre_2026(almacen):
        return
    resto = [
        c
        for c in almacen.comandas()
        if not (c.fecha >= "2026-09-01" and c.fecha <= "2026-09-30")
    ]
    rng = random.Random(20260930)
    cid = max((c.id for c in resto), default=0) + 1
    septiembre: list[Comanda] = []
    dia = date(2026, 9, 1)
    while dia <= FIN_DEMO:
        lote = _generar_dia(rng, dia, cid, recortar_hoy=False)
        septiembre.extend(lote)
        if lote:
            cid = lote[-1].id + 1
        dia += timedelta(days=1)
    unidos = resto + septiembre
    unidos.sort(key=lambda c: (c.fecha, c.hora, c.id))
    for i, comanda in enumerate(unidos, start=1):
        comanda.id = i
    almacen.reemplazar_comandas(unidos)


if __name__ == "__main__":
    from persistencia.bd import inicializar_bd

    inicializar_bd(forzar=True)
    print("Datos de ejemplo generados en la base SQLite:", datetime.now().isoformat(timespec="seconds"))
