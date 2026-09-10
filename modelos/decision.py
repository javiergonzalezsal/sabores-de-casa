from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Decision:
    id: int
    fecha: str
    hora: str
    tipo: str
    platillo_id: int
    detalle: str
    usuario: str

    def a_fila(self) -> dict:
        return {
            "id": str(self.id),
            "fecha": self.fecha,
            "hora": self.hora,
            "tipo": self.tipo,
            "platillo_id": str(self.platillo_id),
            "detalle": self.detalle,
            "usuario": self.usuario,
        }

    @classmethod
    def desde_fila(cls, fila: dict) -> "Decision":
        return cls(
            id=int(fila["id"]),
            fecha=fila["fecha"].strip(),
            hora=fila["hora"].strip()[:5],
            tipo=fila["tipo"].strip(),
            platillo_id=int(fila["platillo_id"]),
            detalle=fila["detalle"].strip(),
            usuario=fila["usuario"].strip(),
        )
