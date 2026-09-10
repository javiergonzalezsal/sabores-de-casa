from __future__ import annotations

from modelos.comanda import Comanda
from modelos.decision import Decision
from modelos.platillo import Platillo, clave_nombre
from modelos.usuario import Usuario
from persistencia.bd import consultar, consultar_uno, ejecutar, transaccion


def _platillo(fila) -> Platillo:
    return Platillo.desde_fila(dict(fila))


def _comanda(fila) -> Comanda:
    return Comanda.desde_fila(dict(fila))


def _decision(fila) -> Decision:
    return Decision.desde_fila(dict(fila))


def _usuario(fila) -> Usuario:
    return Usuario.desde_fila(dict(fila))


class Almacen:
    def platillos(self) -> list[Platillo]:
        filas = consultar(
            "SELECT id, nombre, categoria, precio_venta, costo, activo FROM platillos ORDER BY id"
        )
        return [_platillo(f) for f in filas]

    def platillo(self, platillo_id: int) -> Platillo | None:
        fila = consultar_uno(
            "SELECT id, nombre, categoria, precio_venta, costo, activo FROM platillos WHERE id = ?",
            (platillo_id,),
        )
        return _platillo(fila) if fila else None

    def platillos_activos(self) -> list[Platillo]:
        filas = consultar(
            """
            SELECT id, nombre, categoria, precio_venta, costo, activo
            FROM platillos
            WHERE activo = 1
            ORDER BY id
            """
        )
        return [_platillo(f) for f in filas]

    def guardar_platillos(self, lista: list[Platillo]) -> None:
        with transaccion() as con:
            con.executemany(
                """
                INSERT INTO platillos (id, nombre, categoria, precio_venta, costo, activo)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    nombre = excluded.nombre,
                    categoria = excluded.categoria,
                    precio_venta = excluded.precio_venta,
                    costo = excluded.costo,
                    activo = excluded.activo
                """,
                [
                    (
                        p.id,
                        p.nombre,
                        p.categoria,
                        p.precio_venta,
                        p.costo,
                        1 if p.activo else 0,
                    )
                    for p in lista
                ],
            )

    def nombre_ocupado(self, nombre: str, excepto_id: int | None = None) -> bool:
        clave = clave_nombre(nombre)
        if not clave:
            return False
        for p in self.platillos():
            if excepto_id is not None and p.id == excepto_id:
                continue
            if clave_nombre(p.nombre) == clave:
                return True
        return False

    def agregar_platillo(self, platillo: Platillo) -> Platillo:
        cur = ejecutar(
            """
            INSERT INTO platillos (nombre, categoria, precio_venta, costo, activo)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                platillo.nombre,
                platillo.categoria,
                platillo.precio_venta,
                platillo.costo,
                1 if platillo.activo else 0,
            ),
        )
        platillo.id = int(cur.lastrowid)
        return platillo

    def actualizar_platillo(self, platillo: Platillo) -> None:
        ejecutar(
            """
            UPDATE platillos
            SET nombre = ?, categoria = ?, precio_venta = ?, costo = ?, activo = ?
            WHERE id = ?
            """,
            (
                platillo.nombre,
                platillo.categoria,
                platillo.precio_venta,
                platillo.costo,
                1 if platillo.activo else 0,
                platillo.id,
            ),
        )

    def comandas(self) -> list[Comanda]:
        filas = consultar(
            """
            SELECT id, fecha, hora, platillo_id, nombre_platillo, cantidad,
                   precio_unitario, costo_unitario, metodo_pago, usuario
            FROM comandas
            ORDER BY fecha, hora, id
            """
        )
        return [_comanda(f) for f in filas]

    def agregar_comanda(self, comanda: Comanda) -> Comanda:
        if comanda.id > 0:
            ejecutar(
                """
                INSERT INTO comandas (
                    id, fecha, hora, platillo_id, nombre_platillo, cantidad,
                    precio_unitario, costo_unitario, metodo_pago, usuario
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    comanda.id,
                    comanda.fecha,
                    comanda.hora,
                    comanda.platillo_id,
                    comanda.nombre_platillo,
                    comanda.cantidad,
                    comanda.precio_unitario,
                    comanda.costo_unitario,
                    comanda.metodo_pago,
                    comanda.usuario,
                ),
            )
            return comanda
        cur = ejecutar(
            """
            INSERT INTO comandas (
                fecha, hora, platillo_id, nombre_platillo, cantidad,
                precio_unitario, costo_unitario, metodo_pago, usuario
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                comanda.fecha,
                comanda.hora,
                comanda.platillo_id,
                comanda.nombre_platillo,
                comanda.cantidad,
                comanda.precio_unitario,
                comanda.costo_unitario,
                comanda.metodo_pago,
                comanda.usuario,
            ),
        )
        comanda.id = int(cur.lastrowid)
        return comanda

    def agregar_comandas(self, lista: list[Comanda]) -> None:
        if not lista:
            return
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
                        c.id,
                        c.fecha,
                        c.hora,
                        c.platillo_id,
                        c.nombre_platillo,
                        c.cantidad,
                        c.precio_unitario,
                        c.costo_unitario,
                        c.metodo_pago,
                        c.usuario,
                    )
                    for c in lista
                ],
            )

    def reemplazar_comandas(self, lista: list[Comanda]) -> None:
        with transaccion() as con:
            con.execute("DELETE FROM comandas")
            if lista:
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
                            c.id,
                            c.fecha,
                            c.hora,
                            c.platillo_id,
                            c.nombre_platillo,
                            c.cantidad,
                            c.precio_unitario,
                            c.costo_unitario,
                            c.metodo_pago,
                            c.usuario,
                        )
                        for c in lista
                    ],
                )

    def decisiones(self) -> list[Decision]:
        filas = consultar(
            """
            SELECT id, fecha, hora, tipo, platillo_id, detalle, usuario
            FROM decisiones
            ORDER BY id DESC
            """
        )
        return [_decision(f) for f in filas]

    def agregar_decision(self, decision: Decision) -> Decision:
        if decision.id > 0:
            ejecutar(
                """
                INSERT INTO decisiones (id, fecha, hora, tipo, platillo_id, detalle, usuario)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    decision.id,
                    decision.fecha,
                    decision.hora,
                    decision.tipo,
                    decision.platillo_id,
                    decision.detalle,
                    decision.usuario,
                ),
            )
            return decision
        cur = ejecutar(
            """
            INSERT INTO decisiones (fecha, hora, tipo, platillo_id, detalle, usuario)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                decision.fecha,
                decision.hora,
                decision.tipo,
                decision.platillo_id,
                decision.detalle,
                decision.usuario,
            ),
        )
        decision.id = int(cur.lastrowid)
        return decision

    def usuarios(self) -> list[Usuario]:
        filas = consultar("SELECT usuario, password_hash, rol, nombre FROM usuarios ORDER BY usuario")
        return [_usuario(f) for f in filas]

    def usuario_por_nombre(self, usuario: str) -> Usuario | None:
        clave = usuario.strip().lower()
        fila = consultar_uno(
            "SELECT usuario, password_hash, rol, nombre FROM usuarios WHERE lower(usuario) = ?",
            (clave,),
        )
        return _usuario(fila) if fila else None

    def guardar_usuarios(self, lista: list[Usuario]) -> None:
        with transaccion() as con:
            con.executemany(
                """
                INSERT INTO usuarios (usuario, password_hash, rol, nombre)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(usuario) DO UPDATE SET
                    password_hash = excluded.password_hash,
                    rol = excluded.rol,
                    nombre = excluded.nombre
                """,
                [(u.usuario, u.password_hash, u.rol, u.nombre) for u in lista],
            )

    def actualizar_usuario(self, usuario: Usuario) -> None:
        ejecutar(
            """
            UPDATE usuarios
            SET password_hash = ?, rol = ?, nombre = ?
            WHERE lower(usuario) = ?
            """,
            (usuario.password_hash, usuario.rol, usuario.nombre, usuario.usuario.lower()),
        )
