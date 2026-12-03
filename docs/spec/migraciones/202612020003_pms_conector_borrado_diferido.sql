-- ¤pms-conector
-- T-479: borrado diferido de nombre y contacto hasta 30 días después del check-out.
-- © 2026 Juan Carlos Proaño. Todos los derechos reservados.

ALTER TABLE pms.reservas_ref ADD COLUMN IF NOT EXISTS borrado_solicitado_en date;
ALTER TABLE pms.reservas_ref ADD COLUMN IF NOT EXISTS borrado_numero_hash text;
