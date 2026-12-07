-- ¤canal-whatsapp
-- T-534: estado «incierto» para un envío que Meta pudo recibir sin confirmarlo (corte no reintentable de T-440).
-- © 2026 Juan Carlos Proaño. Todos los derechos reservados.

ALTER TABLE canal.mensajes_meta DROP CONSTRAINT IF EXISTS mensajes_meta_estado_check;
ALTER TABLE canal.mensajes_meta ADD CONSTRAINT mensajes_meta_estado_check
  CHECK (estado IN ('recibido','sent','delivered','read','failed','incierto'));
