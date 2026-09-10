from __future__ import annotations

import csv
import threading
from pathlib import Path


class CsvStore:
    """Almacén CSV con escritura atómica y candado en proceso."""

    def __init__(self, ruta: Path, campos: list[str], crear_si_falta: bool = True) -> None:
        self.ruta = Path(ruta)
        self.campos = campos
        self._lock = threading.Lock()
        if crear_si_falta:
            self.ruta.parent.mkdir(parents=True, exist_ok=True)
            if not self.ruta.exists():
                self._escribir_filas([])

    def leer(self) -> list[dict]:
        with self._lock:
            return self._leer_sin_candado()

    def reescribir(self, filas: list[dict]) -> None:
        with self._lock:
            self._escribir_filas(filas)

    def agregar(self, fila: dict) -> None:
        with self._lock:
            filas = self._leer_sin_candado()
            filas.append(self._normalizar(fila))
            self._escribir_filas(filas)

    def siguiente_id(self) -> int:
        with self._lock:
            filas = self._leer_sin_candado()
            if not filas:
                return 1
            return max(int(f["id"]) for f in filas if f.get("id")) + 1

    def _leer_sin_candado(self) -> list[dict]:
        if not self.ruta.exists() or self.ruta.stat().st_size == 0:
            return []
        with self.ruta.open("r", encoding="utf-8-sig", newline="") as fh:
            lector = csv.DictReader(fh)
            return [self._normalizar(fila) for fila in lector if any(fila.values())]

    def _escribir_filas(self, filas: list[dict]) -> None:
        tmp = self.ruta.with_suffix(self.ruta.suffix + ".tmp")
        with tmp.open("w", encoding="utf-8-sig", newline="") as fh:
            escritor = csv.DictWriter(fh, fieldnames=self.campos, extrasaction="ignore")
            escritor.writeheader()
            for fila in filas:
                escritor.writerow(self._normalizar(fila))
        tmp.replace(self.ruta)

    def _normalizar(self, fila: dict) -> dict:
        return {campo: "" if fila.get(campo) is None else str(fila.get(campo, "")) for campo in self.campos}
