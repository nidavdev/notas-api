"""Pruebas de humo de la API de notas.

Se ejecutan DENTRO del contenedor `api`:
    docker compose exec -T api python - < tests/smoke_test.py
Solo usa la librería estándar, así que no necesita dependencias extra.
"""
import json
import sys
import urllib.error
import urllib.request

BASE = "http://localhost:5000"
resultados = []


def llamar(metodo, ruta, cuerpo=None):
    """Devuelve (código, cuerpo). Si la respuesta no es JSON, el cuerpo es {} y no se cae el script."""
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(
        BASE + ruta, data=datos, method=metodo,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            codigo, raw = r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        codigo, raw = e.code, e.read().decode()
    except urllib.error.URLError as e:
        print(f"No se pudo conectar con la API: {e.reason}", flush=True)
        return 0, {}
    try:
        return codigo, (json.loads(raw) if raw else {})
    except json.JSONDecodeError:
        return codigo, {}


def comprobar(nombre, condicion):
    resultados.append(bool(condicion))
    print(("OK   " if condicion else "FALLA"), nombre, flush=True)


# 1. La API ve la base de datos por el nombre del servicio "db"
estado, cuerpo = llamar("GET", "/health")
comprobar("GET /health responde 200 y apunta a 'db'",
          estado == 200 and isinstance(cuerpo, dict) and cuerpo.get("database") == "db")

# 2. Crear una nota
estado, nota = llamar("POST", "/notes", {"title": "nota de CI", "content": "prueba de humo"})
nota = nota if isinstance(nota, dict) else {}
comprobar("POST /notes crea la nota (201)", estado == 201 and nota.get("title") == "nota de CI")
nota_id = nota.get("id")

# 3. La fecha llega en ISO 8601 con zona horaria
fecha = str(nota.get("created_at", ""))
comprobar("created_at viene en ISO 8601 con zona horaria",
          "T" in fecha and (fecha.endswith("Z") or fecha[-6:-5] in "+-"))

# 4. Leerla de vuelta (API -> PostgreSQL)
estado, lista = llamar("GET", "/notes")
comprobar("GET /notes devuelve la nota guardada",
          estado == 200 and isinstance(lista, list) and any(n.get("id") == nota_id for n in lista))

# 5. Validaciones de entrada
estado, _ = llamar("POST", "/notes", {"title": "   ", "content": "x"})
comprobar("POST /notes con título vacío devuelve 400", estado == 400)
estado, _ = llamar("POST", "/notes", {"title": None})
comprobar("POST /notes con título null devuelve 400", estado == 400)
estado, _ = llamar("POST", "/notes", ["no", "es", "un", "objeto"])
comprobar("POST /notes con JSON que no es objeto devuelve 400", estado == 400)

# 6. Eliminar y comprobar que ya no existe
if nota_id is not None:
    estado, _ = llamar("DELETE", f"/notes/{nota_id}")
    comprobar("DELETE /notes/<id> elimina la nota (204)", estado == 204)
    estado, _ = llamar("DELETE", f"/notes/{nota_id}")
    comprobar("DELETE repetido devuelve 404", estado == 404)
else:
    comprobar("DELETE /notes/<id> (no se pudo probar: la nota no se creó)", False)

fallidas = resultados.count(False)
print(f"\n{len(resultados) - fallidas}/{len(resultados)} pruebas correctas", flush=True)
sys.exit(1 if fallidas else 0)
