# Changelog

## [2.0.1] - 2026-12-08

Corrección a partir de la retroalimentación.

### Corregido
- Jenkins advertía que el secreto `POSTGRES_CREDS_PSW` se pasaba con interpolación de Groovy. El `Jenkinsfile` ya solo declara la credencial, y `ci.sh` toma `POSTGRES_CREDS_USR` y `POSTGRES_CREDS_PSW` desde el shell.

### Eliminado
- Insignia de estado de CircleCI en el README.

## [2.0.0] - 2026-12-07

Entrega 3: integración continua en la nube y publicación de imágenes.

### Añadido
- CI en GitHub Actions (`.github/workflows/ci.yml`): construye las dos imágenes, levanta los contenedores y ejecuta las pruebas de humo en cada push y en cada pull request.
- CI en CircleCI (`.circleci/config.yml`) con el mismo flujo; en los push a `main` publica `notas-api` y `notas-db` en Docker Hub con la etiqueta del número de pipeline y con `latest`.
- `ci.sh`: pasos de CI compartidos (`build`, `test`, `publish`, `logs`, `clean`) que usan Jenkins, GitHub Actions y CircleCI.
- Imagen propia de la base de datos `notas-db` (`db/Dockerfile`) que incluye el esquema (`db/init.sql`).
- Etiquetado de las dos imágenes con `IMAGE_TAG` (número de build en Jenkins, de ejecución en GitHub Actions y de pipeline en CircleCI).
- `.gitattributes` para que los scripts `.sh` siempre tengan finales de línea LF.
- Pruebas de humo nuevas: formato de `created_at`, título `null` y cuerpo JSON que no es un objeto.
- Insignias de estado de GitHub Actions y CircleCI en el README.
- Este `CHANGELOG.md`.

### Cambiado
- **Incompatible:** la API ya no crea la tabla `notes` al arrancar; el esquema lo crea la imagen `notas-db` la primera vez que el volumen está vacío. Para actualizar desde 1.x hay que ejecutar `docker compose down -v` (se borran las notas guardadas).
- **Incompatible:** `created_at` pasa de `TIMESTAMP` a `TIMESTAMPTZ` y la API lo devuelve en ISO 8601 con zona horaria (antes `AAAA-MM-DD HH:MM:SS` sin zona).
- El Dockerfile de la API se movió a `app/`, de modo que el contexto de build es solo el código de la aplicación.
- El `Jenkinsfile` usa `ci.sh` y etiqueta las dos imágenes con el número de build.
- El healthcheck de PostgreSQL usa TCP (`pg_isready -h 127.0.0.1`) para no dar la base por lista mientras se ejecuta el script de inicialización.
- El acceso a la base de datos se centralizó en una sola función (`run`).

### Corregido
- `POST /notes` guardaba el texto "None" cuando `title` o `content` eran `null`; ahora un título `null` devuelve 400 y un contenido `null` se guarda vacío.
- `POST /notes` con un cuerpo JSON que no es un objeto (por ejemplo una lista) provocaba un error 500; ahora devuelve 400.
- Los errores de la base de datos en `/notes` devolvían una página HTML; ahora devuelven JSON con código 503.
- No había límite de tamaño para el contenido: ahora el máximo es 10.000 caracteres y el cuerpo de la petición 64 KB.
- Las fechas se mostraban en UTC (5 horas adelantadas en Colombia); ahora se muestran en la hora local del navegador.
- Las pruebas de humo ya no se detienen con un error si la API responde algo que no es JSON; marcan la prueba como fallida y continúan.

## [1.1.0] - 2026-11-22

Entrega 2: integración continua con Jenkins.

### Añadido
- Pipeline de Jenkins (`Jenkinsfile`) con las etapas Checkout, Build y Test, y un bloque `post` que muestra los logs si falla y limpia contenedores y volúmenes.
- Disparo automático del pipeline con Poll SCM (revisa el repositorio cada 2 minutos).
- Jenkins en Docker (`jenkins/`): imagen con cliente de Docker, plugins (`plugins.txt`) y configuración como código (`casc.yaml`) con el usuario administrador y la credencial `postgres-credentials` leídos de variables de entorno.
- Pruebas de humo (`tests/smoke_test.py`) que se ejecutan dentro del contenedor `api`.

### Eliminado
- El flujo de GitHub Actions de la versión 1.0.0, reemplazado por Jenkins.

## [1.0.0] - 2026-11-10

Entrega 1: aplicación en dos contenedores.

### Añadido
- API en Flask con las rutas `GET /`, `POST /notes`, `GET /notes`, `DELETE /notes/<id>` y `GET /health`.
- Página web para crear, listar y eliminar notas (`index.html`, `static/`).
- `docker-compose.yml` con la API y PostgreSQL 16.4, red propia, volumen persistente y healthchecks; la API espera a que la base esté lista.
- Credenciales en `.env` (plantilla `.env.example`).
- Flujo de GitHub Actions e insignia de estado en el README.

### Cambiado
- Título de la página: "Mis notas" pasa a "Notas".

[2.0.1]: https://github.com/nidavdev/notas-api/compare/v2.0.0...v2.0.1
[2.0.0]: https://github.com/nidavdev/notas-api/compare/v1.1.0...v2.0.0
[1.1.0]: https://github.com/nidavdev/notas-api/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/nidavdev/notas-api/releases/tag/v1.0.0
