from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Comanda:
    id: int
    fecha: str
    hora: str
    platillo_id: int
    nombre_platillo: str
    cantidad: int
    precio_unitario: float
    costo_unitario: float
    metodo_pago: str
    usuario: str

    @property
    def venta(self) -> float:
        return self.cantidad * self.precio_unitario

    @property
    def costo_total(self) -> float:
        return self.cantidad * self.costo_unitario

    @property
    def ganancia(self) -> float:
        return self.venta - self.costo_total

    def a_fila(self) -> dict:
        return {
            "id": str(self.id),
            "fecha": self.fecha,
            "hora": self.hora,
            "platillo_id": str(self.platillo_id),
            "nombre_platillo": self.nombre_platillo,
            "cantidad": str(self.cantidad),
            "precio_unitario": f"{self.precio_unitario:.2f}",
            "costo_unitario": f"{self.costo_unitario:.2f}",
            "metodo_pago": self.metodo_pago,
            "usuario": self.usuario,
        }

    @classmethod
    def desde_fila(cls, fila: dict) -> "Comanda":
        return cls(
            id=int(fila["id"]),
            fecha=fila["fecha"].strip(),
            hora=fila["hora"].strip()[:5],
            platillo_id=int(fila["platillo_id"]),
            nombre_platillo=fila["nombre_platillo"].strip(),
            cantidad=int(fila["cantidad"]),
            precio_unitario=float(fila["precio_unitario"]),
            costo_unitario=float(fila["costo_unitario"]),
            metodo_pago=fila["metodo_pago"].strip(),
            usuario=fila.get("usuario", "").strip(),
        )
