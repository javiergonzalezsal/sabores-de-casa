from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from typing import Iterator

from persistencia.csv_store import CsvStore
from persistencia.rutas import (
    BASE_DATOS,
    CAMPOS_COMANDAS,
    CAMPOS_DECISIONES,
    CAMPOS_PLATILLOS,
    CAMPOS_USUARIOS,
    COMANDAS_CSV,
    DECISIONES_CSV,
    PLATILLOS_CSV,
    USUARIOS_CSV,
)

_lock = threading.RLock()
_conexion: sqlite3.Connection | None = None

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    usuario TEXT PRIMARY KEY,
    password_hash TEXT NOT NULL,
    rol TEXT NOT NULL CHECK (rol IN ('gerente', 'caja')),
    nombre TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS platillos (
    id INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL,
    categoria TEXT NOT NULL CHECK (
        categoria IN ('Desayuno', 'Guisado', 'Caldo', 'Antojito', 'Bebida', 'Postre')
    ),
    precio_venta REAL NOT NULL CHECK (precio_venta > 0),
    costo REAL NOT NULL CHECK (costo >= 0),
    activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
);

CREATE TABLE IF NOT EXISTS comandas (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    hora TEXT NOT NULL,
    platillo_id INTEGER NOT NULL REFERENCES platillos(id),
    nombre_platillo TEXT NOT NULL,
    cantidad INTEGER NOT NULL CHECK (cantidad >= 1),
    precio_unitario REAL NOT NULL CHECK (precio_unitario > 0),
    costo_unitario REAL NOT NULL CHECK (costo_unitario >= 0),
    metodo_pago TEXT NOT NULL CHECK (metodo_pago IN ('Efectivo', 'Tarjeta', 'Transferencia')),
    usuario TEXT NOT NULL REFERENCES usuarios(usuario)
);

CREATE TABLE IF NOT EXISTS decisiones (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    fecha TEXT NOT NULL,
    hora TEXT NOT NULL,
    tipo TEXT NOT NULL CHECK (tipo IN ('ajustar_precio', 'retirar', 'reactivar', 'alta')),
    platillo_id INTEGER NOT NULL REFERENCES platillos(id),
    detalle TEXT NOT NULL,
    usuario TEXT NOT NULL REFERENCES usuarios(usuario)
);

CREATE INDEX IF NOT EXISTS idx_comandas_fecha ON comandas(fecha);
CREATE INDEX IF NOT EXISTS idx_comandas_platillo ON comandas(platillo_id);
CREATE INDEX IF NOT EXISTS idx_decisiones_fecha ON decisiones(fecha);
"""


def conectar() -> sqlite3.Connection:
    global _conexion
    with _lock:
        if _conexion is None:
            BASE_DATOS.parent.mkdir(parents=True, exist_ok=True)
            con = sqlite3.connect(str(BASE_DATOS), check_same_thread=False)
            con.row_factory = sqlite3.Row
            con.execute("PRAGMA foreign_keys = ON")
            con.execute("PRAGMA journal_mode = DELETE")
            con.execute("PRAGMA busy_timeout = 5000")
            _conexion = con
        return _conexion


def cerrar_conexion() -> None:
    global _conexion
    with _lock:
        if _conexion is not None:
            try:
                _conexion.execute("PRAGMA journal_mode = DELETE")
            except sqlite3.Error:
                pass
            _conexion.close()
            _conexion = None


@contextmanager
def transaccion() -> Iterator[sqlite3.Connection]:
    with _lock:
        con = conectar()
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise


def consultar(sql: str, params: tuple | list = ()) -> list[sqlite3.Row]:
    with _lock:
        return conectar().execute(sql, params).fetchall()


def consultar_uno(sql: str, params: tuple | list = ()) -> sqlite3.Row | None:
    with _lock:
        return conectar().execute(sql, params).fetchone()


def ejecutar(sql: str, params: tuple | list = ()) -> sqlite3.Cursor:
    with _lock:
        con = conectar()
        cur = con.execute(sql, params)
        con.commit()
        return cur


def crear_tablas() -> None:
    with transaccion() as con:
        con.executescript(ESQUEMA)
        _migrar_tipo_alta(con)


def _migrar_tipo_alta(con: sqlite3.Connection) -> None:
    fila = con.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'decisiones'"
    ).fetchone()
    if not fila or not fila[0] or "'alta'" in fila[0]:
        return
    con.execute(
        """
        CREATE TABLE decisiones_nueva (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT NOT NULL,
            hora TEXT NOT NULL,
            tipo TEXT NOT NULL CHECK (tipo IN ('ajustar_precio', 'retirar', 'reactivar', 'alta')),
            platillo_id INTEGER NOT NULL REFERENCES platillos(id),
            detalle TEXT NOT NULL,
            usuario TEXT NOT NULL REFERENCES usuarios(usuario)
        )
        """
    )
    con.execute(
        """
        INSERT INTO decisiones_nueva (id, fecha, hora, tipo, platillo_id, detalle, usuario)
        SELECT id, fecha, hora, tipo, platillo_id, detalle, usuario FROM decisiones
        """
    )
    con.execute("DROP TABLE decisiones")
    con.execute("ALTER TABLE decisiones_nueva RENAME TO decisiones")
    con.execute("CREATE INDEX IF NOT EXISTS idx_decisiones_fecha ON decisiones(fecha)")


def tabla_vacia(nombre: str) -> bool:
    permitidas = {"usuarios", "platillos", "comandas", "decisiones"}
    if nombre not in permitidas:
        raise ValueError(f"Tabla no permitida: {nombre}")
    fila = consultar_uno(f"SELECT COUNT(*) AS n FROM {nombre}")
    return int(fila["n"]) == 0 if fila else True


def _vaciar_tablas() -> None:
    with transaccion() as con:
        con.execute("DELETE FROM decisiones")
        con.execute("DELETE FROM comandas")
        con.execute("DELETE FROM platillos")
        con.execute("DELETE FROM usuarios")
        con.execute("DELETE FROM sqlite_sequence")


def _leer_csv(ruta, campos: list[str]) -> list[dict]:
    if not ruta.exists() or ruta.stat().st_size == 0:
        return []
    return CsvStore(ruta, campos, crear_si_falta=False).leer()


def _importar_csv_tablas_vacias() -> None:
    """Carga CSV de respaldo solo en tablas vacías. No escribe de vuelta a CSV."""
    usuarios = _leer_csv(USUARIOS_CSV, CAMPOS_USUARIOS) if tabla_vacia("usuarios") else []
    platillos = _leer_csv(PLATILLOS_CSV, CAMPOS_PLATILLOS) if tabla_vacia("platillos") else []

    with transaccion() as con:
        if usuarios and tabla_vacia("usuarios"):
            con.executemany(
                """
                INSERT INTO usuarios (usuario, password_hash, rol, nombre)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (
                        f["usuario"].strip(),
                        f["password_hash"].strip(),
                        f["rol"].strip(),
                        f["nombre"].strip(),
                    )
                    for f in usuarios
                    if f.get("usuario")
                ],
            )
        if platillos and tabla_vacia("platillos"):
            con.executemany(
                """
                INSERT INTO platillos (id, nombre, categoria, precio_venta, costo, activo)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        int(f["id"]),
                        f["nombre"].strip(),
                        f["categoria"].strip(),
                        float(f["precio_venta"]),
                        float(f["costo"]),
                        1 if str(f["activo"]).strip() in {"1", "si", "sí", "true", "True"} else 0,
                    )
                    for f in platillos
                    if f.get("id")
                ],
            )

    if tabla_vacia("comandas"):
        comandas = _leer_csv(COMANDAS_CSV, CAMPOS_COMANDAS)
        if comandas:
            with transaccion() as con:
                con.executemany(
                    """
                    INSERT INTO comandas (
                        id, fecha, hora, platillo_id, nombre_platillo, cantidad,
                        precio_unitario, costo_unitario, metodo_pago, usuario
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            int(f["id"]),
                            f["fecha"].strip(),
                            f["hora"].strip()[:5],
                            int(f["platillo_id"]),
                            f["nombre_platillo"].strip(),
                            int(f["cantidad"]),
                            float(f["precio_unitario"]),
                            float(f["costo_unitario"]),
                            f["metodo_pago"].strip(),
                            f.get("usuario", "").strip() or "caja",
                        )
                        for f in comandas
                        if f.get("id")
                    ],
                )

    if tabla_vacia("decisiones"):
        decisiones = _leer_csv(DECISIONES_CSV, CAMPOS_DECISIONES)
        if decisiones:
            with transaccion() as con:
                con.executemany(
                    """
                    INSERT INTO decisiones (id, fecha, hora, tipo, platillo_id, detalle, usuario)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            int(f["id"]),
                            f["fecha"].strip(),
                            f["hora"].strip()[:5],
                            f["tipo"].strip(),
                            int(f["platillo_id"]),
                            f["detalle"].strip(),
                            f["usuario"].strip(),
                        )
                        for f in decisiones
                        if f.get("id")
                    ],
                )


def inicializar_bd(forzar: bool = False) -> None:
    """Crea tablas e inserta datos de demostración si la base está vacía."""
    from persistencia.almacen import Almacen
    from persistencia.seed import (
        asegurar_secreto,
        rellenar_septiembre_2026,
        sembrar_comandas,
        sembrar_demostracion,
        sembrar_platillos,
        sembrar_usuarios,
    )

    crear_tablas()
    asegurar_secreto()

    if forzar:
        _vaciar_tablas()
        sembrar_demostracion(Almacen())
        return

    vacia = tabla_vacia("usuarios") and tabla_vacia("platillos") and tabla_vacia("comandas")
    _importar_csv_tablas_vacias()

    almacen = Almacen()
    if tabla_vacia("usuarios"):
        sembrar_usuarios(almacen)
    if tabla_vacia("platillos"):
        sembrar_platillos(almacen)
    if tabla_vacia("comandas"):
        sembrar_comandas(almacen)
    if vacia:
        rellenar_septiembre_2026(almacen)


if __name__ == "__main__":
    inicializar_bd()
    print("Base de datos lista:", BASE_DATOS)
