-- ¤pms-conector
-- T-470: enlace local entre la reserva y el remitente, para los plazos de ADR-0025. Admite vacío.
-- © 2026 Juan Carlos Proaño. Todos los derechos reservados.

ALTER TABLE pms.reservas_ref ADD COLUMN IF NOT EXISTS remitente_token text;
