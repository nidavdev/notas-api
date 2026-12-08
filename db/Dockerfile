# Imagen propia de la base de datos: PostgreSQL oficial (versión fija) + el esquema de la aplicación
FROM postgres:16.4-alpine

# Todo script .sql en esta carpeta se ejecuta UNA vez, la primera vez que el volumen está vacío
COPY init.sql /docker-entrypoint-initdb.d/01-schema.sql
