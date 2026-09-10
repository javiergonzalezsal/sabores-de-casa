# Carpeta `datos/`

Aquí vive el estado local del restaurante. **No se versiona** en Git: cada clonación crea sus propios archivos al arrancar.

| Archivo | Qué es | Cómo se crea |
|---------|--------|----------------|
| `sabores_casa.db` | Base SQLite (usuarios, menú, comandas, decisiones) | Al iniciar la app o con `python -m persistencia.seed` |
| `secreto_sesion.txt` | Clave de la cookie de sesión | Se genera sola la primera vez (`secrets.token_hex`) |
| `*.csv` | Respaldo opcional para importar **una sola vez** si las tablas están vacías | No hace falta para usar el sistema |

El menú de ejemplo, las comandas de demostración y los usuarios `gerente` / `caja` salen de `persistencia/seed.py`. No hay datos personales ni un servidor de base de datos.

Si borras `sabores_casa.db` y vuelves a abrir el sistema, se recrea con datos de demostración.
