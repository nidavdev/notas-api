import os
import sys

import psycopg2
from flask import Flask, jsonify, request, send_from_directory

app = Flask(__name__, static_folder="static", static_url_path="/static")

# Tamaño máximo del cuerpo de una petición (64 KB); Flask responde 413 si se pasa
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024

MAX_TITLE = 100
MAX_CONTENT = 10_000

# Variables obligatorias: si falta alguna, se termina con un mensaje claro
_faltantes = [v for v in ("POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD") if v not in os.environ]
if _faltantes:
    sys.exit(f"Faltan variables de entorno: {', '.join(_faltantes)} (revisa el archivo .env)")

# La conexión usa el nombre de servicio de Docker Compose ("db")
# Usuario, contraseña y nombre de la base vienen de variables de entorno (archivo .env)
# El esquema (tabla notes) lo crea la imagen de db con db/init.sql
DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "db"),
    "port": int(os.environ.get("DB_PORT", "5432")),
    "dbname": os.environ["POSTGRES_DB"],
    "user": os.environ["POSTGRES_USER"],
    "password": os.environ["POSTGRES_PASSWORD"],
    "connect_timeout": 5,
}


def run(sql, params=(), fetch=None):
    """Ejecuta una consulta, confirma la transacción y cierra la conexión.

    fetch="all" devuelve todas las filas, fetch="one" la primera y
    fetch=None devuelve la cantidad de filas afectadas.
    """
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        with conn, conn.cursor() as cur:
            cur.execute(sql, params)
            if fetch == "all":
                return cur.fetchall()
            if fetch == "one":
                return cur.fetchone()
            return cur.rowcount
    finally:
        conn.close()


# Errores siempre en JSON (antes un fallo de la base devolvía la página HTML de error 500)
@app.errorhandler(psycopg2.Error)
def db_error(e):
    app.logger.error("Error de base de datos: %s", e)
    return jsonify(error="No hay conexión con la base de datos."), 503


@app.errorhandler(413)
def too_large(e):
    return jsonify(error="La petición es demasiado grande."), 413


@app.get("/")
def index():
    return send_from_directory(app.root_path, "index.html")


@app.get("/health")
def health():
    try:
        run("SELECT 1")
        return jsonify(status="ok", database=DB_CONFIG["host"])
    except psycopg2.Error:
        return jsonify(status="error"), 503


@app.post("/notes")
def create_note():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="El cuerpo debe ser un objeto JSON."), 400

    # null o ausente cuentan como vacío (antes null se guardaba como el texto "None")
    title = data.get("title") or ""
    content = data.get("content") or ""
    if not isinstance(title, str) or not isinstance(content, str):
        return jsonify(error="El título y el contenido deben ser texto."), 400

    title, content = title.strip(), content.strip()
    if not title:
        return jsonify(error="El título es obligatorio."), 400
    if len(title) > MAX_TITLE:
        return jsonify(error=f"El título no puede pasar de {MAX_TITLE} caracteres."), 400
    if len(content) > MAX_CONTENT:
        return jsonify(error=f"El contenido no puede pasar de {MAX_CONTENT} caracteres."), 400

    row = run(
        "INSERT INTO notes (title, content) VALUES (%s, %s) "
        "RETURNING id, title, content, created_at",
        (title, content),
        fetch="one",
    )
    return jsonify(_to_dict(row)), 201


@app.get("/notes")
def list_notes():
    rows = run("SELECT id, title, content, created_at FROM notes ORDER BY id DESC", fetch="all")
    return jsonify([_to_dict(r) for r in rows])


@app.delete("/notes/<int:note_id>")
def delete_note(note_id):
    deleted = run("DELETE FROM notes WHERE id = %s", (note_id,))
    if deleted == 0:
        return jsonify(error="La nota no existe."), 404
    return "", 204


def _to_dict(row):
    return {
        "id": row[0],
        "title": row[1],
        "content": row[2],
        # ISO 8601 con zona horaria (ej. 2026-12-07T20:15:30+00:00); el navegador la pasa a hora local
        "created_at": row[3].isoformat(timespec="seconds"),
    }
