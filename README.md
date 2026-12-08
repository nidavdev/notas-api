# API de Notas
[![CI](https://github.com/nidavdev/notas-api/actions/workflows/ci.yml/badge.svg)](https://github.com/nidavdev/notas-api/actions/workflows/ci.yml)
[![CircleCI](https://dl.circleci.com/status-badge/img/gh/nidavdev/notas-api/tree/main.svg?style=svg)](https://dl.circleci.com/status-badge/redirect/gh/nidavdev/notas-api/tree/main)

Aplicación web para guardar notas de texto. Usa dos contenedores de Docker: la API (Flask, Python), que muestra la página y atiende las peticiones, y la base de datos (PostgreSQL), donde se guardan las notas. Cada contenedor tiene su propio Dockerfile: la imagen de la base de datos incluye el esquema (`db/init.sql`).

## Requisitos
Docker Desktop (en Linux, Docker Engine con Compose v2) y un navegador.

## Ejecutar
Abrir Docker Desktop y esperar a que esté en ejecución. Luego, desde la carpeta del proyecto, crear el archivo `.env` a partir de la plantilla:

```bash
cp .env.example .env
```

En PowerShell: `Copy-Item .env.example .env`

Abre `.env` y cambia `POSTGRES_PASSWORD` por una contraseña propia. Después se deben levantar los contenedores:

```bash
docker compose up --build
```

Cuando `docker compose ps` muestre `api` y `db` como `healthy`, abrir http://localhost:5000 en el navegador.

## Probar
Con la aplicación abierta, comprobar lo siguiente:

- Bajo el título aparece en verde "Conectado a la base de datos (db)".
- Al escribir un título y un contenido y pulsar "Guardar nota", aparece "Nota guardada." y la nota en la lista.
- Al pulsar "Guardar nota" con el título vacío, aparece un aviso pidiendo el título.
- Al pulsar "Eliminar" en una nota, desaparece de la lista.
- Después de ejecutar `docker compose down` y luego `docker compose up`, las notas siguen ahí porque se guardan en un volumen.

Para comprobar que la API encuentra la base de datos por el nombre del servicio (`db`) y no por `localhost` ni una IP:

```bash
docker compose exec api python -c "import socket; print(socket.gethostbyname('db'))"
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT * FROM notes;"'
```

El primer comando muestra la dirección interna que Docker asigna a `db`. El segundo muestra las mismas notas que fueron guardadas desde la página.

## Detener
```bash
docker compose down
```
Apaga los contenedores y conserva las notas. Para borrarlas usar `docker compose down -v`.

## Configuración
Las variables están en `.env`: `POSTGRES_USER`, `POSTGRES_PASSWORD` y `POSTGRES_DB` definen las credenciales de la base de datos, y `API_PORT` es el puerto del computador donde se abre la aplicación (por defecto 5000).

Si se cambian las credenciales después de haber levantado la aplicación una vez, ejecuta `docker compose down -v` antes de volver a levantarla, porque la base de datos conserva los valores anteriores en el volumen.

## Problemas frecuentes
- Si aparece `Falta POSTGRES_PASSWORD en el archivo .env`, falta crear el `.env` con `cp .env.example .env`.
- Si aparece `Cannot connect to the Docker daemon`, Docker Desktop no está abierto.
- Si aparece `port is already allocated`, el puerto 5000 está ocupado. Cambiar `API_PORT=5001` en `.env` y abrir http://localhost:5001.
- Si la página no carga justo después de `up`, espera unos segundos: la API espera a que la base de datos esté lista.
- Si aparece `relation "notes" does not exist`, o las fechas se ven mal, el volumen es de una versión anterior (1.x): ejecutar `docker compose down -v` y volver a levantar. Ver `CHANGELOG.md`, versión 2.0.0.
- Si el indicador sale en rojo, revisa `docker compose logs db`. Si cambiaste credenciales, aplica `docker compose down -v`.

Comandos útiles: `docker compose ps` muestra el estado, `docker compose logs -f api` sigue los logs de la API y `docker compose up -d --build` levanta todo en segundo plano.

## Estructura

```
app/
  Dockerfile -> imagen de la API
  app.py -> API y conexión a PostgreSQL
  index.html -> página web
  requirements.txt -> dependencias
  static/ -> style.css y script.js
db/
  Dockerfile -> imagen propia de PostgreSQL con el esquema
  init.sql -> tabla notes, se ejecuta al crear la base por primera vez
.github/workflows/ci.yml -> CI en GitHub Actions (build y pruebas en cada push a cualquier rama y en cada pull request)
.circleci/config.yml -> CI en CircleCI (mismo flujo, y publica las imágenes en Docker Hub desde main)
CHANGELOG.md -> historial de versiones (versionado semántico)
ci.sh -> pasos de CI compartidos (build, test, publish, logs, clean), los usan Jenkins, GitHub Actions y CircleCI
Jenkinsfile -> pipeline de Jenkins (Checkout, Build, Test y post)
tests/
  smoke_test.py -> pruebas de la API, se ejecutan dentro del contenedor api
jenkins/ -> Jenkins en Docker (Dockerfile, plugins.txt, casc.yaml, docker-compose.yml)
docker-compose.yml
.env.example -> plantilla de variables
.env -> credenciales del usuario
```

Rutas de la API: `GET /` (página), `POST /notes` (guardar; `title` es obligatorio, máximo 100 caracteres, y `content` máximo 10.000), `GET /notes` (listar), `DELETE /notes/<id>` (eliminar) y `GET /health` (estado de la API y la base de datos). Las fechas (`created_at`) se devuelven en ISO 8601 con zona horaria y la página las muestra en la hora local del navegador. Los errores siempre se devuelven en JSON (`{"error": "..."}`).

## Integración continua con Jenkins
El proyecto incluye un `Jenkinsfile` con las etapas **Checkout**, **Build** (construye las dos imágenes, `notas-api` y `notas-db`, y las etiqueta con el número de build de Jenkins) y **Test** (levanta los contenedores y ejecuta `tests/smoke_test.py`). Los comandos de cada etapa están en `ci.sh`, así que Jenkins y GitHub Actions ejecutan exactamente lo mismo. Un bloque `post` muestra los logs si algo falla y limpia los contenedores y volúmenes. El pipeline se dispara solo con cada push (Poll SCM, Jenkins revisa el repositorio cada ~2 minutos).

## Imágenes y etiquetas
`docker compose build` genera dos imágenes propias: `notas-api` (desde `app/Dockerfile`) y `notas-db` (desde `db/Dockerfile`). La etiqueta sale de la variable `IMAGE_TAG`: en Jenkins es el número de build (`notas-api:12`, `notas-db:12`), en GitHub Actions el número de ejecución, y en local, si no se define, `latest`. Para verlas: `docker image ls "notas-*"`.

El esquema de la base de datos se crea con `db/init.sql`, que PostgreSQL ejecuta solo cuando el volumen está vacío. Si existe un volumen de una versión anterior sin la tabla `notes`, ejecutar `docker compose down -v` para recrear la base desde la imagen.

## Integración continua en la nube (GitHub Actions)
El flujo `.github/workflows/ci.yml` se ejecuta en cada push (a cualquier rama) y en cada pull request: construye las dos imágenes, levanta los contenedores y ejecuta `tests/smoke_test.py` (mediante `sh ci.sh build` y `sh ci.sh test`). El historial y los logs están en la pestaña **Actions** del repositorio.

## Segundo CI en la nube (CircleCI) y publicación en Docker Hub
`.circleci/config.yml` repite el flujo de GitHub Actions en CircleCI (`sh ci.sh build` y `sh ci.sh test`) y se ejecuta en cada push y en cada pull request. Cuando el push es a `main` y todo salió bien, también publica las dos imágenes en Docker Hub (`sh ci.sh publish`): `TU_USUARIO/notas-api` y `TU_USUARIO/notas-db`, cada una con la etiqueta del número de pipeline y con `latest`.
