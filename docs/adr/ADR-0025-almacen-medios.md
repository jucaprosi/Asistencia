# ADR-0025 — Almacén persistente de medios
`¤canal-whatsapp`

| Campo | Valor |
| :--- | :--- |
| Estado | **Propuesto** `[DECISIÓN PENDIENTE]` |
| Fecha | 2026-12-02 |
| Decisores | Propietario |
| Fuente | Auditoría del CTO, hueco B3 |
| Bloquea | T-446 |

## Contexto
`features/canal_whatsapp/medios_internal.py` guarda los bytes en un diccionario del proceso: se pierden al reiniciar y no se comparten entre instancias. El PRD ya pide almacenamiento de archivos (RF-GW-05 a: «Cloud Storage / S3»; RNF-15: Cloud Storage), así que las opciones 2 y 3 obligan a enmendarlo.

## Opciones consideradas
1. Cloud Storage con regla de ciclo de vida.
2. PostgreSQL (`bytea`) junto al resto del estado.
3. No persistir: procesar y descartar, asumiendo que un reintento posterior no tiene el medio.

## Criterio
Dónde se guardan, por cuánto tiempo, cifrado, borrado a petición del titular (LOPDP, ADR-0012), región y costo. El plazo lo fija el propietario con su abogado.

## Decisión
Pendiente.

## Consecuencias
Según la opción; la 1 puede exigir una dependencia nueva (ruta de coordinación).

## Criterios de verificación (árbitro)
Un medio guardado sobrevive a una instancia nueva de la compuerta y desaparece al vencer el plazo. La purga alcanza `canal.medios` y el almacén: T-446 la cubre, sea cual sea la opción elegida.

---
© 2026 Juan Carlos Proaño. Todos los derechos reservados.
