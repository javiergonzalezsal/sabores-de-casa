#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if command -v python3.12 >/dev/null 2>&1; then
  PY=python3.12
elif command -v python3 >/dev/null 2>&1; then
  PY=python3
else
  echo "No se encontró Python 3.12."
  exit 1
fi

if [ ! -x ".venv/bin/python" ]; then
  echo "Creando entorno local..."
  "$PY" -m venv .venv
  echo "Instalando dependencias..."
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt
fi

echo "Sabores de Casa  ·  http://127.0.0.1:8000"
URL="http://127.0.0.1:8000"
if command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$URL" >/dev/null 2>&1 || true
elif command -v open >/dev/null 2>&1; then
  open "$URL" || true
fi

exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
