-- ¤arm-jarvis
-- T-480: ventas cuya identidad se conserva por el plazo tributario.
-- © 2026 Juan Carlos Proaño. Todos los derechos reservados.

ALTER TABLE arm.ventas ADD COLUMN IF NOT EXISTS borrado_solicitado_en date;
