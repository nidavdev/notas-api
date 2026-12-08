-- Esquema de la aplicación de notas.
-- Se ejecuta automáticamente al crear la base de datos por primera vez
-- (cuando el volumen pgdata está vacío).
-- created_at es TIMESTAMPTZ: guarda el instante exacto y la API lo devuelve con zona horaria.
CREATE TABLE IF NOT EXISTS notes (
    id         SERIAL PRIMARY KEY,
    title      VARCHAR(100) NOT NULL,
    content    TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
