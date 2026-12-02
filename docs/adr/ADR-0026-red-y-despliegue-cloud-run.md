# ADR-0026 — Invariantes de red y de despliegue en Cloud Run
`¤infra-hibrida`

| Campo | Valor |
| :--- | :--- |
| Estado | **Propuesto** `[DECISIÓN PENDIENTE]` |
| Fecha | 2026-12-02 |
| Decisores | Propietario |
| Fuente | Decisión del CTO G.I. [2f03a9] de redactarlo; adapta ADR-0004 al ADR-0019 |

## Contexto
`INV_RED_AISLADA` e `INV_MISMO_COMPOSE` (`governance/artefactos/INVARIANTS.md`) suponen un servidor con compose. ADR-0019 despliega en Cloud Run y Cloud SQL. Sus árbitros (`tests/test_compose.py`, `tests/integracion/test_aislamiento_produccion.py`) no miran la nube.

## Propuesta
1. Salida de Cloud Run por conector de VPC (Serverless VPC Access).
2. Cloud SQL solo con IP privada.
3. `ingress` público únicamente en el servicio que recibe el webhook; lo demás con `ingress` interno. El panel y `/tareas` hoy van en el mismo servicio: hay que decidir si se separa o se protege por autenticación.
4. `INV_RED_AISLADA` pasa a: el servicio no tiene ruta de red hacia los servicios contables.
5. `INV_MISMO_COMPOSE` pasa a: beta y producción usan la misma imagen y los mismos manifiestos; compose queda para desarrollo local.

## Alternativas
Mantener los invariantes y declarar que no se verifican en producción; o volver a un servidor propio.

## Consecuencias
Costo del conector de VPC; cambios en `infra/gcp/` (brief para Antigravity); reescritura de las dos filas de invariantes y de sus árbitros.

## Criterios de verificación (árbitro)
Prueba estática sobre los manifiestos (conector, ingress) y evidencia de `gcloud` de que Cloud SQL no tiene IP pública y de que la conexión a un destino contable falla.

---
© 2026 Juan Carlos Proaño. Todos los derechos reservados.
