# ADR-0024 — Modelo de embeddings del conocimiento
`¤conocimiento-rag`

| Campo | Valor |
| :--- | :--- |
| Estado | **Aceptado** (2026-12-02) |
| Fecha | 2026-12-02 |
| Decisores | Propietario |
| Fuente | Auditoría del CTO, hueco B11 |
| Desbloquea | T-445 |

## Contexto
`features/conocimiento/embeddings_internal.py` genera un vector por hash de 1024 dimensiones, no un modelo. ADR-0021 cubre la inferencia, no los embeddings.

## Opciones consideradas
1. Embeddings de Vertex AI: requiere enmienda al ADR-0021 (el corpus sale a Vertex, región us), elegir modelo y dimensión y reindexar.
2. Modelo local en el contenedor: los datos no salen; más memoria, arranque y dependencia nueva.
3. Mantener el hash y declarar que no hay búsqueda semántica.

## Criterio
Calidad sobre `evals/set_dorado.jsonl`, salida de datos (ADR-0012), costo y dimensión compatible con `vector(1024)` o migración.

## Decisión
**Opción 1: embeddings de Vertex AI**, región `us`. Decisión del propietario, en palabras transcritas por el CTO G.I. [2f03a9] el 2026-12-02: «google vertex aprobado».

Condiciones obligatorias:

1. El corpus contiene solo información del negocio; ningún dato personal de huéspedes.
2. La consulta del huésped se convierte en vector solo después del filtro de entrada, ya tokenizada. Ningún texto con datos personales detectables llega al cliente de embeddings.
3. El corpus se separa por audiencia (huésped o interno) y lo interno nunca llega a un huésped.
4. El modelo y la dimensión los fija T-445 con el set dorado como árbitro. Si la dimensión no es 1024, hace falta una migración de `vector(1024)`.

## Consecuencias
El corpus sale a Vertex (ADR-0021, Enmienda 6). Solo la sala `inferencia` habla con Vertex. Cambian T-445 y las fichas T-484, T-485 y T-486. El tope diario cubre también los embeddings. El tráfico real de huéspedes sigue sujeto a los pendientes del ADR-0012.

## Criterios de verificación (árbitro)
Set dorado sobre el umbral con el modelo elegido; guarda de CI con doble.

---
© 2026 Juan Carlos Proaño. Todos los derechos reservados.
