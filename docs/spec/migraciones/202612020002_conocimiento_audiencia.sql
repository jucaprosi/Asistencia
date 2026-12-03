-- ¤conocimiento-rag
-- T-445: audiencia del documento. Lo que no declare audiencia queda interno (falla cerrada).
-- © 2026 Juan Carlos Proaño. Todos los derechos reservados.

ALTER TABLE conocimiento.documentos ADD COLUMN IF NOT EXISTS audiencia text NOT NULL DEFAULT 'interno';
