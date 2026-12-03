-- ¤seguridad-canal
-- T-514: testigo de ID_USUARIO_KEY, una sola fila. La aplicación no la modifica ni la borra.
-- © 2026 Juan Carlos Proaño. Todos los derechos reservados.

CREATE TABLE IF NOT EXISTS seguridad.testigo_clave (
  id         integer PRIMARY KEY CHECK (id = 1),
  valor      text NOT NULL,
  creado_en  timestamptz NOT NULL DEFAULT now()
);
GRANT SELECT, INSERT ON seguridad.testigo_clave TO app_glamping;
