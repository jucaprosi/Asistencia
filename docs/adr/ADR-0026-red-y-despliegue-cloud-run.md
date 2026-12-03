# ADR-0026 — Invariantes de red y de despliegue en Cloud Run
`¤infra-hibrida`

| Campo | Valor |
| :--- | :--- |
| Estado | **Aceptado** (2026-12-02) |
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

## Decisión

Decisión del propietario, en palabras transcritas por el CTO G.I. [2f03a9] el 2026-12-02: «Todo va con google cloud, aprobado cloud run». El CTO G.I. transmite como parte de ella la opción A del punto 3.

1. **Un solo servicio público** (webhook, panel y web de huéspedes), con la autenticación de cada superficie: firma de Meta en el webhook y sesión en el panel. La web de huéspedes sigue siendo de acceso abierto.
2. **`/tareas`** solo acepta un token OIDC de Cloud Scheduler con la cuenta de servicio declarada en T-443.
3. **Todo servicio de Cloud Run que no sea el público** lleva `ingress` interno. `mcp-tools`, si se despliega, nace interno.
4. **Cloud SQL solo con IP privada**, con salida de Cloud Run por Serverless VPC Access.
5. `INV_RED_AISLADA` e `INV_MISMO_COMPOSE` se reescriben como en los puntos 4 y 5 de la propuesta.
6. **Plataforma única:** Cloud Run, Cloud SQL, Vertex AI y Cloud Storage (ADR-0025). `compose.yaml` queda solo para desarrollo local; `compose.production.yaml` (servidor propio) queda obsoleto y lo retira T-488.
7. **Migraciones:** un Cloud Run Job `migrar`, con la misma imagen y el mismo conector de VPC, que Cloud Build lanza con `gcloud run jobs execute --wait`. No se usa un grupo privado de Cloud Build.
8. **Servicio público:** se despliega con `--allow-unauthenticated` (la web de huéspedes es abierta) y la autenticación es por ruta: panel con sesión, `/tareas` con OIDC.

Árbitros: `tests/test_manifiestos_red.py` (T-487), estático, y la evidencia de `gcloud` como criterio de las fichas de comprobación en la nube.

## Consecuencias
Costo del conector de VPC; cambios en `infra/gcp/` (brief para Antigravity); reescritura de las dos filas de invariantes y de sus árbitros.

## Criterios de verificación (árbitro)
Prueba estática sobre los manifiestos (conector, ingress) y evidencia de `gcloud` de que Cloud SQL no tiene IP pública y de que la conexión a un destino contable falla.

---
© 2026 Juan Carlos Proaño. Todos los derechos reservados.
