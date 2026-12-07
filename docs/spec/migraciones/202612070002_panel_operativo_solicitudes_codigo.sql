-- ¤panel-operativo
-- T-545: solicitudes de código de acceso, para el límite de frecuencia por correo y por IP (solo claves HMAC).
-- © 2026 Juan Carlos Proaño. Todos los derechos reservados.

CREATE TABLE IF NOT EXISTS panel.solicitudes_codigo (
  solicitud_id  text PRIMARY KEY DEFAULT gen_random_uuid()::text,
  tipo          text NOT NULL CHECK (tipo IN ('correo','ip')),
  clave_hash    text NOT NULL,
  creado_en     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS solicitudes_codigo_clave_idx ON panel.solicitudes_codigo (tipo, clave_hash, creado_en);
