from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
STATIC = RAIZ / "static"
TEMPLATES = RAIZ / "templates"

BASE_DATOS = DATOS / "sabores_casa.db"
PLATILLOS_CSV = DATOS / "platillos.csv"
COMANDAS_CSV = DATOS / "comandas.csv"
DECISIONES_CSV = DATOS / "decisiones.csv"
USUARIOS_CSV = DATOS / "usuarios.csv"
SECRETO_SESION = DATOS / "secreto_sesion.txt"

CAMPOS_PLATILLOS = ["id", "nombre", "categoria", "precio_venta", "costo", "activo"]
CAMPOS_COMANDAS = [
    "id",
    "fecha",
    "hora",
    "platillo_id",
    "nombre_platillo",
    "cantidad",
    "precio_unitario",
    "costo_unitario",
    "metodo_pago",
    "usuario",
]
CAMPOS_DECISIONES = ["id", "fecha", "hora", "tipo", "platillo_id", "detalle", "usuario"]
CAMPOS_USUARIOS = ["usuario", "password_hash", "rol", "nombre"]
