#!/bin/sh
# Pasos de CI compartidos por Jenkins y GitHub Actions (también sirven en local):
#   sh ci.sh build   construye las imágenes notas-api y notas-db con la etiqueta IMAGE_TAG
#   sh ci.sh test    levanta los contenedores y ejecuta las pruebas de humo
#   sh ci.sh publish sube las dos imágenes a Docker Hub (etiqueta IMAGE_TAG y latest)
#   sh ci.sh logs    muestra los logs de los contenedores
#   sh ci.sh clean   apaga los contenedores y borra los volúmenes
# Requiere las variables POSTGRES_USER, POSTGRES_PASSWORD y POSTGRES_DB (en el entorno o en .env).
# En Jenkins, POSTGRES_USER y POSTGRES_PASSWORD se toman de la credencial (POSTGRES_CREDS_USR/_PSW).
# publish además requiere DOCKERHUB_USERNAME y DOCKERHUB_TOKEN (token de acceso, nunca la contraseña).
set -eu

IMAGE_TAG="${IMAGE_TAG:-latest}"
export IMAGE_TAG

# En Jenkins la credencial llega como POSTGRES_CREDS_USR / POSTGRES_CREDS_PSW.
# Solo se usan si POSTGRES_USER / POSTGRES_PASSWORD no vienen definidas
# (GitHub Actions y CircleCI las definen; en local las lee Compose desde .env).
if [ -z "${POSTGRES_USER:-}" ] && [ -n "${POSTGRES_CREDS_USR:-}" ]; then
  export POSTGRES_USER="$POSTGRES_CREDS_USR"
fi
if [ -z "${POSTGRES_PASSWORD:-}" ] && [ -n "${POSTGRES_CREDS_PSW:-}" ]; then
  export POSTGRES_PASSWORD="$POSTGRES_CREDS_PSW"
fi

case "${1:-}" in
  build)
    docker compose build --pull api db
    # Falla si alguna de las dos etiquetas no existe
    docker image inspect "notas-api:${IMAGE_TAG}" "notas-db:${IMAGE_TAG}" > /dev/null
    docker image ls --filter "reference=notas-*:${IMAGE_TAG}"
    ;;
  test)
    docker compose up -d --wait --wait-timeout 120
    docker compose ps
    docker compose exec -T api python - < tests/smoke_test.py
    ;;
  publish)
    : "${DOCKERHUB_USERNAME:?Falta DOCKERHUB_USERNAME}"
    : "${DOCKERHUB_TOKEN:?Falta DOCKERHUB_TOKEN}"
    echo "${DOCKERHUB_TOKEN}" | docker login -u "${DOCKERHUB_USERNAME}" --password-stdin
    for img in notas-api notas-db; do
      docker tag "${img}:${IMAGE_TAG}" "${DOCKERHUB_USERNAME}/${img}:${IMAGE_TAG}"
      docker tag "${img}:${IMAGE_TAG}" "${DOCKERHUB_USERNAME}/${img}:latest"
      docker push "${DOCKERHUB_USERNAME}/${img}:${IMAGE_TAG}"
      docker push "${DOCKERHUB_USERNAME}/${img}:latest"
    done
    docker logout
    ;;
  logs)
    docker compose logs --no-color || true
    ;;
  clean)
    docker compose down -v --remove-orphans || true
    ;;
  *)
    echo "Uso: sh ci.sh {build|test|publish|logs|clean}" >&2
    exit 2
    ;;
esac
