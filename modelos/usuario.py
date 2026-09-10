from __future__ import annotations

from dataclasses import dataclass


ROLES = ("gerente", "caja")


@dataclass
class Usuario:
    usuario: str
    password_hash: str
    rol: str
    nombre: str

    def a_fila(self) -> dict:
        return {
            "usuario": self.usuario,
            "password_hash": self.password_hash,
            "rol": self.rol,
            "nombre": self.nombre,
        }

    @classmethod
    def desde_fila(cls, fila: dict) -> "Usuario":
        return cls(
            usuario=fila["usuario"].strip(),
            password_hash=fila["password_hash"].strip(),
            rol=fila["rol"].strip(),
            nombre=fila["nombre"].strip(),
        )
