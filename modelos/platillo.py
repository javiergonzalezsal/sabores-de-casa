from __future__ import annotations

from dataclasses import dataclass

# Mismos nombres que los botones de Comanda. No agregar otras.
CATEGORIAS = ("Desayuno", "Guisado", "Caldo", "Antojito", "Bebida", "Postre")


def normalizar_nombre(nombre: str) -> str:
    return " ".join((nombre or "").strip().split())


def clave_nombre(nombre: str) -> str:
    return normalizar_nombre(nombre).casefold()


@dataclass
class Platillo:
    id: int
    nombre: str
    categoria: str
    precio_venta: float
    costo: float
    activo: bool

    @property
    def ganancia_unitaria(self) -> float:
        return self.precio_venta - self.costo

    @property
    def margen(self) -> float:
        if self.precio_venta <= 0:
            return 0.0
        return (self.precio_venta - self.costo) / self.precio_venta * 100.0

    def a_fila(self) -> dict:
        return {
            "id": str(self.id),
            "nombre": self.nombre,
            "categoria": self.categoria,
            "precio_venta": f"{self.precio_venta:.2f}",
            "costo": f"{self.costo:.2f}",
            "activo": "1" if self.activo else "0",
        }

    @classmethod
    def desde_fila(cls, fila: dict) -> "Platillo":
        return cls(
            id=int(fila["id"]),
            nombre=fila["nombre"].strip(),
            categoria=fila["categoria"].strip(),
            precio_venta=float(fila["precio_venta"]),
            costo=float(fila["costo"]),
            activo=str(fila["activo"]).strip() in {"1", "si", "sí", "true", "True"},
        )
