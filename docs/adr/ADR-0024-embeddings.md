# ADR-0024 — Modelo de embeddings del conocimiento
`¤conocimiento-rag`

| Campo | Valor |
| :--- | :--- |
| Estado | **Propuesto** `[DECISIÓN PENDIENTE]` |
| Fecha | 2026-12-02 |
| Decisores | Propietario |
| Fuente | Auditoría del CTO, hueco B11 |
| Bloquea | T-445 |

## Contexto
`features/conocimiento/embeddings_internal.py` genera un vector por hash de 1024 dimensiones, no un modelo. ADR-0021 cubre la inferencia, no los embeddings.

## Opciones consideradas
1. Embeddings de Vertex AI: requiere enmienda al ADR-0021 (el corpus sale a Vertex, región us), elegir modelo y dimensión y reindexar.
2. Modelo local en el contenedor: los datos no salen; más memoria, arranque y dependencia nueva.
3. Mantener el hash y declarar que no hay búsqueda semántica.

## Criterio
Calidad sobre `evals/set_dorado.jsonl`, salida de datos (ADR-0012), costo y dimensión compatible con `vector(1024)` o migración.

## Decisión
Pendiente.

## Consecuencias
Según la opción.

## Criterios de verificación (árbitro)
Set dorado sobre el umbral con el modelo elegido; guarda de CI con doble.

---
© 2026 Juan Carlos Proaño. Todos los derechos reservados.
