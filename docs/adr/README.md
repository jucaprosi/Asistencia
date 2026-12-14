# Registro de decisiones de arquitectura (ADR)
`¤adr-glamping`

Cada decisión duradera se registra aquí. Un ADR nace en estado **Propuesto**; pasa a **Aceptado** cuando el propietario lo aprueba; **Reemplazado** cuando otro ADR lo sustituye. Las decisiones que el informe maestro (§14) deja abiertas tienen su ADR en estado Propuesto con las opciones, el criterio y lo que bloquean: **la IA no las resuelve por iniciativa propia**.

## Índice

| ADR | Título | Estado | Rastro | Bloquea |
| :--- | :--- | :--- | :--- | :--- |
| [ADR-0001](ADR-0001-construir-vs-adoptar.md) | Construir el núcleo diferencial, adoptar la capa commodity detrás de interfaces abstractas | Aceptado | `¤adr-construir-adoptar` | — |
| [ADR-0002](ADR-0002-pgvector-sobre-postgres-gestionado.md) | pgvector sobre PostgreSQL gestionado como base vectorial | Aceptado (proveedor: Neon) | `¤conocimiento-rag` | — |
| [ADR-0003](ADR-0003-api-oficial-whatsapp-cloud.md) | API oficial de WhatsApp Cloud; prohibición de librerías no oficiales | Aceptado | `¤canal-whatsapp` | — |
| [ADR-0004](ADR-0004-infraestructura-hibrida-aislada.md) | Infraestructura híbrida y aislamiento del flujo contable | Aceptado | `¤infra-hibrida` | — |
| [ADR-0005](ADR-0005-arm-construido-en-casa.md) | Construir el ARM «Jarvis» en casa | Aceptado (reevaluable) | `¤arm-jarvis` | — |
| [ADR-0006](ADR-0006-metodologia-zerag-adpa-huellas.md) | Metodología ZERAG: salas ADPA, compuertas, rastros y arnés | Aceptado | `¤adr-zerag` | — |
| [ADR-0007](ADR-0007-pms-definitivo.md) | Calendario propio en lugar de un PMS externo | Aceptado (2026-10-31) | `¤pms-conector` | — |
| [ADR-0008](ADR-0008-proveedor-capa-commodity.md) | Proveedor de la capa commodity (GoHighLevel vs Chatwoot + Attio/HubSpot + n8n) | **Propuesto** `[DECISIÓN PENDIENTE]` | `¤crm-conector` | Fase 7 |
| [ADR-0009](ADR-0009-registro-comisiones.md) | Sistema de registro de comisiones (propio vs CRM) | **Propuesto** `[DECISIÓN PENDIENTE]` | `¤comisiones` | Tablero (fase 7) |
| [ADR-0010](ADR-0010-inbox-proveedor.md) | ¿Inbox del proveedor o inbox completo de huéspedes en el panel operativo? (reformulado por ADR-0013) | **Aceptado** (2026-11-03) | `¤panel-operativo` | — (fase 8 / T-701 pendiente) |
| [ADR-0011](ADR-0011-mcp-comunidad.md) | Verificación de MCP de comunidad antes de usarlos | **Propuesto** `[DECISIÓN PENDIENTE]` | `¤pms-conector` `¤crm-conector` | Implementaciones internas |
| [ADR-0012](ADR-0012-residencia-datos.md) | Residencia de datos en Ecuador | **Aceptado** (2026-12-02, Enmienda 1); tráfico real sujeto a condiciones | `¤infra-hibrida` | Fase 2 (datos reales) |
| [ADR-0013](ADR-0013-panel-operativo-propio.md) | Panel operativo propio: frontend del equipo (ventas, comisiones, Jarvis, handoff, administración) | Aceptado (2026-10-30) | `¤panel-operativo` | — (habilita RF-PAN en fases 4–7) |
| [ADR-0014](ADR-0014-decisiones-especificacion-sdd.md) | Decisiones de la especificación 0.2 para Spec-Driven Development | **Propuesto** | `¤spec-glamping` | Congelar la especificación 1.0 |
| [ADR-0015](ADR-0015-referentes-de-interfaz.md) | Qué se toma de los referentes de interfaz | Aceptado (2026-10-30) | `¤frontend-glamping` | — |
| [ADR-0016](ADR-0016-terminal-movil.md) | Terminal móvil de la app | Aceptado (2026-10-31) | `¤panel-operativo` | — |
| [ADR-0017](ADR-0017-web-publica-huespedes.md) | Web pública para huéspedes | Aceptado en lo funcional (2026-10-31) | `¤web-huespedes` | — |
| [ADR-0018](ADR-0018-plataforma-local-de-hospedajes.md) | Plataforma local de hospedajes | Aceptado en lo funcional, con puntos abiertos | `¤spec-glamping` `¤anfitriones` | Publicar hospedajes reales |
| [ADR-0019](ADR-0019-despliegue-google-cloud-y-gemini.md) | Despliegue en Google Cloud Platform (Cloud Run, Cloud SQL pgvector, Cloud Tasks) y Adopción de Google Gemini | **Aceptado** (2026-11-04) | `¤infra-cloud` `¤agente-enrutador` | — (Ola 13 / T-901..905) |
| [ADR-0020](ADR-0020-persistencia-sql-postgresql.md) | Persistencia real en PostgreSQL con sala adaptadora común | **Aceptado** (2026-11-22) | `¤persistencia-sql` | — |
| [ADR-0021](ADR-0021-inferencia-gemini-vertex.md) | Inferencia Gemini en Vertex AI con ADC, región us, sala inferencia y falla cerrada | **Aceptado** (2026-11-23); tráfico real bloqueado por ADR-0012 | `¤inferencia` | ADR-0012 |
| [ADR-0023](ADR-0023-migraciones-por-sala.md) | Migraciones por sala y línea base congelada | **Aceptado** (2026-11-24) | `¤persistencia-sql` | — |
| [ADR-0024](ADR-0024-embeddings.md) | Modelo de embeddings del conocimiento | **Aceptado** (2026-12-02): Vertex AI, región us | `¤conocimiento-rag` | T-445 |
| [ADR-0025](ADR-0025-almacen-medios.md) | Almacén persistente de medios | Aceptado (2026-12-02) | `¤canal-whatsapp` | — |
| [ADR-0026](ADR-0026-red-y-despliegue-cloud-run.md) | Invariantes de red y de despliegue en Cloud Run | **Aceptado** (2026-12-02): un servicio público, Cloud SQL con IP privada | `¤infra-hibrida` | T-487 |
| [ADR-0027](ADR-0027-plazos-conservacion.md) | Plazos de conservación de mensajes, contacto y reservas | **Aceptado** (2026-12-03): 12 meses; lo tributario, el plazo de su ley | `¤seguridad-canal` | Publicar la página de privacidad |
| [ADR-0028](ADR-0028-registro-supresiones-fuera-de-la-copia.md) | Registro de supresiones fuera de la copia de seguridad | Aceptado (2026-12-07, propietario: diario en Cloud Storage) | `¤seguridad-canal` `¤infra-hibrida` | T-492 R3 y el uso de copias restauradas con datos reales, hasta que T-541 y T-542 estén selladas |
| [ADR-0029](ADR-0029-extraccion-de-ventas-con-inferencia.md) | Extracción de ventas del ARM con inferencia: perfil y qué hacer sin inferencia configurada | **Propuesto** `[DECISIÓN PENDIENTE]` | `¤arm-jarvis` `¤inferencia` | — (T-507 implementa la recomendación de forma provisional) |
| [ADR-0030](ADR-0030-indice-de-decisiones-con-evidencia.md) | Índice de decisiones con estado y evidencia, y decisiones menores en el mismo índice | **Aceptado** (2026-12-13) | `¤adr-glamping` | — (habilita la ficha del árbitro `tests/test_decisiones.py`) |

## Plantilla

```markdown
# ADR-NNNN — Título
`¤rastro`

| Campo | Valor |
| :--- | :--- |
| Estado | Propuesto / Aceptado / Reemplazado por ADR-MMMM |
| Fecha | AAAA-MM-DD |
| Decisores | |
| Fuente | PROJECT_CONTEXT.md §N |
| Bloquea | fases / requisitos |

## Contexto
## Opciones consideradas
## Decisión
## Consecuencias
## Criterios de verificación (árbitro)
```

`¤adr-glamping/`

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
