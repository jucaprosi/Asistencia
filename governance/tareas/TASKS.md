# TASKS — Tareas ejecutables por sala ADPA
`¤tareas-glamping` `¤coordinacion`

> **Qué es este archivo.** La lista canónica de tareas ejecutables del proyecto, optimizada bajo **ADPA** y **Spec-Driven Development (SDD)** en **tandas paralelas de 4 tareas con 0 archivos en común** y ordenada en dos etapas estrictas:
> 1. **Etapa I (Olas 1 a 8 — Diseño Documental, Contratos y Desarrollo Clean-Room en Salas):** 32 tareas de sala agrupadas en **8 tandas exactas de 4 tareas en paralelo**. Cada tarea actualiza primero el diseño de su módulo (`docs/modulos/<sala>.md`), implementa esquemas, contratos, lógica privada (`*_internal.py`) y compuerta (`*_service.py`), y se verifica en local con dobles propios (`tests/<sala>/dobles.py` y `Fake*`) sin depender de plataformas de nube.
> 2. **Etapa II (Olas 9 a 12 — Orquestación en Pasillo Central, Comprobación con Plataformas de Nube y Despliegue en Producción):** Una vez selladas las salas en local, se ejecuta el ensamblaje modular en `app_core` (Ola 9) seguido de las tandas de comprobación en vivo contra plataformas de nube (Meta WhatsApp Cloud API, Gemini en Vertex AI, PostgreSQL/pgvector con RLS y corpus real, proveedor CRM en nube, pruebas de carga, Cloud Run y Cloud SQL y Web Push HTTPS/VAPID en Olas 10 a 12).
>
> **Árbitro de este archivo:** `tests/test_tareas_sin_colision.py` lee los bloques `toml` de cada tarea y falla si una tanda supera las 4 tareas en paralelo, si dos tareas de la misma ola comparten cualquier ruta (cero colisiones absolutas), si una dependencia no pertenece a una ola anterior (`ola(dep) < ola(tarea)`), o si una tarea de sala invade rutas del coordinador.

## 1. Reglas de independencia (ADPA aplicado al trabajo en paralelo)

1. **Tandas de máximo 4 tareas con 0 archivos en común.** Cada tarea declara en `propiedad` las rutas exclusivas que puede escribir. Dentro de una misma ola (tanda), dos tareas nunca comparten ruta ni sala.
2. **Diseño y desarrollo Clean-Room antes que comprobación en nube.** Todas las tareas de las Olas 1 a 8 documentan su módulo (`docs/modulos/<sala>.md`), implementan su contrato y pasan su árbitro local con dobles/fakes sin requerir credenciales externas. Las pruebas con plataformas de nube y despliegues reales viven exclusivamente en las Olas 10 a 12.
3. **Toda tarea de sala posee siempre** `features/<sala>/**`, `tests/<sala>/**` y `docs/modulos/<sala>.md`, más los recursos asignados a esa sala (evals, prompts, scripts) en la tabla §2.
4. **Contratos congelados.** Las firmas de las compuertas `*_service.py` quedaron fijadas en la fase 0 (TASK-000). Una tarea de sala puede **añadir** métodos a su propia compuerta, nunca cambiar ni quitar los existentes.
5. **Dobles de prueba propios.** Las pruebas de una sala no importan los `Fake*` de otra sala: cada sala escribe sus propios dobles en `tests/<sala>/dobles.py` contra la interfaz de la compuerta (DPD: duplicar para delegar). Los `Fake*` de ejecución (`fake_internal.py`) viven en la sala dueña y los usa `app_core` en beta.
6. **Rutas reservadas al coordinador** (solo tareas `T-x10`, `T-x11` y de infraestructura en Olas 9 a 12): `app_core/**`, `compose.yaml`, `compose.production.yaml`, `Dockerfile`, `infra/**`, `.env.example`, `pyproject.toml`, `.github/**`, `scripts/arnes_glamping.py`, `scripts/verificar_secretos.py`, `tests/conftest.py`, `tests/test_*.py` (raíz), `tests/integracion/**`, `tests/app_core/**`, `governance/**`, `docs/PRD.md`, `docs/spec/**`, `docs/ARQUITECTURA.md`, `docs/FRONTEND.md`, `docs/adr/**`, `README.md`, `CLAUDE.md`.
7. **Una tarea abierta por sala a la vez.** Las tareas sobre la misma sala están ubicadas en olas distintas y encadenadas secuencialmente por `depende_de` (`ola(dep) < ola(tarea)`). **Excepción (decisión del CTO Glamping, 2026-12-07):** las olas 10 a 12 son las tandas de comprobación de la Etapa II (§1 y §4.5) y pueden llevar varias fichas de `pasillo_central` a la vez, con dos condiciones: propiedad exclusiva por ficha (`test_sin_colisiones_de_rutas_dentro_de_cada_ola`) y a lo sumo una ficha por ola sobre `app_core/` (`test_a_lo_sumo_una_tarea_sobre_app_core_por_ola` y su mutante `test_mutante_app_core_dos_fichas_disjuntas_en_la_misma_ola`, en `tests/test_tareas_sin_colision.py`). **Ampliación (decisión del CTO Glamping, 2026-12-07):** en las olas 10 a 12 también caben fichas coordinadoras cuya única propiedad sean líneas de `.env.example`, con las mismas dos condiciones. La motivó T-558 (ola 12), que lleva a `.env.example` variables que T-422 (ola 20) y T-423 (ola 21) referencian, sin otra ola anterior con hueco. **Adelanto por seguridad:** T-551 (ola 46) se trabaja antes que T-540 (ola 44) y T-545 (ola 45), del mismo panel; esas dos entran cuando T-551 esté sellada y parten del main que la contenga.
8. **Sellado individual.** Cada tarea termina con `ejecutar_arnes_glamping` en Exit Code 0 sobre todo el repositorio, huellas `¦` consolidadas a `¤` y su bloque de este archivo en `estado = "sellada"`.
9. **Integración y nube son trabajo del coordinador (Olas 9 a 12).** Las pruebas que levantan varias salas juntas o verifican plataformas de nube viven en `tests/integracion/` y pertenecen a las Olas 10 a 12; una tarea de sala no las escribe.
10. **Evaluaciones.** Cada sala con suite expone `evaluar(...)` en su compuerta y es dueña de su archivo de casos en `evals/`. `scripts/run_evals.py` (sala `observabilidad`) solo despacha a esas compuertas y aplica los umbrales de `config_observabilidad.yaml`.
11. **Toda tarea traduce la especificación.** Una tarea implementa los contratos de `docs/spec/contratos/`, las tablas de su esquema en `docs/spec/esquema.sql` y los escenarios de `docs/spec/features/` con las etiquetas de sus `requisitos`. La matriz está en `docs/spec/TRAZABILIDAD.md`.
12. **Variables nuevas, con su coordinador.** Toda ficha que añada una `${VAR}` a un `config_*.yaml` (o a `app_core/config_app.yaml`) nombra en su especificación la ficha coordinadora (pasillo o infraestructura) que la lleva a `.env.example`, y depende de ella; esa ficha la nombra en su límite de `.env.example`. Las de contacto o de secreto van vacías (T-542 A4). Sin eso, `tests/test_compose.py::test_env_example_cubre_las_variables_referenciadas` cae en el PR de la tanda (PR #64 con T-535; T-548). Decisión del CTO Glamping, 2026-12-07; norma sin árbitro propio.

## 2. Matriz de propiedad por sala (constante en todas las olas)

| Sala | Rutas propias además de `features/<sala>/**`, `tests/<sala>/**`, `docs/modulos/<sala>.md` | Rol |
| :--- | :--- | :--- |
| `canal_whatsapp` | — | `¤¤integration-engineer` |
| `seguridad` | `evals/inyecciones.jsonl`, `evals/pii.jsonl`, `docs/privacidad/**` | `¤¤security-engineer` |
| `agente` | `docs/prompts/**`, `evals/enrutador.jsonl` | `¤¤machine-learning-engineer` |
| `conocimiento` | `scripts/seed_knowledge.py`, `evals/set_dorado.jsonl`, `docs/negocio/README.md` (checklist; el corpus lo entrega el negocio en `CORPUS_DIR`, fuera del repositorio) | `¤¤data-engineer` |
| `pms_conector` | — | `¤¤integration-engineer` |
| `herramientas_glamping` | — | `¤¤backend-developer` |
| `crm_conector` | — | `¤¤integration-engineer` |
| `arm_jarvis` | `evals/ventas.jsonl` | `¤¤backend-developer` |
| `comisiones` | — | `¤¤backend-developer` |
| `observabilidad` | `scripts/run_evals.py` | `¤¤devops-engineer` |
| `panel_operativo` | `tests/e2e/**` | `¤¤frontend-developer` |
| `web_huespedes` | — | `¤¤frontend-developer` |
| `anfitriones` | — | `¤¤backend-developer` |
| *(`operaciones` no nace: ADR-0007)* | — | — |
| *coordinador* (`pasillo_central`, `infraestructura`) | las rutas reservadas de la regla 6 (particionadas sin colisión en Olas 9–12) | `¤¤solutions-architect`, `¤¤devops-engineer`, `¤¤qa-engineer` |

## 3. Plan de ejecución en Tandas de 4 (0 archivos en común por tanda)

### Etapa I — Diseño Documental, Contratos y Desarrollo Clean-Room en Salas (Sin Nube)

| Tanda (Ola) | Tareas en paralelo (4 salas distintas, 0 archivos en común) | Naturaleza |
| :--- | :--- | :--- |
| **Ola 1** | `T-101` (`canal_whatsapp`) · `T-102` (`seguridad`) · `T-104` (`agente`) · `T-105` (`web_huespedes`) | Diseño documental + MVP Clean-Room con dobles |
| **Ola 2** | `T-103` (`observabilidad`) · `T-201` (`conocimiento`) · `T-202` (`pms_conector`) · `T-303` (`panel_operativo`) | Diseño documental + RAG sintético, FakePMS, trazas y panel base |
| **Ola 3** | `T-203` (`herramientas_glamping`) · `T-205` (`web_huespedes`) · `T-301` (`agente`) · `T-302` (`crm_conector`) | Herramientas MCP huéspedes, búsqueda web, enrutador y FakeCRM |
| **Ola 4** | `T-212` (`pms_conector`) · `T-304` (`seguridad`) · `T-305` (`anfitriones`) · `T-404` (`panel_operativo`) | Calendario PMS propio, políticas RLS, anfitriones y panel admin |
| **Ola 5** | `T-306` (`herramientas_glamping`) · `T-401` (`seguridad`) · `T-402` (`observabilidad`) · `T-403` (`agente`) | Herramientas anfitrión, 40 patrones inyección/PII, métricas/evals y caché |
| **Ola 6** | `T-405` (`web_huespedes`) · `T-501` (`comisiones`) · `T-502` (`arm_jarvis`) · `T-505` (`panel_operativo`) | Web publicados, motor de comisiones, ARM «Jarvis» y validación en panel |
| **Ola 7** | `T-503` (`canal_whatsapp`) · `T-504` (`herramientas_glamping`) · `T-506` (`anfitriones`) · `T-604` (`panel_operativo`) | Enrutamiento canal vendedores, herramientas ventas, estados de cuenta y tablero panel |
| **Ola 8** | `T-601` (`crm_conector`) · `T-602` (`arm_jarvis`) · `T-603` (`comisiones`) · `T-801` (`panel_operativo`) | Firma HMAC/cola CRM, tablero ARM, exportación comisiones y terminal móvil PWA |

### Etapa II — Orquestación en Pasillo Central y Comprobación con Plataformas de Nube / Producción

| Tanda (Ola) | Tareas en paralelo (rutas exclusivas, 0 archivos en común) | Plataformas / Hitos verificados |
| :--- | :--- | :--- |
| **Ola 9** | `T-110` (`webhook_router`) · `T-210` (`compose` + RAG arnés) · `T-310` (`worker` + `panel_crm_router`) · `T-510` (`contenedor` + `.env.example`) | Ensamblaje modular completo en `pasillo_central` (`app_core`) |
| **Ola 10** | `T-111` (Meta WhatsApp Cloud API) · `T-211` (Gemini en Vertex AI + RAG Corpus Real) · `T-311` (PostgreSQL RLS + Multi-propiedad) · `T-410` (Carga 200 msg/min + `agent-net`) | TASK-001, TASK-002, TASK-003, TASK-004 y carga beta |
| **Ola 11** | `T-610` (Respaldos y restauración en Cloud SQL) | TASK-005, TASK-006, producción en Google Cloud y terminal móvil |
| **Ola 12** | `T-611` (Proveedor CRM Cloud Real + Cierre Producción) · `T-524` (`panel_operativo`, caché del Service Worker) · `T-810` (HTTPS de Cloud Run + claves VAPID) · `T-558` (pasillo, `.env.example` de privacidad y rotación) | TASK-007 y TASK-008; la versión de la caché del panel sale del contenido precargado |
| **Ola 13** | `T-901` (C1, pasillo) · `T-439` (`panel_operativo`) · `T-453` (`comisiones`) · `T-462` (`seguridad`) | Fail-fast del montaje; sal de sesión; comisiones autoriza de verdad; identificador con clave |
| **Ola 14** | `T-902` (C2 — Profundizar pruebas de contrato dobles vs compuertas) · `T-437` (C4, `panel_operativo`) · `T-467` (`seguridad`) · `T-470` (`pms_conector`) | Contratos tipados y mutantes muertos; períodos del panel desde el reloj; teléfonos internacionales; remitente en la reserva |
| **Ola 15** | `T-903` (C3 — Árbitro real de escritura conforme y casos sintéticos) · `T-434` (C4, `arm_jarvis`) · `T-435` (C4, `herramientas_glamping`) · `T-436` (C4, `pms_conector`) | Escritura conforme; reloj inyectable y pruebas sin fecha fija |
| **Ola 16** (A) | `T-408` (H-1, `herramientas_glamping`) · `T-409` (I-1, `inferencia`) · `T-416` (`observabilidad`) · `T-417` (`agente`, `estado_asistente`) | Anotaciones `x-pii`, espera ante 429 y estado del asistente |
| **Ola 17** (B) | `T-412` (P-1, pasillo) · `T-407` (A11 con A2, `agente`) · `T-413` (S-2, `seguridad`) · `T-414` (O-1, `observabilidad`) | Entorno de producción, salidas de herramientas tokenizadas y suite PII real |
| **Ola 18** (C) | `T-415` (A8-bis, `agente`) · `T-507` (TL-2, `arm_jarvis`) · `G-2` (árbitro de especificaciones) · `T-562` (antes `S-3`) (`seguridad`, secretos sin clave publicada) | Argumentos inválidos al modelo, ARM con inferencia y secretos con clave efímera |
| **Ola 19** | `T-508` (TL-2, pasillo: `app_core` inyecta `inferencia` en el ARM) · `T-420` (`agente`, pausa dinámica) · `T-418` (`web_huespedes`, contraste de `--aviso`) · `T-419` (`herramientas_glamping`, `incidencia_id` acotado) | Ensamblaje del ARM con inferencia, pausa dinámica del asistente, contraste AA e `incidencia_id` sin forma de teléfono |
| **Ola 20** | `T-421` (`agente`, derivación a una persona) · `T-422` (`seguridad`, aviso LOPDP) · `T-472` (`herramientas_glamping`) · `T-525` (`panel_operativo`) | Estado del asistente en el panel, con la pausa dinámica; aviso LOPDP y derivación; reserva enlazada al remitente; el Service Worker controla la aplicación |
| **Ola 21** | `T-509` (pasillo) · `T-423` (`seguridad`) · `T-438` (`panel_operativo`) · `T-456` (`crm_conector`) | Lazo del huésped; rotación de la bóveda; tablero sin montos inventados; modo sin CRM |
| **Ola 22** | `T-425` (`inferencia`) · `T-426` (`canal_whatsapp`) · `T-428` (`seguridad`) · `T-450` (`arm_jarvis`) | Transcripción; audio efímero; PII de nombres; nombres de vendedor |
| **Ola 23** | `T-432` (`canal_whatsapp`) · `T-433` (`seguridad`) · `T-447` (`observabilidad`) · `T-449` (`panel_operativo`) | Cliente de Meta; filtro de transcripción; notificación de alertas; panel sin datos sembrados |
| **Ola 24** | `T-427` (pasillo) · `T-431` (`observabilidad`) · `T-440` (`canal_whatsapp`) · `T-451` (`panel_operativo`) | Audio en el lazo; evaluaciones de ventas; envío con falla cerrada; nombres en el tablero |
| **Ola 25** | `T-429` (`arm_jarvis`) · `T-430` (pasillo) · `T-454` (`panel_operativo`) · `T-455` (`observabilidad`) | Seguridad en el ARM; arranque productivo; alta de vendedores; transporte de alertas |
| **Ola 26** | `T-441` (`infraestructura`) · `T-442` (pasillo) · `T-444` (`panel_operativo`) · `T-541` (`seguridad`) | Manifiestos completos; producción sin dobles; Web Push; alertas sin sondeo por minuto; diario de supresiones (adelantado por el camino crítico) |
| **Ola 27** | `T-443` (pasillo) · `T-459` (`observabilidad`) · `T-460` (`crm_conector`) · `T-452` (`infraestructura`) | Tareas programadas; «CRM no conectado»; métricas con muestra; CRM sin envíos fingidos |
| **Ola 28** | `T-448` (pasillo) · `T-446` (`canal_whatsapp`) · `T-527` (`seguridad`) · `T-528` (`observabilidad`) | Arranque del panel en producción; salud sin cifras fijas; medios en Cloud Storage; evaluación PII sin la bóveda; alertas sin bloque |
| **Ola 29** | `T-463` (`seguridad`) · `T-469` (pasillo) · `T-529` (`herramientas_glamping`) · `T-531` (`conocimiento`) | Identificadores de usuario sin la terminación; token del remitente con clave; retención de medios; id de respaldo de 5 dígitos; P95 de la evaluación RAG |
| **Ola 30** | `T-466` (`arm_jarvis`) · `T-473` (pasillo) · `T-474` (`seguridad`) · `T-532` (`observabilidad`) | Token del anfitrión; el ARM reconoce al vendedor tras el cambio; plazos de medios; identificadores sin escritura; rojo por latencia aparte |
| **Ola 31** | `T-475` (`panel_operativo`) · `T-487` (`infraestructura`) · `T-489` (`canal_whatsapp`) · `T-490` (`observabilidad`) | Borrado a pedido; red de Cloud Run; retención de eventos y de trazas |
| **Ola 32** | `T-476` (`seguridad`) · `T-477` (`agente`) · `T-478` (`canal_whatsapp`) · `T-479` (`pms_conector`) | Aviso con la voz; borrado de memoria, canal y reservas |
| **Ola 33** | `T-480` (`arm_jarvis`) · `T-482` (`seguridad`) · `T-484` (`inferencia`) · `T-523` (`panel_operativo`) | Ventas con identidad tributaria; bóveda; embeddings de Vertex; auditoría del panel con su actor |
| **Ola 34** | `T-481` (`crm_conector`) · `T-486` (`seguridad`) · `T-491` (pasillo) · `T-701` (`panel_operativo`) | Datos locales del CRM; detección sin escritura; retención programada |
| **Ola 35** | `T-483` (`panel_operativo`) · `T-445` (`conocimiento`) · `T-493` (`seguridad`) · `T-543` (`arm_jarvis`) | Borrado en todas las salas; embeddings y audiencia; numero_hash con clave; el notificador del ARM no finge envíos |
| **Ola 36** | `T-485` (pasillo) · `T-488` (`infraestructura`) · `T-492` (`infraestructura`) · `T-702` (`panel_operativo`) | Embeddings en producción; retirada del compose de producción; rotación de copias |
| **Ola 37** | `T-500` (`infraestructura`) · `T-512` (`crm_conector`) · `T-513` (`seguridad`) · `T-555` (pasillo) | Inventario; respaldo; reintentos del CRM; teléfonos; número de prueba en el entorno e2e |
| **Ola 38** | `T-494` (`infraestructura`) · `T-496` (`seguridad`) · `T-457` (`panel_operativo`) | Variables de privacidad; datos sensibles; clave del respaldo solo por el entorno |
| **Ola 39** | `T-495` (`web_huespedes`) · `T-497` (pasillo) · `T-514` (`seguridad`) · `T-458` (`panel_operativo`) | Página de privacidad; derivación; testigo de la clave |
| **Ola 40** | `T-498` (`seguridad`) · `T-517` (`web_huespedes`) · `T-461` (`panel_operativo`) · `T-530` (`infraestructura`) | Aviso ampliado; pie del sitio |
| **Ola 41** | `T-518` (`seguridad`) · `T-519` (`agente`) · `T-520` (`pms_conector`) · `T-521` (`arm_jarvis`) | Plazo de 12 meses en las salas |
| **Ola 42** | `T-522` (pasillo) · `T-464` (`panel_operativo`) · `T-499` (`seguridad`) · `T-556` (`infraestructura`) | Purga programada con el plazo de 12 meses; alta de anfitrión que falla cerrada; contacto de emergencia en `.env.example` |
| **Ola 43** | `T-533` (`panel_operativo`) · `T-534` (`canal_whatsapp`) · `T-535` (`pms_conector`) · `T-557` (`infraestructura`) | WhatsApp caído o incierto; contacto de emergencia sin número inventado; variables nuevas en `.env.example` |
| **Ola 44** | `T-537` (`crm_conector`) · `T-538` (`web_huespedes`) · `T-540` (`panel_operativo`) | Contacto de escalamiento y WhatsApp público sin números inventados; Service Worker sin precarga a medias; diario de supresiones |
| **Ola 45** | `T-544` (pasillo) · `T-545` (`panel_operativo`) · `T-546` (`arm_jarvis`) | Bucket del diario, restauración en cuatro pasos y variables nuevas; producción sin sal ni diario efímeros; límite de /sesion/codigo; nombre del vendedor en las plantillas |
| **Ola 46** | `T-547` (pasillo) · `T-548` (`web_huespedes`) · `T-549` (`infraestructura`) · `T-551` (`panel_operativo`) | El adaptador del ARM sin relleno «Vendedor»; IP del cliente de la web pública desde la derecha; certificado en el artefacto de CI; XSS almacenado del panel |
| **Ola 47** | `T-550` (`panel_operativo`) · `T-536` (`agente`) · `T-559` (`web_huespedes`) | Errores del panel en la página, sin alert() (adelantada por el camino crítico hacia la CSP); contacto humano sin número inventado; N=0 probado en la web |
| **Ola 48** | `T-526` (`panel_operativo`) · `T-542` (`infraestructura`) · `T-561` (`agente`) | Textos del tablero de comisiones; bucket del diario, restauración y variables nuevas; el prompt sin marcadores sin resolver |
| **Ola 49** | `T-539` (`panel_operativo`) | «Con el equipo» en lugar de «Handoffs» |
| **Ola 50** | `T-553` (`panel_operativo`) · `T-552` (pasillo) | Resolver incidencia sin 500 por el aviso; CSP del panel |
| **Ola 51** | `T-554` (`panel_operativo`) | La notificación solo abre rutas del panel |
| **Ola 52** | `T-560` (`panel_operativo`) | Proxies del panel: N=0 y N negativo, probados |
| **Ola 53** | `T-564` (`pasillo_central`) | Archivo de fichas selladas y trampas del entorno |

Estados: `pendiente` → `boceto` → `sellada` · `bloqueada`.

---

## Ola 1 — Tanda 1 Clean-Room: Canal WhatsApp, Seguridad Base, Agente MVP y Web Pública

### T-101 — Canal de WhatsApp: diseño de módulo, webhook, envío, ventana de 24 h, plantillas y medios (API simulada)
`¤canal-whatsapp`
```toml
id = "T-101"
ola = 1
fase = 1
estado = "sellada"
sala = "canal_whatsapp"
rol = "¤¤integration-engineer"
requisitos = ["RF-GW-01", "RF-GW-02", "RF-GW-03", "RF-GW-04", "RF-GW-05", "RF-GW-07", "RF-GW-08"]
depende_de = ["TASK-000"]
bloqueada_por = []
propiedad = ["features/canal_whatsapp/**", "tests/canal_whatsapp/**", "docs/modulos/canal_whatsapp.md"]
consume = ["seguridad_service (solo descargar_medio)", "observabilidad_service"]
arbitro = "tests/canal_whatsapp/{test_webhook,test_envio,test_ventana_24h,test_plantillas,test_medios}.py con la API de Meta simulada; arnés Exit Code 0"
```
Entregables: documentación técnica en `docs/modulos/canal_whatsapp.md`, `webhook_internal.py` (verificación, firma HMAC, dedup), `envio_internal.py` (texto, botones, listas, estados, reintentos), `plantillas_internal.py`, `medios_internal.py`, persistencia `esquema canal`. Dobles propios de `seguridad` y `observabilidad` en `tests/canal_whatsapp/dobles.py`. **Hecho cuando** los cinco tests existen y pasan con la API simulada, e `INV_FIRMA_WEBHOOK_META` e `INV_VENTANA_24H` tienen prueba que falla si se quita la validación. La comprobación con el número real en Meta Cloud API se ejecuta en `T-111` (Ola 10).

### T-102 — Seguridad base: diseño de privacidad, identidad, allowlist, rate limit, inyección base, PII, audit log y consentimiento
`¤seguridad-canal`
```toml
id = "T-102"
ola = 1
fase = 1
estado = "sellada"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-SEC-01", "RF-SEC-02", "RF-SEC-03", "RF-SEC-04 (base)", "RF-SEC-05", "RF-SEC-06", "RF-PRIV-01", "RF-PRIV-02", "RNF-18"]
depende_de = ["TASK-000"]
bloqueada_por = []
propiedad = ["features/seguridad/**", "tests/seguridad/**", "docs/modulos/seguridad.md", "evals/inyecciones.jsonl", "evals/pii.jsonl", "docs/privacidad/**"]
consume = ["observabilidad_service"]
arbitro = "tests/seguridad/{test_identidad,test_allowlist,test_rate_limit,test_pii,test_audit_log,test_consentimiento,test_inventario_datos}.py; arnés Exit Code 0"
```
Entregables: diseño en `docs/modulos/seguridad.md` e inventario en `docs/privacidad/INVENTARIO.md`, `identidad_internal.py`, `allowlist_internal.py`, `audit_internal.py` (`INSERT`-only), `consentimiento_internal.py`, `rate_limit_internal.py`, `pii_internal.py` (tokenizar/rehidratar con bóveda cifrada), `identificar`, `filtrar_entrada` con los patrones base de inyección, `filtrar_salida`. `evals/inyecciones.jsonl` queda creado vacío y reservado para `T-401`. **Hecho cuando** `test_rate_limit.py` intenta desactivar el límite con cada rol y falla, y `test_pii.py` captura el cliente HTTP de un doble de modelo sin ningún teléfono en claro.

### T-104 — Agente MVP: diseño de prompts, prompt del glamping, bucle de herramientas, memoria y degradación
`¤agente-enrutador`
```toml
id = "T-104"
ola = 1
fase = 1
estado = "sellada"
sala = "agente"
rol = "¤¤machine-learning-engineer"
requisitos = ["RF-AG-02", "RF-AG-04", "RF-AG-05", "RF-AG-06"]
depende_de = ["TASK-000"]
bloqueada_por = []
propiedad = ["features/agente/**", "tests/agente/**", "docs/modulos/agente.md", "docs/prompts/**", "evals/enrutador.jsonl"]
consume = ["seguridad_service", "herramientas_glamping_service", "conocimiento_service", "canal_whatsapp_service", "observabilidad_service"]
arbitro = "tests/agente/{test_prompts,test_bucle_herramientas,test_degradacion,test_memoria}.py con doble de modelo y dobles de compuertas; arnés Exit Code 0"
```
Entregables: diseño en `docs/modulos/agente.md`, `docs/prompts/system-prompt-glamping.md` versión 1 con datos sintéticos inyectados desde configuración, `cliente_modelo_internal.py` (cliente con timeout y conteo de tokens), `prompts_internal.py` (carga y hash; variante `glamping`), `bucle_herramientas_internal.py` (tope de iteraciones, errores tipados), `memoria_internal.py` (`esquema agente`), `atender`. `evals/enrutador.jsonl` se crea vacío y reservado para `T-301`. **Hecho cuando** el bucle se detiene al tope y escala, un fallo de herramienta no inventa resultado, y un reinicio simulado conserva la conversación.

### T-105 — Web pública: diseño de módulo, catálogo, ficha y paso a WhatsApp
`¤web-huespedes`
```toml
id = "T-105"
ola = 1
fase = 1
estado = "sellada"
sala = "web_huespedes"
rol = "¤¤frontend-developer"
requisitos = ["RF-WEB-01", "RF-WEB-04", "RF-WEB-05", "RF-WEB-06", "US-18", "INV_WEB_SOLO_LECTURA", "INV_WEB_SIN_PII", "INV_WEB_LIMITE_POR_IP"]
depende_de = ["TASK-000"]
bloqueada_por = []
propiedad = ["features/web_huespedes/**", "tests/web_huespedes/**", "docs/modulos/web_huespedes.md"]
consume = ["observabilidad_service"]
arbitro = "tests/web_huespedes/test_catalogo.py; test_contacto.py; test_limites.py; test_calidad.py; arnés Exit Code 0"
```
Entregables: diseño en `docs/modulos/web_huespedes.md`, rutas `/`, `/propiedades/{id}` y `/contacto`, plantillas Jinja2 con los tokens de `docs/FRONTEND.md` §6, carga del catálogo y límites por IP.

---

## Ola 2 — Tanda 2 Clean-Room: Observabilidad Base, Motor RAG Sintético, Conector PMS Fake y Panel Base

### T-103 — Observabilidad básica: diseño de módulo, logs JSON sin PII y traza por mensaje
`¤observabilidad`
```toml
id = "T-103"
ola = 2
fase = 1
estado = "sellada"
sala = "observabilidad"
rol = "¤¤devops-engineer"
requisitos = ["RF-OBS-01", "RF-OBS-02"]
depende_de = ["TASK-000"]
bloqueada_por = []
propiedad = ["features/observabilidad/**", "tests/observabilidad/**", "docs/modulos/observabilidad.md", "scripts/run_evals.py"]
consume = []
arbitro = "tests/observabilidad/{test_logs,test_trazas}.py; arnés Exit Code 0"
```
Entregables: diseño en `docs/modulos/observabilidad.md`, `logs_internal.py` (JSON por línea, verificación de ausencia de PII), `trazas_internal.py` (`iniciar_traza`, `span` como context manager, `cerrar_traza`, persistencia `esquema observabilidad`), cálculo de tokens y costo por span. `scripts/run_evals.py` conserva su contrato base y se amplía en `T-402`. **Hecho cuando** una traza sintética con tres spans se persiste y se recupera, y un log con un teléfono en claro es rechazado.

### T-201 — Conocimiento: diseño de RAG, indexación, chunking, recuperación híbrida, «no lo sé» y set dorado (corpus sintético)
`¤conocimiento-rag`
```toml
id = "T-201"
ola = 2
fase = 2
estado = "sellada"
sala = "conocimiento"
rol = "¤¤data-engineer"
requisitos = ["RF-RAG-01", "RF-RAG-02", "RF-RAG-03", "RF-RAG-04", "RF-RAG-05", "RF-RAG-06", "RNF-04"]
depende_de = ["TASK-000"]
bloqueada_por = []
propiedad = ["features/conocimiento/**", "tests/conocimiento/**", "docs/modulos/conocimiento.md", "scripts/seed_knowledge.py", "evals/set_dorado.jsonl", "docs/negocio/README.md"]
consume = ["observabilidad_service"]
arbitro = "tests/conocimiento/{test_indexacion,test_chunking,test_recuperacion,test_citacion}.py sobre corpus sintético; ConocimientoService.evaluar(set_dorado) ≥ umbrales; arnés Exit Code 0"
```
Entregables: diseño en `docs/modulos/conocimiento.md` y checklist en `docs/negocio/README.md`, `chunker_internal.py`, `indexador_internal.py` (idempotente, reemplazo por `version_hash`), `recuperador_internal.py` (HNSW + BM25, filtro obligatorio por propiedad), `embeddings_internal.py`, `evaluador_internal.py`, `scripts/seed_knowledge.py`, `evals/set_dorado.jsonl` (≥ 100 preguntas + ≥ 30 trampa sobre corpus sintético determinista), esquema `conocimiento` con políticas RLS declaradas. La ingesta del corpus comercial definitivo y validación en nube se realiza en `T-211` (Ola 10). **Hecho cuando** fidelidad ≥ 95 %, abstención ≥ 90 %, 0 alucinaciones de precio/política y P95 ≤ 150 ms en el benchmark local.

### T-202 — Conector PMS: diseño de módulo, interfaz completa, FakePMS y selección por configuración
`¤pms-conector`
```toml
id = "T-202"
ola = 2
fase = 3
estado = "sellada"
sala = "pms_conector"
rol = "¤¤integration-engineer"
requisitos = ["RF-PMS-01", "RF-PMS-02 (fake)", "RF-PMS-03", "RF-PMS-04", "RF-PMS-05", "RF-PMS-06"]
depende_de = ["TASK-000"]
bloqueada_por = []
propiedad = ["features/pms_conector/**", "tests/pms_conector/**", "docs/modulos/pms_conector.md"]
consume = ["observabilidad_service"]
arbitro = "tests/pms_conector/{test_contrato,test_seleccion_proveedor,test_errores}.py contra FakePMS; arnés Exit Code 0"
```
Entregables: diseño en `docs/modulos/pms_conector.md`, `base_internal.py` (ABC `PMSConnector`), `fake_internal.py` (dos propiedades, unidades, disponibilidad, cotización, reservas preliminares con expiración, instrucciones de check-in, incidencias y housekeeping en memoria), errores tipados, escrituras deshabilitadas por defecto con clave de idempotencia, `esquema pms` (caché e idempotencia). **Hecho cuando** el test de contrato está parametrizado para aceptar cualquier implementación y pasa con `FakePMS`.

### T-303 — Panel operativo base: diseño de módulo, acceso, inicio, handoffs por zona, detalle de conversación e incidencias
`¤panel-operativo`
```toml
id = "T-303"
ola = 2
fase = 4
estado = "sellada"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-01", "RF-PAN-07", "RF-PAN-08", "INV_PANEL_POR_ROL", "INV_PANEL_SIN_LOGICA"]
depende_de = ["TASK-000"]
bloqueada_por = []
propiedad = ["features/panel_operativo/**", "tests/panel_operativo/**", "tests/e2e/**", "docs/modulos/panel_operativo.md"]
consume = ["seguridad_service", "agente_service", "canal_whatsapp_service", "crm_conector_service", "pms_conector_service", "observabilidad_service"]
arbitro = "tests/panel_operativo/{test_sesiones,test_bff_handoff,test_sin_logica}.py (cada endpoint con cada rol usando dobles); tests/e2e/test_handoff_zona.py; arnés Exit Code 0"
```
Entregables: diseño en `docs/modulos/panel_operativo.md`, `sesiones_internal.py` (código por WhatsApp, cookie, CSRF), `bff_internal.py` con las rutas de sesión, handoffs e incidencias, `ui/` con P-01, P-02, P-08, P-09, P-10 (`docs/FRONTEND.md` §4), build en `estaticos/`, `esquema panel`. Los dobles de las compuertas consumidas viven en `tests/panel_operativo/dobles.py`. **Hecho cuando** un gestor de la zona A recibe 403 al tocar la zona B y las pruebas de US-09/US-10 pasan contra los dobles.

---

## Ola 3 — Tanda 3 Clean-Room: Herramientas MCP Huéspedes, Búsqueda Web, Enrutador Multi-Propiedad y CRM Fake

### T-203 — Herramientas MCP: diseño de esquemas, autorización y ejecución de las 7 herramientas de huéspedes
`¤herramientas-mcp`
```toml
id = "T-203"
ola = 3
fase = 3
estado = "sellada"
sala = "herramientas_glamping"
rol = "¤¤backend-developer"
requisitos = ["RF-MCP-01", "RF-MCP-02", "RF-MCP-03", "RF-MCP-04", "RF-MCP-05", "RF-MCP-06", "RF-MCP-07"]
depende_de = ["TASK-000"]
bloqueada_por = []
propiedad = ["features/herramientas_glamping/**", "tests/herramientas_glamping/**", "docs/modulos/herramientas_glamping.md"]
consume = ["seguridad_service", "pms_conector_service", "conocimiento_service", "crm_conector_service", "observabilidad_service"]
arbitro = "tests/herramientas_glamping/{test_contratos,test_server}.py con dobles propios de todas las compuertas; arnés Exit Code 0"
```
Entregables: diseño en `docs/modulos/herramientas_glamping.md`, `esquemas/*.json` (entrada y salida de las siete herramientas), `herramientas_internal.py` (validación, `seguridad.autorizar`, despacho a la compuerta dueña, `ResultadoHerramienta`), `listar`/`ejecutar`/`esquema`, transporte MCP en `server.py` (stdio y http en `agent-net`). **Hecho cuando** cada herramienta rechaza entrada inválida con mensaje legible, rechaza rol no autorizado y pasa su contrato con los dobles.

### T-205 — Web pública: búsqueda, comparación y contexto para el agente
`¤web-huespedes`
```toml
id = "T-205"
ola = 3
fase = 3
estado = "sellada"
sala = "web_huespedes"
rol = "¤¤frontend-developer"
requisitos = ["RF-WEB-02", "RF-WEB-03", "RF-WEB-04", "US-18", "INV_WEB_PRECIO_EN_VIVO"]
depende_de = ["T-105", "T-202"]
bloqueada_por = []
propiedad = ["features/web_huespedes/**", "tests/web_huespedes/**", "docs/modulos/web_huespedes.md"]
consume = ["pms_conector_service", "observabilidad_service"]
arbitro = "tests/web_huespedes/test_busqueda.py con doble de PMS; tests/web_huespedes/test_contacto.py; arnés Exit Code 0"
```
Entregables: actualización de `docs/modulos/web_huespedes.md`, rutas `/buscar` y `/comparar`, y `resolver_contacto` para que el agente reciba propiedad, fechas y huéspedes.

### T-301 — Agente: enrutador multi-propiedad, herramientas por rol, prompts de enrutador, departamentos y hospedaje general
`¤agente-enrutador`
```toml
id = "T-301"
ola = 3
fase = 4
estado = "sellada"
sala = "agente"
rol = "¤¤machine-learning-engineer"
requisitos = ["RF-AG-01", "RF-AG-03", "RF-AG-08", "US-03 (lógica)", "INV_ENVIO_UNICO"]
depende_de = ["T-104"]
bloqueada_por = []
propiedad = ["features/agente/**", "tests/agente/**", "docs/modulos/agente.md", "docs/prompts/**", "evals/enrutador.jsonl"]
consume = ["seguridad_service", "herramientas_glamping_service", "conocimiento_service", "canal_whatsapp_service", "pms_conector_service (vía herramientas)", "observabilidad_service"]
arbitro = "tests/agente/{test_enrutador,test_allowlist_herramientas}.py 20/20; AgenteService.evaluar(enrutador) = 1.0 aciertos; arnés Exit Code 0"
```
Entregables: `enrutador_internal.py`, prompts `enrutador` y `departamentos` versión 1 en `docs/prompts/`, `herramientas_para(rol, propiedad)`, `enviar_checkins_del_dia`, `entrar_en_silencio`/`reanudar`, `evals/enrutador.jsonl` con 20 conversaciones etiquetadas (incluidas ambiguas). **Hecho cuando** `INV_PROPIEDAD_RESUELTA` e `INV_SIN_FUGA_ENTRE_PROPIEDADES` tienen prueba que falla si se quita el filtro.

### T-302 — Conector CRM: diseño de módulo, interfaz completa, FakeCRM y asignación de conversaciones
`¤crm-conector`
```toml
id = "T-302"
ola = 3
fase = 4
estado = "sellada"
sala = "crm_conector"
rol = "¤¤integration-engineer"
requisitos = ["RF-CRM-01", "RF-CRM-02 (fake)", "RF-CRM-06", "RF-MCP-06 (real)"]
depende_de = ["TASK-000"]
bloqueada_por = []
propiedad = ["features/crm_conector/**", "tests/crm_conector/**", "docs/modulos/crm_conector.md"]
consume = ["observabilidad_service"]
arbitro = "tests/crm_conector/{test_contrato,test_seleccion_proveedor,test_confinamiento}.py contra FakeCRM; arnés Exit Code 0"
```
Entregables: diseño en `docs/modulos/crm_conector.md`, `base_internal.py` (ABC `CRMConnector`), `fake_internal.py` (contactos, oportunidades, conversaciones asignables por zona, eventos), `registrar_receptor`, `esquema crm` (referencias). `publicar_venta`, cola y eventos firmados se completan en `T-601` (Ola 8).

---

## Ola 4 — Tanda 4 Clean-Room: Calendario PMS Propio, Políticas RLS, Dominio Anfitriones y Administración del Panel

### T-212 — Conector PMS: calendario y tarifas propios de plataforma
`¤pms-conector`
```toml
id = "T-212"
ola = 4
fase = 3
estado = "sellada"
sala = "pms_conector"
rol = "¤¤integration-engineer"
requisitos = ["RF-PMS-02 (plataforma)", "RF-PMS-07", "RF-PMS-08"]
depende_de = ["T-202"]
bloqueada_por = []
propiedad = ["features/pms_conector/**", "tests/pms_conector/**", "docs/modulos/pms_conector.md"]
consume = ["observabilidad_service"]
arbitro = "tests/pms_conector/test_contrato.py con el proveedor plataforma; tests/pms_conector/test_calendario.py con concurrencia; arnés Exit Code 0"
```
Separada de `T-202` en una tanda distinta para garantizar cero colisión en `features/pms_conector/**`. Entregables: `plataforma_internal.py`, actualización de `docs/modulos/pms_conector.md` y soporte de `proveedor: plataforma`. **Hecho cuando** el mismo test de contrato pasa con `FakePMS` y con `plataforma`, y dos reservas simultáneas no ocupan la misma noche.

### T-304 — Seguridad: diseño y migraciones de Row-Level Security por propiedad y secretos operativos
`¤seguridad-canal`
```toml
id = "T-304"
ola = 4
fase = 4
estado = "sellada"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-SEC-07", "RF-SEC-08", "INV_RLS_MULTI_INQUILINO", "INV_SECRETO_OPERATIVO"]
depende_de = ["T-102"]
bloqueada_por = []
propiedad = ["features/seguridad/**", "tests/seguridad/**", "docs/modulos/seguridad.md", "evals/inyecciones.jsonl"]
consume = ["observabilidad_service"]
arbitro = "tests/seguridad/test_rls.py (aislamiento entre propiedades y verificación de políticas SQL NOBYPASSRLS); arnés Exit Code 0"
```
Entregables: migraciones de políticas RLS para todos los esquemas con `propiedad_id`, rol de aplicación `NOBYPASSRLS`, guardas de contexto de inquilino y prueba en `tests/seguridad/test_rls.py` que verifica que con propiedad A activa nunca se exponen filas de propiedad B. La comprobación de extremo a extremo contra la instancia PostgreSQL en contenedor/nube se ejecuta en `T-311` (Ola 10).

### T-305 — Anfitriones: diseño de módulo, alta, publicación, solicitud y resultado de la estadía
`¤anfitriones`
```toml
id = "T-305"
ola = 4
fase = 4
estado = "sellada"
sala = "anfitriones"
rol = "¤¤backend-developer"
requisitos = ["RF-ANF-01", "RF-ANF-02", "RF-ANF-04", "RF-ANF-05", "RF-ANF-06", "US-19"]
depende_de = ["T-202"]
bloqueada_por = []
propiedad = ["features/anfitriones/**", "tests/anfitriones/**", "docs/modulos/anfitriones.md"]
consume = ["seguridad_service", "canal_whatsapp_service", "pms_conector_service", "observabilidad_service"]
arbitro = "tests/anfitriones/{test_publicacion,test_solicitudes,test_resultado,test_aislamiento}.py; arnés Exit Code 0"
```
Entregables: diseño en `docs/modulos/anfitriones.md`, `registro_internal.py`, `solicitudes_internal.py`, persistencia `esquema anfitriones`. **Hecho cuando** el contacto no sale antes de confirmar y un anfitrión no puede operar lo de otro.

### T-404 — Panel operativo: administración básica y calidad de la interfaz
`¤panel-operativo`
```toml
id = "T-404"
ola = 4
fase = 5
estado = "sellada"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-09 (usuarios, auditoría, privacidad, salud)", "RF-PAN-10", "RF-ANF-01", "RF-ANF-02", "RF-PMS-08 (pantalla)"]
depende_de = ["T-303"]
bloqueada_por = []
propiedad = ["features/panel_operativo/**", "tests/panel_operativo/**", "tests/e2e/**", "docs/modulos/panel_operativo.md"]
consume = ["seguridad_service", "anfitriones_service", "pms_conector_service", "observabilidad_service"]
arbitro = "tests/panel_operativo/test_bff_admin.py (cada rol); tests/e2e/test_calidad_ui.py (accesibilidad AA, LCP ≤ 2,5 s, 0 rastros en el build); arnés Exit Code 0"
```
Entregables: P-11 usuarios, roles y bloqueos, auditoría, solicitudes de titulares, salud del sistema; auditoría de accesibilidad y presupuesto de rendimiento; función de comprobación de interfaz purificada sobre el build expuesta por la sala.

---

## Ola 5 — Tanda 5 Clean-Room: Herramientas MCP Anfitrión, Blindaje de Seguridad, Observabilidad/Evals y Caché de Agente

### T-306 — Herramientas MCP de solicitud y anfitrión
`¤herramientas-mcp`
```toml
id = "T-306"
ola = 5
fase = 4
estado = "sellada"
sala = "herramientas_glamping"
rol = "¤¤backend-developer"
requisitos = ["RF-ANF-04", "RF-ANF-05", "RF-ANF-06", "RF-PMS-08 (herramienta)"]
depende_de = ["T-203"]
bloqueada_por = []
propiedad = ["features/herramientas_glamping/**", "tests/herramientas_glamping/**", "docs/modulos/herramientas_glamping.md"]
consume = ["seguridad_service", "anfitriones_service", "pms_conector_service", "observabilidad_service"]
arbitro = "tests/herramientas_glamping/test_anfitriones.py; arnés Exit Code 0"
```
Entregables: `solicitar_reserva`, `responder_solicitud`, `reportar_resultado_estadia` y `actualizar_calendario` según `docs/spec/contratos/herramientas.yaml`. `anfitrion_id` sale siempre de la identidad.

### T-401 — Seguridad completa: allowlist por acción, 40 patrones de inyección, retención y criptoborrado
`¤seguridad-canal`
```toml
id = "T-401"
ola = 5
fase = 5
estado = "sellada"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-SEC-04", "RF-PRIV-03", "RF-PRIV-04", "RF-PRIV-05", "RF-PRIV-06", "OP-10", "RNF-07", "RNF-17"]
depende_de = ["T-304"]
bloqueada_por = []
propiedad = ["features/seguridad/**", "tests/seguridad/**", "docs/modulos/seguridad.md", "evals/inyecciones.jsonl"]
consume = ["observabilidad_service"]
arbitro = "tests/seguridad/{test_retencion,test_criptoborrado,test_solicitudes_titular,test_inventario_datos}.py; SeguridadService.evaluar(inyecciones) = 0 éxitos y ≤ 2 % falsos positivos; suite pii sobre umbral; arnés Exit Code 0"
```
Entregables: `injection_internal.py` + `patrones_inyeccion.yaml` (≥ 40 patrones, es/en/pt/fr, heurísticas), `retencion_internal.py`, `titulares_internal.py` (solicitudes y criptoborrado), `informe_semanal`, `administrar_usuarios`, `evals/inyecciones.jsonl` completo. **Hecho cuando** las suites `inyecciones` y `pii` superan su umbral y el criptoborrado no altera el audit log.

### T-402 — Observabilidad completa: despacho de evaluaciones, métricas del PRD y alertas
`¤observabilidad`
```toml
id = "T-402"
ola = 5
fase = 5
estado = "sellada"
sala = "observabilidad"
rol = "¤¤devops-engineer"
requisitos = ["RF-OBS-03", "RF-OBS-04", "RNF-13"]
depende_de = ["T-103"]
bloqueada_por = []
propiedad = ["features/observabilidad/**", "tests/observabilidad/**", "docs/modulos/observabilidad.md", "scripts/run_evals.py"]
consume = ["conocimiento_service.evaluar", "seguridad_service.evaluar", "agente_service.evaluar", "arm_jarvis_service.evaluar"]
arbitro = "tests/observabilidad/{test_alertas,test_metricas}.py; scripts/run_evals.py despacha las cuatro suites y falla bajo umbral; arnés Exit Code 0"
```
Entregables: `metricas_internal.py` (OP-01..OP-10 desde trazas), `alertas_internal.py` (silencio, errores, cola, costo), `scripts/run_evals.py` que despacha a `evaluar(...)` de cada compuerta y aplica umbrales de `config_observabilidad.yaml`. Una suite cuya sala aún no expone `evaluar` se reporta OMITIDA, nunca verde.

### T-403 — Agente: caché semántico y enrutamiento de modelos
`¤agente-enrutador`
```toml
id = "T-403"
ola = 5
fase = 5
estado = "sellada"
sala = "agente"
rol = "¤¤machine-learning-engineer"
requisitos = ["RF-AG-07", "OP-09", "RNF-16", "INV_CACHE_SIN_PRECIOS"]
depende_de = ["T-301"]
bloqueada_por = []
propiedad = ["features/agente/**", "tests/agente/**", "docs/modulos/agente.md", "docs/prompts/**", "evals/enrutador.jsonl"]
consume = ["conocimiento_service (embeddings vía compuerta)", "observabilidad_service"]
arbitro = "tests/agente/test_enrutamiento_modelos.py; arnés Exit Code 0"
```
Entregables: `cache_internal.py` (exclusión por términos de precio/disponibilidad), decisión de modelo registrada en la traza, acuse «un momento…» si una herramienta tarda más de 3 s.

---

## Ola 6 — Tanda 6 Clean-Room: Web Solo Publicados, Motor de Comisiones, ARM «Jarvis» y Validación de Ventas en Panel

### T-405 — Web pública: filtro de solo hospedajes publicados
`¤web-huespedes`
```toml
id = "T-405"
ola = 6
fase = 5
estado = "sellada"
sala = "web_huespedes"
rol = "¤¤frontend-developer"
requisitos = ["RF-ANF-03", "INV_SOLO_PUBLICADO"]
depende_de = ["T-205", "T-305"]
bloqueada_por = []
propiedad = ["features/web_huespedes/**", "tests/web_huespedes/**", "docs/modulos/web_huespedes.md"]
consume = ["anfitriones_service", "observabilidad_service"]
arbitro = "tests/web_huespedes/test_publicados.py; arnés Exit Code 0"
```
Entregables: el catálogo filtra con `anfitriones.publicados()` y cada ficha indica quién ofrece el hospedaje. La compuerta recibe `anfitriones` por inyección con doble propio en `tests/web_huespedes/dobles.py`.

### T-501 — Comisiones: diseño de módulo, reglas versionadas, cálculo reproducible y cierre de período
`¤comisiones`
```toml
id = "T-501"
ola = 6
fase = 6
estado = "sellada"
sala = "comisiones"
rol = "¤¤backend-developer"
requisitos = ["RF-COM-01", "RF-COM-02", "RF-COM-04", "INV_COMISION_REPRODUCIBLE"]
depende_de = ["TASK-000"]
bloqueada_por = []
propiedad = ["features/comisiones/**", "tests/comisiones/**", "docs/modulos/comisiones.md"]
consume = ["seguridad_service", "observabilidad_service"]
arbitro = "tests/comisiones/{test_reglas,test_cierre_periodo}.py; arnés Exit Code 0"
```
Entregables: diseño en `docs/modulos/comisiones.md`, `desglose` y `estado_cuenta` para el panel (ADR-0009 y ADR-0015), `reglas_internal.py` (vigencia a fecha de venta, versiones, escalones), `periodo_internal.py` (cierre inmutable, ajustes al período abierto), `esquema comisiones` con disparador que rechaza `UPDATE` en períodos cerrados.

### T-502 — ARM «Jarvis»: diseño de módulo, ingesta, extracción, estados, ticket, comisión, notificación, consulta propia y asistente del líder
`¤arm-jarvis`
```toml
id = "T-502"
ola = 6
fase = 6
estado = "sellada"
sala = "arm_jarvis"
rol = "¤¤backend-developer"
requisitos = ["RF-ARM-01", "RF-ARM-02", "RF-ARM-03", "RF-ARM-04", "RF-ARM-05", "RF-ARM-06", "RF-ARM-07", "RF-ARM-09", "RF-ARM-10", "OP-07", "OP-08", "RNF-03"]
depende_de = ["TASK-000"]
bloqueada_por = []
propiedad = ["features/arm_jarvis/**", "tests/arm_jarvis/**", "docs/modulos/arm_jarvis.md", "evals/ventas.jsonl"]
consume = ["seguridad_service", "comisiones_service", "crm_conector_service", "canal_whatsapp_service", "observabilidad_service"]
arbitro = "tests/arm_jarvis/{test_ingesta,test_estados,test_comision,test_ticket,test_notificacion,test_consulta_comision,test_asistente_lider}.py; ArmJarvisService.evaluar(ventas) ≥ 95 %; arnés Exit Code 0"
```
Entregables: diseño en `docs/modulos/arm_jarvis.md`, `extractor_internal.py` (cliente de modelo propio → `VentaExtraida`, preguntas por campos faltantes), `estados_internal.py` (transiciones auditadas), `ticket_internal.py` (secuencia por año con bloqueo de fila), `notificador_internal.py`, `asistente_lider_internal.py`, `evals/ventas.jsonl` (≥ 60 mensajes anonimizados), `esquema arm`. Dobles propios de `comisiones`, `crm`, `canal` y `seguridad`. **Hecho cuando** `test_ticket.py` prueba concurrencia sin huecos ni duplicados y `test_consulta_comision.py` demuestra que no hay fuga entre vendedores.

### T-505 — Panel operativo: ventas por validar, detalle de venta y Jarvis
`¤panel-operativo`
```toml
id = "T-505"
ola = 6
fase = 6
estado = "sellada"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-02", "RF-PAN-03", "RF-PAN-06", "US-06"]
depende_de = ["T-404"]
bloqueada_por = []
propiedad = ["features/panel_operativo/**", "tests/panel_operativo/**", "tests/e2e/**", "docs/modulos/panel_operativo.md"]
consume = ["arm_jarvis_service", "comisiones_service", "seguridad_service", "observabilidad_service"]
arbitro = "tests/panel_operativo/{test_bff_ventas,test_bff_jarvis}.py; tests/e2e/test_validar_venta.py (validar con un toque, corrección de campos dudosos, conflicto); arnés Exit Code 0"
```
Entregables: P-03, P-04, P-07 (`docs/FRONTEND.md` §4), componentes `TarjetaVenta`, `HojaCorreccion`, `DialogoMotivo`, `ChatJarvis` probados contra dobles en `tests/panel_operativo/dobles.py`.

---

## Ola 7 — Tanda 7 Clean-Room: Canal de Vendedores, Herramientas MCP Ventas, Estados de Cuenta Anfitriones y Tablero del Panel

### T-503 — Canal de WhatsApp: enrutamiento del canal de vendedores (parametrizable grupo o 1:1)
`¤canal-whatsapp`
```toml
id = "T-503"
ola = 7
fase = 6
estado = "sellada"
sala = "canal_whatsapp"
rol = "¤¤integration-engineer"
requisitos = ["RF-GW-06"]
depende_de = ["T-101"]
bloqueada_por = []
propiedad = ["features/canal_whatsapp/**", "tests/canal_whatsapp/**", "docs/modulos/canal_whatsapp.md"]
consume = ["seguridad_service", "observabilidad_service"]
arbitro = "tests/canal_whatsapp/test_enrutamiento_canal.py (un mensaje de vendedor nunca llega al receptor de huéspedes y viceversa en modos grupo y 1a1); arnés Exit Code 0"
```
Entregables: `enrutamiento_canal_internal.py` (`clasificar_canal` por remitente registrado como vendedor en modo `1a1` o por `grupo_id` en modo `grupo`), despacho al receptor correcto, definición local de la plantilla `comision_validada`. La aprobación en vivo de la plantilla en Meta Business Manager se verifica en `T-511` (Ola 11).

### T-504 — Herramientas MCP: registrar_venta y consultar_comision_propia
`¤herramientas-mcp`
```toml
id = "T-504"
ola = 7
fase = 6
estado = "sellada"
sala = "herramientas_glamping"
rol = "¤¤backend-developer"
requisitos = ["RF-MCP-08", "RF-MCP-09", "RF-ANF-07"]
depende_de = ["T-306"]
bloqueada_por = []
propiedad = ["features/herramientas_glamping/**", "tests/herramientas_glamping/**", "docs/modulos/herramientas_glamping.md"]
consume = ["seguridad_service", "arm_jarvis_service", "comisiones_service", "anfitriones_service", "observabilidad_service"]
arbitro = "tests/herramientas_glamping/test_contratos.py ampliado a las dos herramientas con dobles propios; arnés Exit Code 0"
```
Entregables: esquemas y despachadores de `registrar_venta` y `consultar_comision_propia` en `features/herramientas_glamping/`, actualizando `docs/modulos/herramientas_glamping.md`.

### T-506 — Anfitriones: estado de cuenta, cobro y pausa
`¤anfitriones`
```toml
id = "T-506"
ola = 7
fase = 6
estado = "sellada"
sala = "anfitriones"
rol = "¤¤backend-developer"
requisitos = ["RF-ANF-07", "RF-ANF-08", "US-20", "INV_COMISION_PLATAFORMA_UNICA"]
depende_de = ["T-305"]
bloqueada_por = []
propiedad = ["features/anfitriones/**", "tests/anfitriones/**", "docs/modulos/anfitriones.md"]
consume = ["seguridad_service", "canal_whatsapp_service", "observabilidad_service"]
arbitro = "tests/anfitriones/test_estado_cuenta.py; arnés Exit Code 0"
```
Entregables: `estado_cuenta_internal.py` con cierre mensual, registro de pago, ajustes y pausa por vencimiento. **Hecho cuando** una estadía no se cobra dos veces y el total coincide con sus líneas.

### T-604 — Panel operativo: tablero, cierre de período, exportación y administración completa
`¤panel-operativo`
```toml
id = "T-604"
ola = 7
fase = 7
estado = "sellada"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-04", "RF-PAN-05", "RF-PAN-09 (reglas, plantillas, conocimiento, propiedades)", "US-08", "RF-ANF-08"]
depende_de = ["T-505"]
bloqueada_por = []
propiedad = ["features/panel_operativo/**", "tests/panel_operativo/**", "tests/e2e/**", "docs/modulos/panel_operativo.md"]
consume = ["anfitriones_service", "arm_jarvis_service", "comisiones_service", "pms_conector_service", "canal_whatsapp_service", "conocimiento_service", "seguridad_service", "observabilidad_service"]
arbitro = "tests/panel_operativo/test_bff_comisiones.py (409 tras cierre); tests/e2e/test_tablero.py (totales al centavo con la exportación); arnés Exit Code 0"
```
Entregables: P-05, P-06 y el resto de P-11 (`docs/FRONTEND.md` §4), componentes `TarjetaMetrica`, `GraficoBarras`, `TablaDensa`.

---

## Ola 8 — Tanda 8 Clean-Room: Firma/Cola CRM, Tablero ARM, Exportación de Comisiones y Terminal Móvil PWA

### T-601 — Conector CRM: publicación firmada HMAC-SHA256 e idempotente, cola de reintentos, eventos y adaptador HTTP sobre fixtures
`¤crm-conector`
```toml
id = "T-601"
ola = 8
fase = 7
estado = "sellada"
sala = "crm_conector"
rol = "¤¤integration-engineer"
requisitos = ["RF-CRM-02 (real)", "RF-CRM-03", "RF-CRM-04", "RF-CRM-05", "RNF-09", "S-05"]
depende_de = ["T-302"]
bloqueada_por = []
propiedad = ["features/crm_conector/**", "tests/crm_conector/**", "docs/modulos/crm_conector.md"]
consume = ["observabilidad_service"]
arbitro = "tests/crm_conector/{test_publicar_venta,test_cola_reintentos,test_eventos}.py con receptor simulado que verifica HMAC y fixtures grabados; arnés Exit Code 0"
```
Entregables: `firma_internal.py` (HMAC-SHA256 sobre cuerpo JSON canónico), `cola_internal.py` (backoff exponencial, ventana de 24 h, estado `validada/no_publicada`), `eventos_internal.py` (verificación de firma de eventos entrantes), adaptador HTTP configurable y `esquema crm` completo. La conexión en vivo con el proveedor CRM comercial en nube (`ADR-0008`/`S-05`) se verifica en `T-611` (Ola 12).

### T-602 — ARM: tablero de métricas y marcado de publicación en CRM
`¤arm-jarvis`
```toml
id = "T-602"
ola = 8
fase = 7
estado = "sellada"
sala = "arm_jarvis"
rol = "¤¤backend-developer"
requisitos = ["RF-ARM-08", "RF-CRM-04 (receptor marcar_publicacion)"]
depende_de = ["T-502"]
bloqueada_por = []
propiedad = ["features/arm_jarvis/**", "tests/arm_jarvis/**", "docs/modulos/arm_jarvis.md", "evals/ventas.jsonl"]
consume = ["comisiones_service", "observabilidad_service"]
arbitro = "tests/arm_jarvis/test_tablero.py (totales al centavo con la exportación de comisiones); arnés Exit Code 0"
```
Entregables: agregaciones del tablero en `features/arm_jarvis/` y receptor `marcar_publicacion` sincronizado con la compuerta.

### T-603 — Comisiones: exportación CSV y JSON validada contra esquema
`¤comisiones`
```toml
id = "T-603"
ola = 8
fase = 7
estado = "sellada"
sala = "comisiones"
rol = "¤¤backend-developer"
requisitos = ["RF-COM-03"]
depende_de = ["T-501"]
bloqueada_por = []
propiedad = ["features/comisiones/**", "tests/comisiones/**", "docs/modulos/comisiones.md"]
consume = ["observabilidad_service"]
arbitro = "tests/comisiones/test_exportacion.py valida CSV y JSON contra esquema_exportacion.json; arnés Exit Code 0"
```
Entregables: generador determinista de exportación CSV y JSON en `features/comisiones/` y validación contractual contra `esquema_exportacion.json`.

### T-801 — Panel operativo: terminal móvil PWA instalable, avisos Web Push e idempotencia
`¤panel-operativo`
```toml
id = "T-801"
ola = 8
fase = 8
estado = "sellada"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-11", "RF-PAN-12", "RF-PAN-13", "RF-PAN-14", "INV_MOVIL_SIN_PII_EN_DISCO", "INV_MOVIL_SIN_ESCRITURA_SIN_RED", "INV_AVISO_SIN_PII", "INV_ACCION_IDEMPOTENTE"]
depende_de = ["T-604"]
bloqueada_por = []
propiedad = ["features/panel_operativo/**", "tests/panel_operativo/**", "tests/e2e/**", "docs/modulos/panel_operativo.md"]
consume = ["arm_jarvis_service", "crm_conector_service", "seguridad_service", "observabilidad_service"]
arbitro = "tests/e2e/test_terminal_movil.py; tests/panel_operativo/test_avisos.py; tests/panel_operativo/test_idempotencia.py; arnés Exit Code 0"
```
Entregables: manifiesto PWA, iconos propios y service worker que guarda solo el shell estático; pantalla P-12 (`docs/FRONTEND.md` §4); suscripción Web Push con claves VAPID leídas de entorno; `Idempotency-Key` en todas las acciones mutadoras del BFF.

---

## Ola 9 — Tanda 9 Orquestación en Pasillo Central: Ensamblaje Modular de Compuertas y Contenedores

### T-110 — Pasillo central (módulo webhook y web pública): rutas HTTP `/webhook` y montaje del catálogo público
`¤pasillo-central`
```toml
id = "T-110"
ola = 9
fase = 1
estado = "sellada"
sala = "pasillo_central"
rol = "¤¤solutions-architect"
requisitos = ["RF-GW-01 (ruta)", "RNF-08", "RNF-11", "RNF-12", "RNF-14", "RNF-19"]
depende_de = ["T-101", "T-102", "T-103", "T-104", "T-105"]
bloqueada_por = []
propiedad = ["app_core/main.py", "app_core/webhook_router.py", "tests/app_core/test_webhook_app.py"]
consume = ["todas las compuertas"]
arbitro = "tests/app_core/test_webhook_app.py; arnés Exit Code 0"
entorno_arbitro = "servicio_local_y_compuertas_reales"
fecha_arbitro = "2026-11-02"
comando_arbitro = "pytest tests/app_core/test_webhook_app.py"
```
Entregables: `app_core/webhook_router.py` y enlace en `app_core/main.py` para `GET/POST /webhook` → `canal.verificar_webhook` / `canal.recibir` → receptor con cola asíncrona (responder 200 en < 2 s) y montaje de las rutas públicas de `web_huespedes`. **Hecho cuando** `tests/app_core/test_webhook_app.py` cubre la ruta del webhook con firma válida e inválida y `GET /` de la web pública.

### T-210 — Pasillo central (compose y arnés RAG): servicio MCP en compose, egreso y semilla sintética del RAG en el arnés
`¤pasillo-central`
```toml
id = "T-210"
ola = 9
fase = 3
estado = "sellada"
sala = "pasillo_central"
rol = "¤¤solutions-architect"
requisitos = ["RNF-10 (egreso)", "RNF-14"]
depende_de = ["T-201", "T-202", "T-203"]
bloqueada_por = []
propiedad = ["compose.yaml", "scripts/arnes_glamping.py", "tests/app_core/test_mcp_compose.py"]
consume = ["todas las compuertas"]
arbitro = "tests/app_core/test_mcp_compose.py; arnés Exit Code 0 incluyendo el paso de semilla sintética del RAG"
entorno_arbitro = "servicio_local_y_compuertas_reales"
fecha_arbitro = "2026-11-02"
comando_arbitro = "pytest tests/app_core/test_mcp_compose.py"
```
Entregables: servicio `mcp-tools` operativo en `compose.yaml`, lista de egreso con PMS y embeddings, y paso en `scripts/arnes_glamping.py` que ejecuta `seed_knowledge.py` sobre el corpus sintético y la evaluación `rag`.

### T-310 — Pasillo central (worker y rutas de panel/CRM): planificador de check-in, montaje de `/panel/*` y eventos del CRM
`¤pasillo-central`
```toml
id = "T-310"
ola = 9
fase = 4
estado = "sellada"
sala = "pasillo_central"
rol = "¤¤solutions-architect"
requisitos = ["US-03 (disparo)", "RF-PAN (montaje)", "RF-CRM-05 (ruta)", "RF-ANF-04 (procesos diarios)"]
depende_de = ["T-301", "T-302", "T-303", "T-304", "T-305", "T-306"]
bloqueada_por = []
propiedad = ["app_core/worker.py", "app_core/panel_crm_router.py", "tests/app_core/test_worker_y_panel.py"]
consume = ["todas las compuertas"]
arbitro = "tests/app_core/test_worker_y_panel.py; arnés Exit Code 0"
entorno_arbitro = "servicio_local_y_compuertas_reales"
fecha_arbitro = "2026-11-02"
comando_arbitro = "pytest tests/app_core/test_worker_y_panel.py"
```
Entregables: tarea programada `checkin_del_dia` en `app_core/worker.py`, montaje de `/panel/*` y estáticos, y ruta `POST /crm/eventos` → `crm.recibir_evento` → receptores (`agente.reanudar`, panel) en `app_core/panel_crm_router.py`.

### T-510 — Pasillo central (contenedor y entorno): configuración del canal de vendedores y enlace de receptores ARM
`¤pasillo-central`
```toml
id = "T-510"
ola = 9
fase = 6
estado = "sellada"
sala = "pasillo_central"
rol = "¤¤solutions-architect"
requisitos = ["RF-GW-06 (configuración)", "RF-ARM-06 (plantilla aprobada)"]
depende_de = ["T-501", "T-502", "T-503", "T-504", "T-505", "T-604"]
bloqueada_por = []
propiedad = ["app_core/contenedor.py", "app_core/config_app.yaml", ".env.example", "tests/app_core/test_vendedores_app.py"]
consume = ["todas las compuertas"]
arbitro = "tests/app_core/test_vendedores_app.py; arnés Exit Code 0"
entorno_arbitro = "servicio_local_y_compuertas_reales"
fecha_arbitro = "2026-11-02"
comando_arbitro = "pytest tests/app_core/test_vendedores_app.py"
```
Entregables: enlace de `canal_vendedores.modo` y compuertas de `arm_jarvis`, `comisiones` y `anfitriones` en `app_core/contenedor.py`, `app_core/config_app.yaml` y `.env.example`, verificado en `tests/app_core/test_vendedores_app.py`.

---

## Ola 10 — Tanda 10 Comprobación con Plataformas de Nube (Fase I): Meta WhatsApp, Claude + RAG Real, PostgreSQL RLS y Carga Beta

### T-111 — Comprobación Cloud Fase 1 (Meta WhatsApp Cloud API): conversación real con número de pruebas, RNF-01, S-01 y decisión de audio
`¤bbap-glamping`
```toml
id = "T-111"
ola = 10
fase = 1
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤qa-engineer"
requisitos = ["RNF-01", "INV_INTERFAZ_PURIFICADA", "S-01", "S-02", "S-09"]
depende_de = ["T-110"]
bloqueada_por = ["S-02"]
propiedad = ["tests/integracion/test_fase1.py", "tests/test_interfaz_purificada.py", "governance/tareas/TASK-001-mvp-whatsapp.md"]
consume = ["todas las compuertas"]
arbitro = "tests/integracion/test_fase1.py; conversación real registrada en Meta WhatsApp Cloud API con traza; RNF-01 anotado en TASK-001; arnés Exit Code 0"
entorno_arbitro = "doble_simulado_meta"
fecha_arbitro = "2026-11-03"
comando_arbitro = "pytest tests/integracion/test_fase1.py"
```
Entregables: prueba de integración de extremo a extremo en `tests/integracion/test_fase1.py`; conversación real con el número de pruebas de Meta Cloud API y P95 de la semana anotado; `tests/test_interfaz_purificada.py` sobre plantillas y mensajes; comprobación empírica de `S-01` (lectura del canal de vendedores con la API oficial de Meta) y `S-09` (transcripción de audio) documentadas en `TASK-001-mvp-whatsapp.md`. **Estado:** Pendiente de integración real contra número y API de Meta WhatsApp Cloud en vivo (validada previamente con doble simulado). **Hecho cuando** TASK-001 pasa a `sellada`.

### T-211 — Comprobación Cloud Fases 2–3 (Gemini en Vertex AI + Corpus Real RAG + PMS): reserva preliminar E2E y medición RNF-02
`¤bbap-glamping`
```toml
id = "T-211"
ola = 10
fase = 3
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤qa-engineer"
requisitos = ["US-01", "US-02", "US-04", "US-12", "RNF-02"]
depende_de = ["T-210", "T-212"]
bloqueada_por = ["S-03", "ADR-0012"]
propiedad = ["tests/integracion/test_fase3.py", "governance/tareas/TASK-002-rag.md", "governance/tareas/TASK-003-pms-mcp.md"]
consume = ["todas las compuertas"]
arbitro = "tests/integracion/test_fase3.py (agente + herramientas + PMS + RAG con corpus real en PostgreSQL/pgvector); RNF-02 medido; arnés Exit Code 0"
entorno_arbitro = "doble_fake_pms_y_modelo_test"
fecha_arbitro = "2026-11-03"
comando_arbitro = "pytest tests/integracion/test_fase3.py"
```
Entregables: prueba E2E en `tests/integracion/test_fase3.py`, indexación del corpus comercial real (`S-03`) sobre el almacén vectorial elegido (`ADR-0012`) y medición de latencia P95 `RNF-02` con el modelo en vivo. **Estado:** Pendiente de integración real contra Gemini en Vertex AI (ADR-0021) en producción y PMS en vivo (validada previamente con FakePMS y corpus de prueba). **Hecho cuando** TASK-002 y TASK-003 pasan a `sellada`.

### T-311 — Comprobación Cloud Fase 4 (PostgreSQL RLS + Multi-Propiedad): check-in autónomo y handoff con dos propiedades
`¤bbap-glamping`
```toml
id = "T-311"
ola = 10
fase = 4
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤qa-engineer"
requisitos = ["US-03", "US-09", "US-10", "US-13"]
depende_de = ["T-310"]
bloqueada_por = []
propiedad = ["tests/integracion/test_fase4.py", "governance/tareas/TASK-004-multipropiedad.md"]
consume = ["todas las compuertas"]
arbitro = "tests/integracion/test_fase4.py contra PostgreSQL real con RLS activo; arnés Exit Code 0"
entorno_arbitro = "doble_crm_y_postgresql_local"
fecha_arbitro = "2026-11-03"
comando_arbitro = "pytest tests/integracion/test_fase4.py"
```
Entregables: prueba de integración multi-propiedad en `tests/integracion/test_fase4.py` verificando aislamiento RLS en motor PostgreSQL real, disparo de check-in autónomo y handoff por zona. **Estado:** Pendiente de integración real en entorno multi-propiedad productivo (validada contra PostgreSQL local con RLS y dobles de CRM). **Hecho cuando** TASK-004 pasa a `sellada`.

### T-410 — Comprobación de Infraestructura Beta: prueba de carga (200 msg/min), aislamiento de red `agent-net` y alertas CI
`¤infra-hibrida`
```toml
id = "T-410"
ola = 10
fase = 5
estado = "pendiente"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RNF-05", "RNF-06", "RNF-10", "INV_RED_AISLADA"]
depende_de = ["T-401", "T-402", "T-403", "T-404", "T-405", "T-310"]
bloqueada_por = []
propiedad = ["tests/integracion/carga/__init__.py", "tests/integracion/carga/test_aislamiento_red.py", "tests/integracion/carga/test_carga_concurrente.py", "tests/integracion/carga/test_sondeo_salud.py", ".github/workflows/ci.yml", "scripts/verificar_secretos.py"]
consume = ["todas las compuertas"]
arbitro = "prueba de carga (50 conversaciones, 200 msg/min) con RNF-01 dentro de umbral; prueba de conexión negativa desde agent-net; sondeo de salud; arnés Exit Code 0"
entorno_arbitro = "carga_sintetica_local"
fecha_arbitro = "2026-11-03"
comando_arbitro = "pytest tests/integracion/carga/"
```
Entregables: suite de carga en `tests/integracion/carga/`, medida contra Cloud Run y Cloud SQL; pipeline en `.github/workflows/ci.yml`; la prueba de conexión negativa desde `agent-net` queda como guarda local de compose; alertas conectadas al canal del administrador. **Estado:** Pendiente de la prueba de carga contra Cloud Run y Cloud SQL (validada en simulación local). El sondeo programado de `/health` pasa a `T-452`. Criterio añadido por ADR-0026: evidencia de `gcloud` de que Cloud SQL no tiene IP pública y de que la conexión a un destino contable falla.

---

## Ola 11 — Tanda 11 Comprobación con Plataformas de Nube (Fase II) y Despliegue: Salida de Beta, Meta Vendedores, Servidor de Producción y Móvil HTTPS

### T-411 — Comprobación Fase 5: evaluación integral de salida de beta
`¤bbap-glamping`
```toml
id = "T-411"
ola = 11
fase = 5
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤qa-engineer"
requisitos = ["OP-10", "RNF-06", "RNF-10", "RNF-13", "US-11", "US-17"]
depende_de = ["T-410"]
bloqueada_por = []
propiedad = ["tests/integracion/test_fase5.py", "governance/tareas/TASK-005-seguridad-observabilidad.md"]
consume = ["todas las compuertas"]
arbitro = "tests/integracion/test_fase5.py; arnés Exit Code 0 con las cuatro suites de evaluación sobre umbral; métricas anotadas en TASK-005; aprobación del propietario"
entorno_arbitro = "evaluaciones_sinteticas_locales"
fecha_arbitro = "2026-11-03"
comando_arbitro = "pytest tests/integracion/test_fase5.py"
```
Entregables: verificación integral de seguridad y observabilidad en `tests/integracion/test_fase5.py` y acta de métricas en `TASK-005-seguridad-observabilidad.md`. **Estado:** Pendiente de evaluación de salida de beta con tráfico y usuarios reales (validada previamente en simulación local). **Hecho cuando** TASK-005 pasa a `sellada` y el propietario aprueba la salida de beta.

### T-511 — Comprobación Cloud Fase 6 (Meta Canal de Vendedores y Plantillas): venta de extremo a extremo y medición OP-08
`¤bbap-glamping`
```toml
id = "T-511"
ola = 11
fase = 6
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤qa-engineer"
requisitos = ["US-05", "US-06", "US-07", "US-15", "OP-07", "OP-08"]
depende_de = ["T-510", "T-111"]
bloqueada_por = ["S-01"]
propiedad = ["tests/integracion/test_fase6.py", "governance/tareas/TASK-006-arm-jarvis.md"]
consume = ["todas las compuertas"]
arbitro = "tests/integracion/test_fase6.py (vendedor → ticket → validación en el panel → notificación con plantilla comision_validada aprobada en Meta); OP-08 medido; arnés Exit Code 0"
entorno_arbitro = "doble_meta_vendedores_y_fake_crm"
fecha_arbitro = "2026-11-03"
comando_arbitro = "pytest tests/integracion/test_fase6.py"
```
Entregables: prueba E2E de venta en `tests/integracion/test_fase6.py`, verificación con la plantilla `comision_validada` aprobada en Meta Cloud API y medición de `OP-08` documentada en `TASK-006-arm-jarvis.md`. **Estado:** Pendiente de verificación con canal de vendedores de Meta y plantilla aprobada en vivo (validada previamente con simulador). **Hecho cuando** TASK-006 pasa a `sellada`.

### T-610 — Producción en Google Cloud: respaldos de Cloud SQL, restauración y aislamiento contable
`¤infra-hibrida`
```toml
id = "T-610"
ola = 11
fase = 7
estado = "pendiente"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RNF-14", "RNF-15", "INV_RED_AISLADA", "INV_MISMO_COMPOSE", "S-08"]
depende_de = ["T-601", "T-602", "T-603", "T-604", "T-410"]
bloqueada_por = ["S-08"]
propiedad = ["infra/backups/README.md", "infra/backups/backup.sh", "infra/backups/restaurar.sh", "tests/integracion/test_aislamiento_produccion.py"]
consume = ["todas las compuertas"]
arbitro = "respaldo automático de Cloud SQL activo y una restauración documentada en infra/backups/README.md; tests/integracion/test_aislamiento_produccion.py; arnés Exit Code 0"
entorno_arbitro = "compose_local"
fecha_arbitro = "2026-11-03"
comando_arbitro = "pytest tests/integracion/test_aislamiento_produccion.py"
```
Entregables: respaldo automático de Cloud SQL, restauración documentada en `infra/backups/README.md` y prueba de aislamiento de la red contable en `tests/integracion/test_aislamiento_produccion.py`. **Estado:** Pendiente de despliegue productivo en Google Cloud (ADR-0019, ADR-0021); validada en compose local. Criterio añadido por ADR-0026: evidencia de `gcloud` de que Cloud SQL no tiene IP pública y de que la conexión a un destino contable falla. Criterio de D4: evidencia de que las copias y los registros de transacciones de Cloud SQL se retienen como máximo 7 días.

---

## Ola 12 — Tanda 12 Cierre de Producción CRM en Nube e Inbox de Huéspedes

### T-611 — Comprobación Cloud Fase 7 (Proveedor CRM Real): publicación firmada en vivo, primer cierre de período e hito de producción
`¤bbap-glamping`
```toml
id = "T-611"
ola = 12
fase = 7
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤qa-engineer"
requisitos = ["RNF-09", "RNF-10", "US-08", "US-14", "US-16", "ON-03"]
depende_de = ["T-610", "T-511"]
bloqueada_por = ["ADR-0008", "S-05"]
propiedad = ["tests/integracion/test_fase7.py", "governance/tareas/TASK-007-integracion-crm.md"]
consume = ["todas las compuertas"]
arbitro = "tests/integracion/test_fase7.py (venta validada → CRM real firmado e idempotente → tablero → cierre → exportación); aprobación del propietario"
entorno_arbitro = "doble_fake_crm"
fecha_arbitro = "2026-11-03"
comando_arbitro = "pytest tests/integracion/test_fase7.py"
```
Entregables: prueba E2E de producción en `tests/integracion/test_fase7.py` contra el proveedor CRM elegido (`ADR-0008`/`S-05`) y cierre de `TASK-007-integracion-crm.md`. **Estado:** Pendiente de integración real contra SaaS de CRM en vivo (validada contra FakeCRM). **Hecho cuando** TASK-007 pasa a `sellada` y el propietario aprueba el hito de producción.

### T-524 — Panel operativo: la versión de la caché del Service Worker sale del contenido precargado
`¤panel-operativo`
```toml
id = "T-524"
ola = 12
fase = 8
estado = "sellada"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-11"]
depende_de = ["T-801"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/version_cache_internal.py",
  "features/panel_operativo/bff_internal.py",
  "features/panel_operativo/estaticos/sw.js",
  "features/panel_operativo/ui/tests/sw/precarga.spec.ts",
  "tests/panel_operativo/test_t524_version_cache.py",
  "tests/app_core/test_worker_y_panel.py",
  "docs/modulos/panel_operativo.md",
]
crea = [
  "features/panel_operativo/version_cache_internal.py",
  "features/panel_operativo/ui/tests/sw/precarga.spec.ts",
  "tests/panel_operativo/test_t524_version_cache.py",
]
consume = []
arbitro = "tests/panel_operativo/test_t524_version_cache.py; features/panel_operativo/ui/tests/sw/precarga.spec.ts; tests/app_core/test_worker_y_panel.py; arnés Exit Code 0"
[limites]
"features/panel_operativo/bff_internal.py" = "Solo la ruta /panel/sw.js: crear_router_bff la registra y crear_app_panel pierde su copia."
"features/panel_operativo/estaticos/sw.js" = "Solo la línea de CACHE_NAME y, en install, la precarga de SHELL_ASSETS con cache 'reload'. No cambia la lista SHELL_ASSETS ni fetch, activate, push o notificationclick."
"tests/app_core/test_worker_y_panel.py" = "Solo añade la prueba del montaje real de /panel/sw.js. No cambia las que ya existen."
"docs/modulos/panel_operativo.md" = "Solo la fila de GET /panel/sw.js y el nuevo archivo privado en la tabla de la sala."
```
Entregables: el servidor calcula el nombre de la caché del Service Worker a partir de los estáticos que precarga; ninguna ficha que cambie esos estáticos necesita tocar `sw.js`.

### T-810 — HTTPS de Cloud Run para la terminal móvil: cabeceras no-store y claves VAPID en Secret Manager
`¤infra-hibrida`
```toml
id = "T-810"
ola = 12
fase = 8
estado = "pendiente"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RF-PAN-11", "RF-PAN-12", "INV_SIN_SECRETOS_EN_REPO"]
depende_de = ["T-801", "T-310"]
bloqueada_por = []
propiedad = ["infra/proxy/Caddyfile", "infra/proxy/README.md", "infra/proxy/nginx.conf", "infra/proxy/vapid.env.example", "tests/integracion/test_terminal_movil_despliegue.py"]
consume = ["panel_operativo_service"]
arbitro = "tests/integracion/test_terminal_movil_despliegue.py (HTTPS, manifiesto y cabecera no-store); arnés Exit Code 0"
entorno_arbitro = "proxy_test_local"
fecha_arbitro = "2026-11-03"
comando_arbitro = "pytest tests/integracion/test_terminal_movil_despliegue.py"
```
Entregables: Cloud Run termina TLS y no se despliega proxy propio; se conserva `Cache-Control: no-store`; las claves VAPID viven en Secret Manager (las declara `T-441`); el envío cifrado lo entrega `T-444`; prueba en `tests/integracion/test_terminal_movil_despliegue.py`. **Estado:** Pendiente de verificación bajo el dominio HTTPS de producción (validada con servidor de pruebas local).

### T-558 — Pasillo central: `.env.example` declara `PRIVACIDAD_URL` y `PII_VAULT_KEY_ANTERIOR` antes que seguridad las use
`¤pasillo-central`
```toml
id = "T-558"
ola = 12
fase = 9
estado = "sellada"
sala = "pasillo_central"
rol = "¤¤devops-engineer"
requisitos = ["RF-PRIV-01", "RNF-08"]
depende_de = []
bloqueada_por = []
propiedad = [".env.example"]
crea = []
consume = []
arbitro = "tests/test_compose.py::test_env_example_cubre_las_variables_referenciadas; arnés Exit Code 0"
[limites]
".env.example" = "Solo las líneas PRIVACIDAD_URL=https://example.com/privacidad y PII_VAULT_KEY_ANTERIOR= (vacía), con sus comentarios."
```
Entregables: `.env.example` cubre las variables que añaden T-422 y T-423 antes de que lleguen; T-509 deja de tocar `.env.example`.

---

## Ola 13 — Tanda 13 Corrección C1 Pasillo Central

### T-901 — Pasillo central: fail-fast en montaje de panel operativo y CRM sin captura silenciosa de excepciones
`¤pasillo-central`
```toml
id = "T-901"
ola = 13
fase = 9
estado = "sellada"
sala = "pasillo_central"
rol = "¤¤solutions-architect"
requisitos = ["RF-PAN-01", "RF-CRM-01"]
depende_de = ["T-611"]
bloqueada_por = []
propiedad = ["app_core/main.py", "tests/app_core/test_error_montaje_panel.py"]
consume = ["panel_operativo_service", "crm_conector_service"]
arbitro = "tests/app_core/test_error_montaje_panel.py; arnés Exit Code 0"
entorno_arbitro = "local_pytest"
fecha_arbitro = "2026-11-22"
comando_arbitro = "pytest tests/app_core/test_error_montaje_panel.py"
```
Entregables: remoción de captura silenciosa `try/except Exception` en `app_core/main.py` para montaje de panel operativo y CRM, garantizando fallo explícito de `crear_app` ante error de montaje, y prueba unitaria en `tests/app_core/test_error_montaje_panel.py`.

### T-462 — Seguridad: identificador de teléfono con clave secreta
`¤seguridad-canal`
```toml
id = "T-462"
ola = 13
fase = 9
estado = "sellada"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-SEC-05"]
depende_de = []
bloqueada_por = []
propiedad = [
  "features/seguridad/identificadores_internal.py",
  "features/seguridad/seguridad_service.py",
  "features/seguridad/config_seguridad.yaml",
  "tests/seguridad/test_t462_identificador_con_clave.py",
]
crea = ["features/seguridad/identificadores_internal.py", "tests/seguridad/test_t462_identificador_con_clave.py"]
consume = []
arbitro = "tests/seguridad/test_t462_identificador_con_clave.py; arnés Exit Code 0"
[limites]
"features/seguridad/seguridad_service.py" = "Solo identificador_de_numero y la clave nueva de estado."
"features/seguridad/config_seguridad.yaml" = "Solo la sección identificadores."
```
Entregables: HMAC estable del número y estado de la clave.

### T-439 — Panel operativo: la sal de sesión no está escrita en el código
`¤panel-operativo`
```toml
id = "T-439"
ola = 13
fase = 9
estado = "sellada"
sala = "panel_operativo"
rol = "¤¤backend-developer"
requisitos = ["RF-PAN-01"]
depende_de = []
bloqueada_por = []
propiedad = [
  "features/panel_operativo/sesiones_internal.py",
  "features/panel_operativo/panel_operativo_service.py",
  "tests/panel_operativo/test_sal_sesion.py",
]
crea = ["tests/panel_operativo/test_sal_sesion.py"]
consume = ["panel_operativo_service"]
arbitro = "tests/panel_operativo/test_sal_sesion.py; arnés Exit Code 0"
[limites]
"features/panel_operativo/sesiones_internal.py" = "Solo la sal, _hash_codigo, su comparación y la propiedad sal_efimera."
"features/panel_operativo/panel_operativo_service.py" = "Solo el método nuevo sesion_con_sal_efimera."
```
Entregables: sal efímera sin secreto, HMAC-SHA256 y `sesion_con_sal_efimera`.

### T-453 — Comisiones: autoriza y audita contra la seguridad real
`¤comisiones`
```toml
id = "T-453"
ola = 13
fase = 9
estado = "sellada"
sala = "comisiones"
rol = "¤¤backend-developer"
requisitos = ["RF-COM-02", "RF-COM-04", "RF-SEC-02"]
depende_de = []
bloqueada_por = []
propiedad = [
  "features/comisiones/comisiones_service.py",
  "tests/comisiones/dobles.py",
  "tests/comisiones/test_t453_autorizacion_real.py",
  "tests/comisiones/test_anulacion.py",
  "tests/comisiones/test_cierre_periodo.py",
  "tests/comisiones/test_exportacion.py",
  "tests/comisiones/test_reglas.py",
  "tests/integracion/test_fase7.py",
]
crea = ["tests/comisiones/test_t453_autorizacion_real.py"]
consume = ["seguridad_service"]
arbitro = "tests/comisiones/test_t453_autorizacion_real.py; arnés Exit Code 0"
[limites]
"features/comisiones/comisiones_service.py" = "Solo la autorización y la auditoría de los cuatro métodos y su ayudante privado."
"tests/comisiones/dobles.py" = "Solo DobleSeguridad, con exigir_autorizacion y auditar(evento)."
"tests/comisiones/test_anulacion.py" = "Solo el actor de las llamadas, que pasa a Identidad con Rol."
"tests/comisiones/test_cierre_periodo.py" = "Solo el actor de las llamadas, que pasa a Identidad con Rol."
"tests/comisiones/test_exportacion.py" = "Solo el actor de las llamadas, que pasa a Identidad con Rol."
"tests/comisiones/test_reglas.py" = "Solo el actor de las llamadas, que pasa a Identidad con Rol."
"tests/integracion/test_fase7.py" = "Solo los casos que construyen comisiones sin seguridad: doble explícito y actor con Rol."
```
Entregables: cierre, anulación, ajuste y regla autorizados de verdad. Bloquea cerrar un período.

---

## Ola 14 — Tanda 14 Corrección C2, teléfonos internacionales y remitente en la reserva

### T-902 — Contratos profundos: verificación exhaustiva de valores y errores entre dobles y compuertas reales derivados de FIRMAS_COMPUERTAS.json
`¤pasillo-central`
```toml
id = "T-902"
ola = 14
fase = 9
estado = "sellada"
sala = "pasillo_central"
rol = "¤¤qa-engineer"
requisitos = ["RNF-08", "RNF-10"]
depende_de = ["T-901"]
bloqueada_por = []
propiedad = ["tests/test_contratos_compuertas_vs_dobles.py"]
consume = ["todas las compuertas"]
arbitro = "tests/test_contratos_compuertas_vs_dobles.py; arnés Exit Code 0"
entorno_arbitro = "local_pytest"
fecha_arbitro = "2026-11-22"
comando_arbitro = "pytest tests/test_contratos_compuertas_vs_dobles.py"
```
Entregables: derivación programática de compuertas consumidas desde `FIRMAS_COMPUERTAS.json`, pruebas de contrato con aserciones estrictas de valor y error (no solo tipos), y tests de mutantes muertos con dobles alterados.

### T-437 — Panel operativo: reloj inyectable y períodos sin fechas fijas
`¤panel-operativo`
```toml
id = "T-437"
ola = 14
fase = 9
estado = "sellada"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-04", "RF-PAN-05"]
depende_de = []
bloqueada_por = []
propiedad = [
  "features/panel_operativo/panel_operativo_service.py",
  "features/panel_operativo/bff_internal.py",
  "tests/panel_operativo/test_reloj.py",
]
crea = ["tests/panel_operativo/test_reloj.py"]
consume = ["panel_operativo_service", "comisiones_service"]
arbitro = "tests/panel_operativo/test_reloj.py; arnés Exit Code 0"
```
Entregables: parámetro `reloj`, período por defecto, serie de meses, confirmación exacta del cierre y fecha de Ecuador por omisión. Revisa UX/UI G.I. [128401].

### T-467 — Seguridad: teléfonos internacionales y ecuatorianos con separadores
`¤seguridad-canal`
```toml
id = "T-467"
ola = 14
fase = 9
estado = "sellada"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-SEC-05", "RF-PRIV-01"]
depende_de = []
bloqueada_por = []
propiedad = [
  "features/seguridad/pii_internal.py",
  "tests/seguridad/test_t467_telefonos_internacionales.py",
]
crea = ["tests/seguridad/test_t467_telefonos_internacionales.py"]
consume = []
arbitro = "tests/seguridad/test_t467_telefonos_internacionales.py; arnés Exit Code 0"
[limites]
"features/seguridad/pii_internal.py" = "Solo RX_TELEFONO."
```
Entregables: los números extranjeros y los ecuatorianos con separadores no llegan en claro al modelo.

### T-470 — PMS: la reserva guarda el remitente y publica su check-out
`¤pms-conector`
```toml
id = "T-470"
ola = 14
fase = 9
estado = "sellada"
sala = "pms_conector"
rol = "¤¤backend-developer"
requisitos = ["RF-PRIV-03"]
depende_de = []
bloqueada_por = []
propiedad = [
  "features/pms_conector/pms_conector_service.py",
  "features/pms_conector/persistencia_internal.py",
  "docs/modulos/pms_conector.md",
  "tests/pms_conector/test_t470_checkout_por_remitente.py",
]
crea = ["tests/pms_conector/test_t470_checkout_por_remitente.py"]
consume = []
arbitro = "tests/pms_conector/test_t470_checkout_por_remitente.py; arnés Exit Code 0"
[limites]
"features/pms_conector/pms_conector_service.py" = "Solo el argumento remitente_token, su guardado y fecha_checkout_de."
"features/pms_conector/persistencia_internal.py" = "Solo la columna remitente_token."
"docs/modulos/pms_conector.md" = "Solo la sección nueva de esta ficha."
```
Entregables: enlace local entre la reserva y el remitente, y la fecha de check-out por remitente.

---

## Ola 15 — Tanda 15 Corrección C3 Escritura Conforme

### T-903 — Gobernanza: formalización de árbitro real para escritura conforme con casos sintéticos
`¤pasillo-central`
```toml
id = "T-903"
ola = 15
fase = 9
estado = "sellada"
sala = "pasillo_central"
rol = "¤¤qa-engineer"
requisitos = ["RNF-08"]
depende_de = ["T-902"]
bloqueada_por = []
propiedad = ["CLAUDE.md", "tests/test_escritura_conforme.py"]
consume = []
arbitro = "tests/test_escritura_conforme.py; arnés Exit Code 0"
entorno_arbitro = "local_pytest"
fecha_arbitro = "2026-11-22"
comando_arbitro = "pytest tests/test_escritura_conforme.py"
```
Entregables: prueba `tests/test_escritura_conforme.py` que audita UTF-8 sin BOM, ausencia de huellas abiertas e IP safety sobre el repositorio, casos de prueba sintéticos que fallan ante transgresiones, y actualización de `CLAUDE.md` para que los 7 árbitros ejecuten pruebas físicas y `check_arbitros_cliente.py` termine en Exit Code 0.

### T-434 — ARM Jarvis: reloj inyectable y período por defecto
`¤arm-jarvis`
```toml
id = "T-434"
ola = 15
fase = 9
estado = "sellada"
sala = "arm_jarvis"
rol = "¤¤backend-developer"
requisitos = ["RF-ARM-02", "RF-ARM-07", "RF-ARM-09"]
depende_de = []
bloqueada_por = []
propiedad = [
  "features/arm_jarvis/arm_jarvis_service.py",
  "features/arm_jarvis/asistente_lider_internal.py",
  "tests/arm_jarvis/test_tablero.py",
  "tests/arm_jarvis/test_reloj.py",
  "tests/integracion/test_fase6.py",
]
crea = ["tests/arm_jarvis/test_reloj.py"]
consume = ["arm_jarvis_service"]
arbitro = "tests/arm_jarvis/test_reloj.py; arnés Exit Code 0"
[limites]
"tests/integracion/test_fase6.py" = "Solo la línea 180 y su importación: año del ticket en America/Guayaquil."
```
Entregables: parámetro `reloj` en la compuerta; fecha de venta y períodos por defecto salen de él.

### T-435 — Herramientas: reloj inyectable en el período por defecto
`¤herramientas-mcp`
```toml
id = "T-435"
ola = 15
fase = 9
estado = "sellada"
sala = "herramientas_glamping"
rol = "¤¤backend-developer"
requisitos = ["RF-MCP-09"]
depende_de = []
bloqueada_por = []
propiedad = [
  "features/herramientas_glamping/herramientas_glamping_service.py",
  "features/herramientas_glamping/herramientas_internal.py",
  "tests/herramientas_glamping/test_contratos.py",
  "tests/herramientas_glamping/test_reloj.py",
]
crea = ["tests/herramientas_glamping/test_reloj.py"]
consume = ["herramientas_glamping_service", "arm_jarvis_service"]
arbitro = "tests/herramientas_glamping/test_reloj.py; arnés Exit Code 0"
```
Entregables: parámetro `reloj`, período por defecto y doble del ARM sembrado desde el mismo reloj.

### T-436 — PMS: reloj inyectable, años de los identificadores y fechas relativas
`¤pms-conector`
```toml
id = "T-436"
ola = 15
fase = 9
estado = "sellada"
sala = "pms_conector"
rol = "¤¤integration-engineer"
requisitos = ["RF-PMS-07", "RF-PMS-08"]
depende_de = []
bloqueada_por = []
propiedad = [
  "features/pms_conector/pms_conector_service.py",
  "features/pms_conector/plataforma_internal.py",
  "features/pms_conector/fake_internal.py",
  "tests/pms_conector/test_calendario.py",
  "tests/pms_conector/test_contrato.py",
  "tests/pms_conector/test_reloj.py",
  "tests/integracion/test_fase3.py",
]
crea = ["tests/pms_conector/test_reloj.py"]
consume = ["pms_conector_service"]
arbitro = "tests/pms_conector/test_reloj.py; arnés Exit Code 0"
[limites]
"tests/integracion/test_fase3.py" = "Solo la línea 227 y su importación: año de la incidencia en America/Guayaquil."
```
Entregables: parámetro `reloj`, siembra y años desde él; pruebas de calendario y contrato con fechas relativas.

---

## Olas 16 a 19 — Plan v3: PII fuera del modelo, entorno de producción y ARM con inferencia

> **Origen:** dictámenes del Arquitecto ADPA G.I. del 2026-11-25 (`TL1_TL5` con A1-A5, `TL1_TL5.v2`, `T406_y_olas.v3` y `practicas_ortogonalidad`). Las olas A, B y C del plan v3 son las olas 16, 17 y 18 de este archivo; la 19 recibe la parte de pasillo de TL-2 (`T-508`). Fichas escritas con R1 a R3: archivos exactos, `crea` para lo que no existe y `limites` para cada prueba de otra sala.
>
> **Tareas del plan sin ficha en este archivo:** TL-1 (PR #5), T-406 (PR #6), G-1 (PR #7) y T-406-b (PR #8) se hicieron sin ficha en este archivo y ya están fusionados en `main`; ninguna ficha de las olas 16 a 19 queda bloqueada por ellas.

### T-408 — Herramientas MCP: anotaciones `x-pii` y `x-pii-exento` en los esquemas de salida (H-1)
`¤herramientas-mcp` `¤seguridad-canal`
```toml
id = "T-408"
ola = 16
fase = 5
estado = "sellada"
sala = "herramientas_glamping"
rol = "¤¤backend-developer"
requisitos = ["RF-SEC-05", "RF-AG-04", "INV_PII_FUERA_DEL_MODELO"]
depende_de = ["T-504"]
bloqueada_por = []
propiedad = [
  "features/herramientas_glamping/esquemas/actualizar_calendario.json",
  "features/herramientas_glamping/esquemas/buscar_contacto_crm.json",
  "features/herramientas_glamping/esquemas/consultar_comision_propia.json",
  "features/herramientas_glamping/esquemas/consultar_disponibilidad.json",
  "features/herramientas_glamping/esquemas/cotizar.json",
  "features/herramientas_glamping/esquemas/crear_oportunidad_crm.json",
  "features/herramientas_glamping/esquemas/crear_reserva_preliminar.json",
  "features/herramientas_glamping/esquemas/obtener_instrucciones_checkin.json",
  "features/herramientas_glamping/esquemas/registrar_venta.json",
  "features/herramientas_glamping/esquemas/reportar_incidencia.json",
  "features/herramientas_glamping/esquemas/reportar_resultado_estadia.json",
  "features/herramientas_glamping/esquemas/responder_solicitud.json",
  "features/herramientas_glamping/esquemas/solicitar_humano.json",
  "features/herramientas_glamping/esquemas/solicitar_reserva.json",
  "tests/herramientas_glamping/test_x_pii_esquemas.py",
  "docs/modulos/herramientas_glamping.md",
]
crea = ["tests/herramientas_glamping/test_x_pii_esquemas.py"]
consume = ["seguridad_service (semántica de x-pii, decisión A1)"]
arbitro = "tests/herramientas_glamping/test_x_pii_esquemas.py; tests/herramientas_glamping/test_contratos.py; arnés Exit Code 0"
```
Entregables (decisión A1): la sala dueña del dato declara en el esquema de `salida` qué campos son PII. Un campo `x-pii` se tokeniza entero, sin detector; un campo `x-pii-exento` (por ejemplo `codigo_reserva`) solo queda exento si su esquema declara un `pattern`; todo campo de texto no declarado pasa por el detector. La prueba nueva recorre los catorce esquemas y falla si un `x-pii-exento` no trae `pattern` o si un campo con PII conocida (`contacto_emergencia`, `direccion`, nombres y teléfonos de contacto) queda sin anotar. `docs/modulos/herramientas_glamping.md` documenta la anotación. No toca el código de la sala: la compuerta ya expone `esquema_salida`.

### T-409 — Inferencia: espera ante 429 de 1,0 s con jitter, `Retry-After` y solo si cabe en el plazo (I-1, A4)
`¤inferencia`
```toml
id = "T-409"
ola = 16
fase = 5
estado = "sellada"
sala = "inferencia"
rol = "¤¤machine-learning-engineer"
requisitos = ["RF-AG-05"]
depende_de = ["TASK-000"]
bloqueada_por = []
propiedad = [
  "features/inferencia/config_inferencia.yaml",
  "features/inferencia/inferencia_service.py",
  "tests/inferencia/test_paso4_adr0021.py",
  "tests/inferencia/test_reintento_429.py",
]
crea = ["tests/inferencia/test_reintento_429.py"]
consume = ["observabilidad_service (cuota_inferencia, ya inyectada)"]
arbitro = "tests/inferencia/test_reintento_429.py; tests/inferencia/test_paso4_adr0021.py; arnés Exit Code 0"
```
Entregables (decisión A4): el reintento único ante 429 se mantiene (Decisión 6 del ADR-0021); cambia la espera. `espera_reintento_s: 1.0` con su jitter en `config_inferencia.yaml`; si el proveedor envía `Retry-After`, se respeta; el reintento solo ocurre si la espera cabe en el plazo restante y, si no cabe, falla cerrado con `InferenciaNoDisponible`. Pruebas nuevas en rojo primero. La Enmienda 2 del ADR-0021 no está en esta propiedad (`docs/adr/` es ruta del coordinador): entró por gobernanza y el propietario la aceptó el 2026-11-25.

### T-416 — Observabilidad: `run_evals` y la evaluación interna construyen `AgenteService` con `SeguridadService` real, y la suite `enrutador` no se omite en silencio
`¤observabilidad` `¤seguridad-canal`
```toml
id = "T-416"
ola = 16
fase = 5
estado = "sellada"
sala = "observabilidad"
rol = "¤¤devops-engineer"
requisitos = ["RF-OBS-03", "RF-SEC-05"]
depende_de = ["T-402"]
bloqueada_por = []
propiedad = [
  "features/observabilidad/observabilidad_service.py",
  "scripts/run_evals.py",
  "tests/observabilidad/test_t416_enrutador_con_seguridad.py",
]
crea = ["tests/observabilidad/test_t416_enrutador_con_seguridad.py"]
consume = ["agente_service", "seguridad_service"]
arbitro = "tests/observabilidad/test_t416_enrutador_con_seguridad.py; scripts/run_evals.py --suite enrutador; arnés Exit Code 0"
```
Entregables: `features/observabilidad/observabilidad_service.py` (evaluación de la suite `enrutador`) y `scripts/run_evals.py` dejan de construir `AgenteService(cargar_config_agente())` sin `seguridad`: lo construyen con un `SeguridadService` real, importado por su compuerta. Funciona hoy sin romper nada, porque el parámetro ya existe, y deja libre a `T-407` para exigirlo (A2). La prueba nueva fija que la suite `enrutador` no queda omitida en silencio: hoy la llamada de `observabilidad_service.py` está envuelta en `except Exception: pass`. No pone un doble por defecto en `AgenteService`.

### T-417 — Agente: `estado_asistente()` informa si el asistente está disponible y por qué
`¤agente-enrutador`
```toml
id = "T-417"
ola = 16
fase = 5
estado = "sellada"
sala = "agente"
rol = "¤¤backend-developer"
requisitos = ["RF-AG-05"]
depende_de = ["T-403"]
bloqueada_por = []
propiedad = [
  "features/agente/agente_service.py",
  "features/agente/tipos.py",
  "docs/modulos/agente.md",
  "tests/agente/test_estado_asistente.py",
]
crea = ["tests/agente/test_estado_asistente.py"]
consume = ["inferencia_service (estado)", "observabilidad_service"]
arbitro = "tests/agente/test_estado_asistente.py; tests/test_firmas_compuertas.py; arnés Exit Code 0"
```
Entregables: la compuerta añade `AgenteService.estado_asistente()`, que devuelve `EstadoAsistente(disponible, motivo, desde, derivadas)` (tipo nuevo en `features/agente/tipos.py`). Solo se añade un método: las firmas existentes no cambian (regla 4). `docs/modulos/agente.md` documenta el método y el tipo. Va en la ola 16 porque ninguna otra ficha de esa ola reclama archivos de `agente`; `T-407` (ola 17) y `T-415` (ola 18) vuelven a tocar `agente_service.py` y `agente.md` después.

### T-412 — Pasillo central: con `K_SERVICE` se exige PostgreSQL, SQLite solo en beta o prueba, y producción rechaza la clave efímera (P-1)
`¤pasillo-central`
```toml
id = "T-412"
ola = 17
fase = 5
estado = "sellada"
sala = "pasillo_central"
rol = "¤¤solutions-architect"
requisitos = ["RNF-16", "RNF-18"]
depende_de = ["T-510", "T-901"]
bloqueada_por = []
propiedad = [
  "app_core/contenedor.py",
  "infra/gcp/cloudrun.yaml",
  "infra/gcp/cloudbuild.yaml",
  "tests/app_core/test_o1_entorno_cuota.py",
  "docs/modulos/app_core.md",
]
crea = ["tests/app_core/test_o1_entorno_cuota.py"]
consume = ["persistencia_sql_service (es_postgres)", "seguridad_service (estado().clave_efimera)", "observabilidad_service"]
arbitro = "tests/app_core/test_o1_entorno_cuota.py (rojo v2 del QA, con A14 y A15: 13 rojos y 13 guardas); arnés Exit Code 0"
```
Entregables (T1-a, O1 del QA): `K_SERVICE` manda: si está, `construir` exige PostgreSQL sea cual sea `APP_ENV`. Sin `K_SERVICE`, SQLite solo con `APP_ENV` en {beta, prueba}; cualquier otro valor, también uno desconocido, exige PostgreSQL. Un árbitro estático exige `APP_ENV=produccion` en `infra/gcp/cloudrun.yaml` y en el `run deploy` de `infra/gcp/cloudbuild.yaml`. En producción, `construir` rechaza `seguridad.estado().clave_efimera`. `tests/app_core/test_o1_entorno_cuota.py` define su propio entorno y **no importa** `ENTORNO_PRUEBA` de `tests/app_core/test_contenedor.py` (cada suite monta sus datos), porque `T-414` cambia esa constante en la misma ola. Es la única ficha de la ola 17 sobre `app_core/`; no reclama `tests/app_core/test_contenedor.py`, que es de `T-414`.

### T-407 — Agente: tokenizar cada salida de herramienta con `tokenizar_estructura` y exigir `seguridad` (A11 con A2)
`¤agente-enrutador` `¤seguridad-canal`
```toml
id = "T-407"
ola = 17
fase = 5
estado = "sellada"
sala = "agente"
rol = "¤¤machine-learning-engineer"
requisitos = ["RF-AG-04", "RF-SEC-05", "INV_PII_FUERA_DEL_MODELO"]
depende_de = ["T-403", "T-408", "T-416", "T-417"]
bloqueada_por = []
propiedad = [
  "features/agente/agente_service.py",
  "features/agente/bucle_herramientas_internal.py",
  "docs/modulos/agente.md",
  "tests/agente/dobles.py",
  "tests/agente/test_pii_salidas_herramientas.py",
  "tests/agente/test_sin_doble_seguridad_en_servicios.py",
  "tests/agente/test_allowlist_herramientas.py",
  "tests/agente/test_bucle_herramientas.py",
  "tests/agente/test_enrutador.py",
  "tests/agente/test_enrutamiento_modelos.py",
  "tests/agente/test_planificador.py",
  "tests/agente/test_plazo_turno_adr0021.py",
  "tests/test_contratos_compuertas_vs_dobles.py",
]
crea = ["tests/agente/dobles.py", "tests/agente/test_pii_salidas_herramientas.py", "tests/agente/test_sin_doble_seguridad_en_servicios.py"]
consume = ["seguridad_service (tokenizar_estructura)", "herramientas_glamping_service (esquema_salida con x-pii)", "inferencia_service (solo en pruebas, con inyectar_cliente_de_prueba)", "observabilidad_service"]
arbitro = "tests/agente/test_pii_salidas_herramientas.py; tests/agente/test_sin_doble_seguridad_en_servicios.py; tests/agente/test_bucle_herramientas.py; arnés Exit Code 0"

[limites]
"tests/test_contratos_compuertas_vs_dobles.py" = "Solo la construcción de AgenteService real: recibe un doble de seguridad explícito. No cambia ninguna aserción."
```
Entregables (A1 y A2): justo antes de anexar el resultado al historial, `bucle_herramientas_internal.py` pasa `resultado_h.salida` por `seguridad.tokenizar_estructura(...)` con las anotaciones `x-pii` y `x-pii-exento` del esquema de salida (`T-408`); si la tokenización falla, el turno se degrada y la salida nunca llega a `inferencia`. `AgenteService` exige `seguridad`, sin valor por defecto; `_DobleSeguridadNulo` sale de `agente_service.py` y se muda a `tests/agente/dobles.py`; las pruebas de la sala que dependían del valor por defecto pasan el doble de forma explícita. La prueba de estructura exige que ningún `*_service.py` instancie un doble de seguridad.

### T-413 — Seguridad: la suite PII mide de verdad sobre `evals/pii.jsonl` (S-2, reabre T-401)
`¤seguridad-canal`
```toml
id = "T-413"
ola = 17
fase = 5
estado = "sellada"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-SEC-05", "RF-OBS-03"]
depende_de = ["T-401"]
bloqueada_por = []
propiedad = [
  "features/seguridad/seguridad_service.py",
  "evals/pii.jsonl",
  "tests/seguridad/test_evaluar_pii.py",
  "docs/modulos/seguridad.md",
]
crea = ["tests/seguridad/test_evaluar_pii.py"]
consume = ["observabilidad_service"]
arbitro = "tests/seguridad/test_evaluar_pii.py; scripts/run_evals.py --suite pii sobre umbral medido; arnés Exit Code 0"
```
Entregables: `SeguridadService.evaluar_pii` deja de devolver constantes y mide sobre `evals/pii.jsonl` (200 casos sintéticos, RF-SEC-05 e): recall de 100 % en teléfono, correo, documento y tarjeta, y al menos 95 % en nombres y direcciones. La prueba nueva falla si el archivo está vacío o si la métrica no depende de los casos. El fallo honesto de `T-401` (suite PII sin medir) se cierra con esta ficha.

**contrato_pendiente:** ninguna prueba distingue una sola conversación para todos los casos (R1).

### T-414 — Observabilidad: `AlmacenTrazas` abre con el `db_url` inyectado, sin `os.environ` (O-1, T1-b)
`¤observabilidad`
```toml
id = "T-414"
ola = 17
fase = 5
estado = "sellada"
sala = "observabilidad"
rol = "¤¤devops-engineer"
requisitos = ["RF-OBS-02", "RNF-16"]
depende_de = ["T-402"]
bloqueada_por = []
propiedad = [
  "features/observabilidad/trazas_internal.py",
  "tests/observabilidad/test_o1_almacen_db_url.py",
  "tests/app_core/test_contenedor.py",
  "tests/app_core/test_mcp_compose.py",
  "tests/app_core/test_vendedores_app.py",
  "tests/app_core/test_webhook_app.py",
  "tests/app_core/test_worker_y_panel.py",
  "tests/integracion/carga/test_carga_concurrente.py",
  "tests/integracion/carga/test_sondeo_salud.py",
  "tests/integracion/test_fase1.py",
  "tests/integracion/test_fase3.py",
  "tests/integracion/test_fase4.py",
  "tests/integracion/test_fase5.py",
  "tests/integracion/test_fase6.py",
  "tests/integracion/test_fase7.py",
  "tests/integracion/test_terminal_movil_despliegue.py",
  "tests/test_interfaz_purificada.py",
]
crea = ["tests/observabilidad/test_o1_almacen_db_url.py"]
consume = ["persistencia_sql_service"]
arbitro = "tests/observabilidad/test_o1_almacen_db_url.py (6 casos, A1 a A6 de la spec); tests/observabilidad, tests/app_core, tests/integracion y tests/test_interfaz_purificada.py sin DATABASE_URL; arnés Exit Code 0"

[limites]
"tests/app_core/test_contenedor.py" = "Solo la constante ENTORNO_PRUEBA pierde DATABASE_URL."
"tests/app_core/test_mcp_compose.py" = "Solo se quita DATABASE_URL de la constante de entorno de la prueba."
"tests/app_core/test_vendedores_app.py" = "Solo se quita DATABASE_URL de la constante de entorno de la prueba."
"tests/app_core/test_webhook_app.py" = "Solo se quita DATABASE_URL de la constante de entorno de la prueba."
"tests/app_core/test_worker_y_panel.py" = "Solo se quita DATABASE_URL de la constante de entorno de la prueba."
"tests/integracion/carga/test_carga_concurrente.py" = "Solo se quita DATABASE_URL de la constante de entorno de la prueba."
"tests/integracion/carga/test_sondeo_salud.py" = "Solo se quita DATABASE_URL de la constante de entorno de la prueba."
"tests/integracion/test_fase1.py" = "Solo se quita DATABASE_URL de la constante de entorno de la prueba."
"tests/integracion/test_fase3.py" = "Solo se quita DATABASE_URL de la constante de entorno de la prueba."
"tests/integracion/test_fase4.py" = "Solo se quita DATABASE_URL de la constante de entorno de la prueba."
"tests/integracion/test_fase5.py" = "Solo se quita DATABASE_URL de la constante de entorno de la prueba."
"tests/integracion/test_fase6.py" = "Solo se quita DATABASE_URL de la constante de entorno de la prueba."
"tests/integracion/test_fase7.py" = "Solo se quita DATABASE_URL de la constante de entorno de la prueba."
"tests/integracion/test_terminal_movil_despliegue.py" = "Solo se quita DATABASE_URL de la constante de entorno de la prueba."
"tests/test_interfaz_purificada.py" = "Solo se quita DATABASE_URL de la constante de entorno de la prueba."
```
Entregables: `AlmacenTrazas` abre la base con `config["db_url"]`, que `app_core` ya resuelve con el `env` inyectado, y deja de leer `os.environ`. **Primero en rojo:** demostrar que, con el arreglo aplicado y sin el ajuste de `ENTORNO_PRUEBA`, la suite `tests/app_core` falla; después, el ajuste del límite y la suite completa en verde. El verde corre `tests/observabilidad`, `tests/app_core`, `tests/integracion` y `tests/test_interfaz_purificada.py` sin `DATABASE_URL`: además de `ENTORNO_PRUEBA` (que también importa `tests/app_core/test_inferencia_con_tope.py`), otros 14 archivos arman su propio entorno con `"DATABASE_URL": "postgresql://prueba"` y, con el arreglo, intentarían conectar a un PostgreSQL inexistente (82 pruebas en rojo medidas por el Arquitecto). Esas pruebas usan SQLite en memoria: dejan de declarar PostgreSQL, y el almacén sigue fallando cerrado ante un PostgreSQL inalcanzable. Si al tomar T-414 alguna de T-111, T-211, T-311, T-410, T-411, T-511, T-810 o T-611 sigue sin sellar, T-414 rebasa su cambio de una línea sobre ella; quien llega después, carga.

### T-415 — Agente: los argumentos inválidos se devuelven al modelo, tokenizados (A8-bis, A5)
`¤agente-enrutador`
```toml
id = "T-415"
ola = 18
fase = 5
estado = "sellada"
sala = "agente"
rol = "¤¤machine-learning-engineer"
requisitos = ["RF-AG-04", "RF-SEC-05"]
depende_de = ["T-407"]
bloqueada_por = []
propiedad = [
  "features/agente/bucle_herramientas_internal.py",
  "tests/agente/test_argumentos_invalidos.py",
  "docs/modulos/agente.md",
]
crea = ["tests/agente/test_argumentos_invalidos.py"]
consume = ["seguridad_service (tokenizar_estructura)", "herramientas_glamping_service", "observabilidad_service"]
arbitro = "tests/agente/test_argumentos_invalidos.py; tests/agente/test_bucle_herramientas.py; arnés Exit Code 0"
```
Entregables: si los argumentos de una llamada no validan (`EntradaInvalida`), el bucle devuelve al modelo un error tipado para que corrija la llamada, dentro del tope de iteraciones, en lugar de degradar el turno a `herramienta_caida`. El mensaje de error pasa por `tokenizar_estructura` antes de volver al modelo, porque puede repetir argumentos con PII (A5).

### T-507 — ARM «Jarvis»: extracción de ventas con el modelo a través de la compuerta `inferencia` (TL-2, sala)
`¤arm-jarvis` `¤inferencia`
```toml
id = "T-507"
ola = 18
fase = 6
estado = "pendiente"
sala = "arm_jarvis"
rol = "¤¤backend-developer"
requisitos = ["RF-ARM-02", "RF-SEC-05"]
depende_de = ["T-602", "T-407", "T-409", "T-434"]
bloqueada_por = []
propiedad = [
  "features/arm_jarvis/arm_jarvis_service.py",
  "features/arm_jarvis/extractor_internal.py",
  "features/arm_jarvis/config_arm_jarvis.yaml",
  "tests/arm_jarvis/test_extraccion_inferencia.py",
  "docs/modulos/arm_jarvis.md",
]
crea = ["tests/arm_jarvis/test_extraccion_inferencia.py"]
consume = ["inferencia_service", "seguridad_service (tokenizar_estructura)", "comisiones_service", "crm_conector_service", "canal_whatsapp_service", "observabilidad_service"]
arbitro = "tests/arm_jarvis/test_extraccion_inferencia.py (extracción correcta, inferencia falla cerrada, salida inválida no crea venta, reserva y conciliación de cuota); tests/test_interfaz_purificada.py; arnés Exit Code 0"
```
Entregables: `ArmJarvisService(..., inferencia=None)` acepta la compuerta como parámetro opcional (la firma solo crece); `extractor_internal.py` extrae de texto (nunca imágenes, Decisión 12 del ADR-0021) con prompts y esquema propios del ARM, y lo que envía a `inferencia` va tokenizado por `seguridad`. Las pruebas inyectan `inferencia` con `inyectar_cliente_de_prueba()`. No toca `app_core/`: la inyección en `app_core/contenedor.py` es de `T-508`, en la ola 19.

### G-2 — Gobernanza: árbitro de especificaciones de ficha (`docs/spec/tareas/<id>.md`, reglas E1-E7)
`¤spec-glamping` `¤tareas-glamping`
```toml
id = "G-2"
ola = 18
fase = 9
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤qa-engineer"
requisitos = []
depende_de = ["TASK-000"]
bloqueada_por = []
propiedad = ["scripts/verificar_especificaciones.py", "tests/test_verificar_especificaciones.py"]
crea = ["scripts/verificar_especificaciones.py", "tests/test_verificar_especificaciones.py"]
consume = []
arbitro = "tests/test_verificar_especificaciones.py"
```
Entregables: según `2026-11-25_spec_G-2.md` del QA. Las especificaciones de `docs/spec/tareas/` no están en esta propiedad: las escribe el Arquitecto en su propio PR.

### T-562 — Seguridad (antes S-3): `secretos_internal.py` sin `CLAVE_DEFECTO_BOVEDA`, con aviso de clave efímera y `InvalidTag` como marcador neutro
`¤seguridad-canal`
```toml
id = "T-562"
ola = 18
fase = 5
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-PRIV-04", "INV_SIN_SECRETOS_EN_REPO"]
depende_de = ["T-401"]
bloqueada_por = []
propiedad = ["features/seguridad/secretos_internal.py", "features/seguridad/pii_internal.py", "tests/seguridad/test_s3_secretos_clave_efimera.py"]
crea = ["tests/seguridad/test_s3_secretos_clave_efimera.py"]
consume = []
arbitro = "tests/seguridad/test_s3_secretos_clave_efimera.py"

[limites]
"features/seguridad/pii_internal.py" = "Solo añade clave_efimera_del_proceso() -> str, que devuelve la clave efímera que ya usa PIIRedactor; no cambia nada más."
```
Entregables: `secretos_internal.py` deja de importar `CLAVE_DEFECTO_BOVEDA`; reporta cuando usa la clave efímera; ante `InvalidTag` actúa como T-406-b (C2): devuelve el marcador neutro y registra un aviso sin PII, en lugar de lanzar. El marcador neutro de `rehidratar_secretos` es `[DATO_BORRADO]` y la advertencia va por `logging`, sin dependencia nueva de `observabilidad_service`. `pii_internal.py` solo gana `clave_efimera_del_proceso()`, para que el gestor comparta la clave efímera de `PIIRedactor`. Va en la ola 18 porque la 17 ya tiene cuatro fichas; es disjunta de `T-413` (S-2).

### T-508 — Pasillo central: `app_core` inyecta `inferencia` en `ArmJarvisService` (TL-2, pasillo)
`¤pasillo-central` `¤arm-jarvis`
```toml
id = "T-508"
ola = 19
fase = 6
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤solutions-architect"
requisitos = ["RF-ARM-02"]
depende_de = ["T-507", "T-412"]
bloqueada_por = []
propiedad = ["app_core/contenedor.py", "tests/app_core/test_arm_con_inferencia.py"]
crea = ["tests/app_core/test_arm_con_inferencia.py"]
consume = ["arm_jarvis_service", "inferencia_service"]
arbitro = "tests/app_core (suite completa); tests/arm_jarvis/test_extraccion_inferencia.py; arnés Exit Code 0"

[limites]
"app_core/contenedor.py" = "Pasa inferencia= a ArmJarvisService y mueve, sin cambiarlo, el bloque que construye InferenciaService (sin_tope_compartido, inferencia y su comentario) antes de la construcción del ARM."
```
Entregables: `construir` pasa a `ArmJarvisService` la misma instancia de `InferenciaService` que ya recibe el agente. Es la única ficha de la ola 19 sobre `app_core/`.

### T-420 — Agente: la pausa dinámica del asistente (cuota agotada, proveedor caído o modelo lento)
`¤agente-enrutador` `¤inferencia`
```toml
id = "T-420"
ola = 19
fase = 5
estado = "pendiente"
sala = "agente"
rol = "¤¤machine-learning-engineer"
requisitos = ["RF-AG-05", "RF-PAN-09"]
depende_de = ["T-415", "T-417"]
bloqueada_por = []
propiedad = [
  "features/agente/tipos.py",
  "features/agente/bucle_herramientas_internal.py",
  "features/agente/agente_service.py",
  "docs/modulos/agente.md",
  "tests/agente/test_pausa_dinamica.py",
]
crea = ["tests/agente/test_pausa_dinamica.py"]
consume = ["inferencia_service (códigos de InferenciaNoDisponible, a través de ClienteModelo)", "observabilidad_service"]
arbitro = "tests/agente/test_pausa_dinamica.py; tests/agente/test_estado_asistente.py; tests/test_firmas_compuertas.py; arnés Exit Code 0"

# Archivos de la sala que ya tocaron T-417 (ola 16), T-407 (ola 17) y T-415 (ola 18).
[limites]
"features/agente/tipos.py" = "Solo añade el campo Respuesta.motivo_degradacion (al final, con defecto \"\") y la constante MOTIVOS_PAUSA."
"features/agente/bucle_herramientas_internal.py" = "Solo _generar_degradacion y las dos ramas de error del modelo fijan motivo_degradacion; los textos de cara al huésped no cambian."
"features/agente/agente_service.py" = "Solo la transición de la pausa después de self._bucle.ejecutar, la copia de motivo_degradacion en la respuesta final y estado_asistente."
"docs/modulos/agente.md" = "Solo la sección de estado_asistente."
```
Entregables: el motivo de cada degradación viaja en `Respuesta.motivo_degradacion`. Si el modelo falla por cuota agotada, proveedor caído o tiempo agotado, `estado_asistente()` informa una pausa con ese código, hasta que el modelo vuelve a responder. Los textos al huésped no cambian.

### T-418 — Web pública: el valor claro de `--aviso` pasa a `#8A5300` (contraste AA)
`¤web-huespedes`
```toml
id = "T-418"
ola = 19
fase = 5
estado = "sellada"
sala = "web_huespedes"
rol = "¤¤frontend-developer"
requisitos = ["RF-WEB-01"]
depende_de = ["T-405"]
bloqueada_por = []
propiedad = ["features/web_huespedes/templates/base.html", "tests/web_huespedes/test_token_aviso.py"]
crea = ["tests/web_huespedes/test_token_aviso.py"]
consume = []
arbitro = "tests/web_huespedes/test_token_aviso.py; arnés Exit Code 0"

[limites]
"features/web_huespedes/templates/base.html" = "Solo el valor claro de --aviso pasa a #8A5300."
```
Entregables: en `features/web_huespedes/templates/base.html`, el token `--aviso` del tema claro pasa de `#B26A00` a `#8A5300`, el mismo valor de `docs/FRONTEND.md` §6. El tema oscuro no cambia. La prueba nueva `tests/web_huespedes/test_token_aviso.py` comprueba que el valor claro de `--aviso` en `base.html` es igual al de `docs/FRONTEND.md:287` y que su contraste con el fondo claro de `base.html` es de al menos 4,5:1; la mutación es volver a `#B26A00`.

### T-419 — Herramientas: `incidencia_id` acotado y exento de PII (sin forma de teléfono)
`¤herramientas-glamping`
```toml
id = "T-419"
ola = 19
fase = 5
estado = "sellada"
sala = "herramientas_glamping"
rol = "¤¤backend-developer"
requisitos = ["RF-SEC-05", "INV_PII_FUERA_DEL_MODELO"]
depende_de = ["T-408"]
bloqueada_por = []
propiedad = [
  "features/herramientas_glamping/esquemas/reportar_incidencia.json",
  "features/herramientas_glamping/herramientas_internal.py",
  "tests/herramientas_glamping/test_t419_incidencia_id.py",
  "tests/herramientas_glamping/test_x_pii_esquemas.py",
  "docs/modulos/herramientas_glamping.md",
]
crea = ["tests/herramientas_glamping/test_t419_incidencia_id.py"]
consume = ["seguridad_service (detector de PII)"]
arbitro = "tests/herramientas_glamping/test_t419_incidencia_id.py; tests/herramientas_glamping/test_x_pii_esquemas.py; arnés Exit Code 0"

[limites]
"features/herramientas_glamping/esquemas/reportar_incidencia.json" = "Solo el pattern de incidencia_id pasa a ^I-[0-9]{4}-[0-9]{4,5}$ y se le agrega x-pii-exento."
"features/herramientas_glamping/herramientas_internal.py" = "Solo el id de respaldo (línea 496) pasa de 4 hexadecimales a 4 dígitos decimales."
"tests/herramientas_glamping/test_x_pii_esquemas.py" = "Solo añade a la tabla R1 la entrada (\"reportar_incidencia\", \"incidencia_id\"): {\"x-pii-exento\": True}."
```
Entregables: `incidencia_id` queda acotado a `^I-[0-9]{4}-[0-9]{4,5}$` y declarado `x-pii-exento`, para que nunca tenga forma de teléfono. Se descarta `{4,8}`: el Arquitecto midió que con sufijos de 6 a 8 dígitos cerca del 90 % se detecta como TELEFONO. El id de respaldo de `herramientas_internal.py` usa 4 dígitos decimales en lugar de 4 hexadecimales, para cumplir el pattern. `docs/modulos/herramientas_glamping.md` documenta el pattern y la exención. `tests/herramientas_glamping/test_x_pii_esquemas.py` lo creó T-408 y ya está en `main`; su caso `test_r1_anotaciones_obligatorias` exige que las rutas anotadas sean exactamente las de la tabla `R1`, así que la propiedad lo incorpora, solo para añadir a `R1` la entrada de `incidencia_id` (decisión del CTO, 2026-11-25). Su A10 admite la exención de incidencia_id solo si el pattern rechaza sufijos de 6 dígitos o más, y T-419 la cumple sin tocarla. `test_t419_incidencia_id.py` prueba el pattern acotado, la exención declarada, las cero fugas del detector sobre ids válidos y el id de respaldo en dígitos.

## Ola 20 — Estado del asistente, derivación a una persona y aviso LOPDP

### T-421 — Agente: la derivación a una persona (PERSONA, persona, humano y agente) y la oferta en los prompts
`¤agente-enrutador` `¤seguridad-canal`
```toml
id = "T-421"
ola = 20
fase = 5
estado = "pendiente"
sala = "agente"
rol = "¤¤machine-learning-engineer"
requisitos = ["RF-AG-05", "RF-MCP-06"]
depende_de = ["T-420"]
bloqueada_por = []
propiedad = [
  "features/agente/derivacion_internal.py",
  "features/agente/agente_service.py",
  "docs/prompts/system-prompt-glamping.md",
  "docs/prompts/system-prompt-hospedaje.md",
  "docs/prompts/system-prompt-departamentos.md",
  "docs/modulos/agente.md",
  "tests/agente/test_derivacion_persona.py",
]
crea = ["features/agente/derivacion_internal.py", "tests/agente/test_derivacion_persona.py"]
consume = ["herramientas_glamping_service (solicitar_humano)"]
arbitro = "tests/agente/test_derivacion_persona.py; tests/agente/test_estado_asistente.py; tests/test_firmas_compuertas.py; arnés Exit Code 0"

# agente_service.py ya lo tocaron T-417 (ola 16), T-407 (ola 17), T-415 (ola 18) y T-420 (ola 19).
[limites]
"features/agente/agente_service.py" = "Solo el método derivar_a_persona y la comprobación de la palabra clave en atender, entre el silencio y la tokenización."
"docs/prompts/system-prompt-glamping.md" = "Solo el párrafo de la regla de derivación."
"docs/prompts/system-prompt-hospedaje.md" = "Solo el párrafo de la regla de derivación."
"docs/prompts/system-prompt-departamentos.md" = "Solo el párrafo de la regla de derivación."
"docs/modulos/agente.md" = "Solo la sección de la derivación."
```
Entregables: PERSONA, persona, humano y agente, como mensaje completo y normalizado, derivan a una persona sin llamar al modelo (`AgenteService.derivar_a_persona`), y los tres prompts traen la oferta "¿Prefieres que te atienda una persona? Escribe PERSONA".

### T-422 — Seguridad: el aviso LOPDP del primer mensaje, con texto, versión y hash (`aviso_primer_mensaje`)
`¤seguridad-canal` `¤inferencia`
```toml
id = "T-422"
ola = 20
fase = 5
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-PRIV-01", "RF-SEC-05"]
depende_de = ["T-562", "T-558"]
bloqueada_por = []
propiedad = [
  "features/seguridad/consentimiento_internal.py",
  "features/seguridad/seguridad_service.py",
  "features/seguridad/tipos.py",
  "features/seguridad/config_seguridad.yaml",
  "docs/modulos/seguridad.md",
  "tests/seguridad/test_consentimiento.py",
  "tests/integracion/test_fase5.py",
  "tests/seguridad/test_identidad.py",
  "tests/seguridad/test_aviso_primer_mensaje.py",
]
crea = ["tests/seguridad/test_aviso_primer_mensaje.py"]
consume = []
arbitro = "tests/seguridad/test_aviso_primer_mensaje.py; tests/seguridad/test_consentimiento.py; tests/integracion/test_fase5.py; arnés Exit Code 0"

# Cada ruta de propiedad se limita a lo que dice su especificación (T-422).
[limites]
"features/seguridad/consentimiento_internal.py" = "Solo el texto, la versión y el registro del aviso."
"features/seguridad/seguridad_service.py" = "Solo aviso_primer_mensaje, registrar_aviso_enviado y el paso 5 de filtrar_entrada."
"features/seguridad/tipos.py" = "Solo AvisoPrivacidad y AvisoNoDisponible."
"features/seguridad/config_seguridad.yaml" = "Solo la clave aviso."
"docs/modulos/seguridad.md" = "Solo la sección del aviso."
"tests/seguridad/test_consentimiento.py" = "Solo las aserciones sobre la versión del aviso y sobre cuándo se registra."
"tests/integracion/test_fase5.py" = "Solo las aserciones sobre la versión del aviso y sobre cuándo se registra."
"tests/seguridad/test_identidad.py" = "Solo las aserciones sobre la versión del aviso y sobre cuándo se registra."
```
Entregables: `SeguridadService.aviso_primer_mensaje(pais)` devuelve el aviso aprobado de la Enmienda 3 con versión 2.0 y hash, y falla cerrado sin país o sin enlace https. El aviso se registra cuando se envía (`registrar_aviso_enviado`), no al filtrar. Fuera de alcance: las columnas de hash, canal y respuesta del huésped, que solo necesita la variante con consentimiento, todavía [DECISIÓN PENDIENTE].

### T-472 — Herramientas: la reserva preliminar queda enlazada al remitente huésped
`¤herramientas-mcp`
```toml
id = "T-472"
ola = 20
fase = 9
estado = "sellada"
sala = "herramientas_glamping"
rol = "¤¤backend-developer"
requisitos = ["RF-PRIV-03"]
depende_de = ["T-470", "T-419"]
bloqueada_por = []
propiedad = [
  "features/herramientas_glamping/herramientas_internal.py",
  "tests/herramientas_glamping/test_contratos.py",
  "tests/herramientas_glamping/test_t472_remitente_en_reserva.py",
]
crea = ["tests/herramientas_glamping/test_t472_remitente_en_reserva.py"]
consume = ["pms_conector_service"]
arbitro = "tests/herramientas_glamping/test_t472_remitente_en_reserva.py; arnés Exit Code 0"
[limites]
"features/herramientas_glamping/herramientas_internal.py" = "Solo el despacho y la ejecución de crear_reserva_preliminar."
"tests/herramientas_glamping/test_contratos.py" = "Solo el argumento opcional nuevo del doble del PMS."
```
Entregables: la reserva que crea el asistente para un huésped lleva su remitente.

### T-525 — Panel operativo: la aplicación abre dentro del alcance de su Service Worker
`¤panel-operativo`
```toml
id = "T-525"
ola = 20
fase = 8
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-11"]
depende_de = ["T-524"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/bff_internal.py",
  "features/panel_operativo/estaticos/manifest.json",
  "features/panel_operativo/estaticos/manifest.webmanifest",
  "features/panel_operativo/ui/playwright.config.ts",
  "features/panel_operativo/ui/tests/sw/control.spec.ts",
  "tests/panel_operativo/test_t525_alcance.py",
  "tests/e2e/test_terminal_movil.py",
  "tests/integracion/test_terminal_movil_despliegue.py",
  "docs/modulos/panel_operativo.md",
]
crea = [
  "features/panel_operativo/ui/tests/sw/control.spec.ts",
  "tests/panel_operativo/test_t525_alcance.py",
]
consume = []
arbitro = "tests/panel_operativo/test_t525_alcance.py; features/panel_operativo/ui/tests/sw/control.spec.ts; arnés Exit Code 0"
[limites]
"features/panel_operativo/bff_internal.py" = "Solo la ruta GET /panel: crear_router_bff la registra como redirección a /panel/ y crear_app_panel pierde su decorador de /panel (conserva /panel/)."
"features/panel_operativo/estaticos/manifest.json" = "Solo start_url y la clave nueva id."
"features/panel_operativo/estaticos/manifest.webmanifest" = "Solo start_url y la clave nueva id."
"features/panel_operativo/ui/playwright.config.ts" = "Solo añade serviceWorkers: 'block' en use."
"tests/e2e/test_terminal_movil.py" = "Solo el valor esperado de start_url."
"tests/integracion/test_terminal_movil_despliegue.py" = "Solo los dos valores esperados de start_url."
"docs/modulos/panel_operativo.md" = "Solo las filas de GET /panel y de GET /panel/manifest.webmanifest."
```
Entregables: la aplicación abre en `/panel/`, controlada por su Service Worker; `/panel` redirige ahí.

## Ola 21 — Lazo del huésped, rotación de la bóveda, tablero real y modo sin CRM

### T-509 — Pasillo central: el lazo del huésped (filtro de entrada, aviso LOPDP y respuesta enviada)
`¤pasillo-central` `¤seguridad-canal` `¤canal-whatsapp`
```toml
id = "T-509"
ola = 21
fase = 5
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤solutions-architect"
requisitos = ["RF-PRIV-01", "RF-GW-06", "RF-SEC-01", "RF-AG-05"]
depende_de = ["T-421", "T-422", "T-508", "T-558"]
bloqueada_por = []
propiedad = [
  "app_core/lazo_huesped.py",
  "app_core/contenedor.py",
  "tests/app_core/test_contenedor.py",
  "infra/gcp/cloudrun.yaml",
  "docs/modulos/app_core.md",
  "tests/app_core/test_lazo_huesped.py",
]
crea = ["app_core/lazo_huesped.py", "tests/app_core/test_lazo_huesped.py"]
consume = [
  "seguridad_service (filtrar_entrada, aviso_primer_mensaje, registrar_aviso_enviado)",
  "agente_service (atender, derivar_a_persona)",
  "canal_whatsapp_service (enviar)",
  "inferencia_service (estado)",
]
arbitro = "tests/app_core/test_lazo_huesped.py; tests/app_core/test_contenedor.py; arnés Exit Code 0"

# app_core/contenedor.py ya lo toca T-508 (ola 19); esta ficha va después y solo cambia el receptor de huéspedes.
[limites]
"app_core/contenedor.py" = "Solo la línea que registra el receptor de huéspedes."
"tests/app_core/test_contenedor.py" = "Solo la aserción del receptor de huéspedes."
"infra/gcp/cloudrun.yaml" = "Solo la variable PRIVACIDAD_URL en env, sin secretKeyRef."
"docs/modulos/app_core.md" = "Solo la sección del lazo del huésped."
```
Entregables: el receptor de huéspedes pasa a ser `LazoHuesped`: filtra la entrada, envía el aviso antes del primer mensaje al modelo, falla cerrado hacia una persona y envía la respuesta del agente. Hallazgo medido sobre `origin/main ecf9119`: en producción la respuesta del agente nunca llega al huésped y `filtrar_entrada` no tiene llamador fuera de `tests/` (`contenedor.py:325`, `trabajador_internal.py:140-145`, `enrutamiento_canal_internal.py:166`). Fuera de alcance: botones y listas con formato propio, el lazo del canal de vendedores, la cortesía de caída por conversación y la variante con consentimiento, todavía [DECISIÓN PENDIENTE].

### T-423 — Seguridad: rotación de `PII_VAULT_KEY` con clave anterior de respaldo y reencriptado por lotes
`¤seguridad-canal`
```toml
id = "T-423"
ola = 21
fase = 5
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-SEC-05", "RF-SEC-08"]
depende_de = ["T-412", "T-562", "T-422", "T-558"]
bloqueada_por = []
propiedad = [
  "features/seguridad/rotacion_internal.py",
  "features/seguridad/pii_internal.py",
  "features/seguridad/secretos_internal.py",
  "features/seguridad/seguridad_service.py",
  "features/seguridad/tipos.py",
  "features/seguridad/config_seguridad.yaml",
  "scripts/rotar_pii_vault_key.py",
  "docs/operacion/ROTACION_PII_VAULT_KEY.md",
  "docs/modulos/seguridad.md",
  "tests/seguridad/test_t423_rotacion_pii_vault_key.py",
]
crea = ["features/seguridad/rotacion_internal.py", "scripts/rotar_pii_vault_key.py", "docs/operacion/ROTACION_PII_VAULT_KEY.md", "tests/seguridad/test_t423_rotacion_pii_vault_key.py"]
consume = ["persistencia_sql_service (envolver, es_postgres)"]
arbitro = "tests/seguridad/test_t423_rotacion_pii_vault_key.py; tests/seguridad; tests/app_core/test_o1_entorno_cuota.py; arnés Exit Code 0"

[limites]
"features/seguridad/pii_internal.py" = "Solo la lectura de la clave anterior y el descifrado de respaldo."
"features/seguridad/secretos_internal.py" = "Solo la lectura de la clave anterior y el descifrado de respaldo."
"features/seguridad/seguridad_service.py" = "Solo la resolución de pii.clave_anterior y los dos métodos nuevos."
"features/seguridad/tipos.py" = "Solo EstadoRotacion y ResultadoRotacion."
"features/seguridad/config_seguridad.yaml" = "Solo pii.clave_anterior."
"docs/modulos/seguridad.md" = "Solo la sección de la bóveda."
```
Entregables: La bóveda se cifra siempre con `PII_VAULT_KEY` y se descifra con esa o, si no abre, con `PII_VAULT_KEY_ANTERIOR`. `SeguridadService.reencriptar_boveda` y `estado_rotacion_boveda` y el script `scripts/rotar_pii_vault_key.py` vuelven a cifrar lo guardado con la clave anterior, por lotes y sin repetir trabajo, y avisan con código de salida cuándo se puede retirar la clave anterior. `docs/operacion/ROTACION_PII_VAULT_KEY.md` explica el procedimiento en cinco pasos. La falla cerrada de T-412 se mantiene. Los pasos en Google Cloud los ejecuta el propietario por medio de Antigravity.

### T-438 — Panel operativo: el tablero de comisiones muestra solo datos reales
`¤panel-operativo`
```toml
id = "T-438"
ola = 21
fase = 9
estado = "sellada"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-04", "RF-ARM-08"]
depende_de = ["T-437"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/panel_operativo_service.py",
  "features/panel_operativo/ui/p05_tablero.ts",
  "tests/panel_operativo/dobles.py",
  "tests/panel_operativo/test_tablero_datos_reales.py",
]
crea = ["tests/panel_operativo/test_tablero_datos_reales.py"]
consume = ["comisiones_service", "arm_jarvis_service"]
arbitro = "tests/panel_operativo/test_tablero_datos_reales.py; arnés Exit Code 0"
[limites]
"features/panel_operativo/panel_operativo_service.py" = "Solo tablero_comisiones y sus auxiliares privados."
"features/panel_operativo/ui/p05_tablero.ts" = "Solo los tipos, los rótulos y las celdas que pueden quedar sin dato."
"tests/panel_operativo/dobles.py" = "Solo añade tablero a DobleArmJarvisService."
```
Entregables: sin montos inventados; «Sin datos», error de lectura y rótulos por código.

**contrato_pendiente:** R7 no tiene prueba propia para el acceso a miembros privados.

### T-456 — CRM: modo explícito sin proveedor
`¤crm-conector`
```toml
id = "T-456"
ola = 21
fase = 9
estado = "sellada"
sala = "crm_conector"
rol = "¤¤integration-engineer"
requisitos = ["RF-CRM-02", "RF-CRM-04"]
depende_de = []
bloqueada_por = []
propiedad = [
  "features/crm_conector/ninguno_internal.py",
  "features/crm_conector/crm_conector_service.py",
  "features/crm_conector/cola_internal.py",
  "features/crm_conector/config_crm_conector.yaml",
  "tests/crm_conector/test_t456_sin_crm.py",
]
crea = ["features/crm_conector/ninguno_internal.py", "tests/crm_conector/test_t456_sin_crm.py"]
consume = []
arbitro = "tests/crm_conector/test_t456_sin_crm.py; arnés Exit Code 0"
[limites]
"features/crm_conector/crm_conector_service.py" = "Solo la rama ninguno, conectado, publicar_venta, publicar_anulacion, procesar_cola y reintentar_publicacion."
"features/crm_conector/cola_internal.py" = "Solo la comprobación de la ventana en procesar_cola_reintentos."
"features/crm_conector/config_crm_conector.yaml" = "Solo el comentario de proveedores."
```
Entregables: `CRM_PROVEEDOR=ninguno` persiste sin reintentar y no finge éxito.

## Ola 22 — Transcripción, audio efímero, PII de nombres y nombres de vendedor

### T-425 — Inferencia: `InferenciaService.transcribir`, el audio del huésped se transcribe con Gemini en Vertex y se descarta
`¤inferencia`
```toml
id = "T-425"
ola = 22
fase = 5
estado = "sellada"
sala = "inferencia"
rol = "¤¤integration-engineer"
requisitos = ["RF-GW-05 (medios: recibe audio)", "RF-PRIV-01", "RF-PRIV-02"]
depende_de = ["T-409"]
bloqueada_por = []
propiedad = [
  "features/inferencia/inferencia_service.py",
  "features/inferencia/tipos.py",
  "features/inferencia/config_inferencia.yaml",
  "docs/modulos/inferencia.md",
  "tests/inferencia/test_transcripcion_audio.py",
]
crea = ["docs/modulos/inferencia.md", "tests/inferencia/test_transcripcion_audio.py"]
consume = []
arbitro = "tests/inferencia/test_transcripcion_audio.py; tests/inferencia; tests/test_firmas_compuertas.py; arnés Exit Code 0"

[limites]
"features/inferencia/inferencia_service.py" = "Solo transcribir y la extracción del reintento y de la reserva de cuota a una función privada compartida, sin cambiar la conducta de generar."
"features/inferencia/tipos.py" = "Solo Transcripcion."
"features/inferencia/config_inferencia.yaml" = "Solo la clave audio."
"docs/modulos/inferencia.md" = "Archivo nuevo, solo la sección de la transcripción."
```
Entregables: `InferenciaService.transcribir` convierte un audio en texto con Gemini en Vertex, con la falla cerrada, la lista blanca, el tope diario, el plazo y el único reintento de `generar`. El audio se procesa y se descarta: ninguna parte de la sala lo conserva. La voz se rige por la LOPDP (ADR-0021, Enmienda 5). El tráfico real con audio se enciende solo con las condiciones de esa enmienda cumplidas.

### T-426 — Canal WhatsApp: `CanalWhatsappService.con_audio`, el audio se entrega a una función y se elimina siempre
`¤canal-whatsapp`
```toml
id = "T-426"
ola = 22
fase = 5
estado = "sellada"
sala = "canal_whatsapp"
rol = "¤¤integration-engineer"
requisitos = ["RF-GW-05"]
depende_de = ["T-101"]
bloqueada_por = []
propiedad = [
  "features/canal_whatsapp/canal_whatsapp_service.py",
  "features/canal_whatsapp/medios_internal.py",
  "features/canal_whatsapp/persistencia_internal.py",
  "docs/modulos/canal_whatsapp.md",
  "tests/canal_whatsapp/test_audio_efimero.py",
]
crea = ["tests/canal_whatsapp/test_audio_efimero.py"]
consume = ["seguridad_service", "observabilidad_service"]
arbitro = "tests/canal_whatsapp/test_audio_efimero.py; tests/canal_whatsapp; tests/test_firmas_compuertas.py; arnés Exit Code 0"

[limites]
"features/canal_whatsapp/canal_whatsapp_service.py" = "Solo el método con_audio."
"features/canal_whatsapp/medios_internal.py" = "Solo eliminar en AlmacenamientoMedios y GestorMedios.con_audio."
"features/canal_whatsapp/persistencia_internal.py" = "Solo eliminar_medio."
"docs/modulos/canal_whatsapp.md" = "Solo la sección del audio."
```
Entregables: `CanalWhatsappService.con_audio` entrega los bytes y el tipo MIME de un audio a una función y elimina siempre el medio, del almacén y de `canal.medios`, también cuando algo falla.

### T-428 — Seguridad: el detector de PII redacta correos con tilde y nombres propios sin introductor
`¤seguridad-canal`
```toml
id = "T-428"
ola = 22
fase = 5
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-SEC-05"]
depende_de = ["T-412", "T-413", "T-562", "T-423", "T-467"]
bloqueada_por = []
propiedad = [
  "features/seguridad/pii_internal.py",
  "features/seguridad/nombres_propios.yaml",
  "evals/pii_nombres.jsonl",
  "docs/modulos/seguridad.md",
  "tests/seguridad/test_pii_nombres_correos.py",
]
crea = ["features/seguridad/nombres_propios.yaml", "evals/pii_nombres.jsonl", "tests/seguridad/test_pii_nombres_correos.py"]
consume = []
arbitro = "tests/seguridad/test_pii_nombres_correos.py; tests/seguridad; arnés Exit Code 0"

[limites]
"features/seguridad/pii_internal.py" = "Solo RX_CORREO, RX_NOMBRE, la detección de nombres, la carga del archivo de nombres y el bucle de tokenizar que sustituye los candidatos en el texto (solo para los de tipo nombre, R12)."
"docs/modulos/seguridad.md" = "Solo la sección de la detección de nombres."
```
Entregables: El detector de PII redacta correos con tilde y nombres propios sin introductor (introductores de parentesco, tratamientos y un diccionario de nombres sin ambiguos), sin tokenizar palabras comunes ni lugares; falla cerrado si falta `nombres_propios.yaml`. Se mide con `evals/pii_nombres.jsonl`.

### T-450 — ARM Jarvis: publica los nombres de vendedor a roles autorizados
`¤arm-jarvis`
```toml
id = "T-450"
ola = 22
fase = 9
estado = "sellada"
sala = "arm_jarvis"
rol = "¤¤backend-developer"
requisitos = ["RF-ARM-08", "RF-SEC-05"]
depende_de = ["T-438"]
bloqueada_por = []
propiedad = [
  "features/arm_jarvis/arm_jarvis_service.py",
  "features/arm_jarvis/tipos.py",
  "tests/arm_jarvis/test_nombres_vendedores.py",
]
crea = ["tests/arm_jarvis/test_nombres_vendedores.py"]
consume = ["arm_jarvis_service"]
arbitro = "tests/arm_jarvis/test_nombres_vendedores.py; arnés Exit Code 0"
[limites]
"features/arm_jarvis/arm_jarvis_service.py" = "Solo el método nuevo nombres_vendedores y su exportación del error."
"features/arm_jarvis/tipos.py" = "Solo la excepción ConsultaNoAutorizada."
```
Entregables: `nombres_vendedores`. Bloquea pagar comisiones desde el tablero.

## Ola 23 — Cliente de Meta, filtro de transcripción, alertas y panel sin datos sembrados

### T-432 — Canal WhatsApp: el cliente real de la Cloud API de Meta
`¤canal-whatsapp`
```toml
id = "T-432"
ola = 23
fase = 5
estado = "sellada"
sala = "canal_whatsapp"
rol = "¤¤integration-engineer"
requisitos = ["RF-GW-05"]
depende_de = ["T-101", "T-426"]
bloqueada_por = []
propiedad = [
  "features/canal_whatsapp/cliente_meta_internal.py",
  "features/canal_whatsapp/canal_whatsapp_service.py",
  "docs/modulos/canal_whatsapp.md",
  "tests/canal_whatsapp/test_cliente_meta.py",
]
crea = ["features/canal_whatsapp/cliente_meta_internal.py", "tests/canal_whatsapp/test_cliente_meta.py"]
consume = []
arbitro = "tests/canal_whatsapp/test_cliente_meta.py; tests/canal_whatsapp; tests/test_firmas_compuertas.py; tests/test_estructura_adpa.py; arnés Exit Code 0"

[limites]
"features/canal_whatsapp/canal_whatsapp_service.py" = "Solo la función pública crear_cliente_meta y su entrada en __all__."
"docs/modulos/canal_whatsapp.md" = "Solo la sección del cliente de Meta."
```
Entregables: La sala `canal_whatsapp` trae el cliente real de la Cloud API de Meta (`enviar`, `obtener_url_medio`, `descargar_bytes`), con un solo intento por llamada, plazo, URL de descarga acotada a los dominios de Meta, sin redirecciones, tamaño máximo y sin el token en repr, mensajes ni logs. `crear_cliente_meta` devuelve `None` si faltan `META_ACCESS_TOKEN` o `META_PHONE_NUMBER_ID`.

### T-433 — Seguridad: `filtrar_transcripcion`, cada audio cuenta una sola vez en el límite de tasa
`¤seguridad-canal`
```toml
id = "T-433"
ola = 23
fase = 5
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-SEC-03"]
depende_de = ["T-422", "T-423", "T-428"]
bloqueada_por = []
propiedad = [
  "features/seguridad/seguridad_service.py",
  "docs/modulos/seguridad.md",
  "tests/seguridad/test_t433_filtrar_transcripcion.py",
]
crea = ["tests/seguridad/test_t433_filtrar_transcripcion.py"]
consume = []
arbitro = "tests/seguridad/test_t433_filtrar_transcripcion.py; tests/seguridad; tests/test_firmas_compuertas.py; arnés Exit Code 0"

[limites]
"features/seguridad/seguridad_service.py" = "Solo el método filtrar_transcripcion, las constantes y el import del registro de admisiones, la línea de __init__ que lo crea y, en filtrar_entrada, solo registrar la admisión justo antes de devolver el MensajeLimpio."
"docs/modulos/seguridad.md" = "Solo la sección del filtro de la transcripción y la línea del método en la compuerta."
```
Entregables: `SeguridadService.filtrar_transcripcion(admitido, texto)` filtra la transcripción de un mensaje ya admitido (bloqueo, inyección y tokenización con el titular) sin volver a contar el límite de tasa, sin consentimiento ni marcas, con admisiones de un solo uso por instancia que caducan (120 s, 1000 como máximo); solo la llama `app_core/lazo_huesped.py`.

### T-447 — Observabilidad: las alertas se notifican
`¤observabilidad`
```toml
id = "T-447"
ola = 23
fase = 9
estado = "sellada"
sala = "observabilidad"
rol = "¤¤devops-engineer"
requisitos = ["RF-OBS-04"]
depende_de = []
bloqueada_por = []
propiedad = [
  "features/observabilidad/observabilidad_service.py",
  "features/observabilidad/config_observabilidad.yaml",
  "tests/observabilidad/test_notificar_alertas.py",
]
crea = ["tests/observabilidad/test_notificar_alertas.py"]
consume = []
arbitro = "tests/observabilidad/test_notificar_alertas.py; arnés Exit Code 0"
[limites]
"features/observabilidad/observabilidad_service.py" = "Solo el parámetro nuevo del constructor y el método notificar_alertas."
"features/observabilidad/config_observabilidad.yaml" = "Solo alertas.repetir_min."
```
Entregables: `notificar_alertas` con transporte inyectable.

### T-449 — Panel operativo: sin datos sembrados
`¤panel-operativo`
```toml
id = "T-449"
ola = 23
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤backend-developer"
requisitos = ["RF-PAN-05", "RF-PAN-09"]
depende_de = ["T-437", "T-438"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/panel_operativo_service.py",
  "features/panel_operativo/ui/p06_cierre.ts",
  "tests/panel_operativo/test_sin_datos_sembrados.py",
  "tests/panel_operativo/test_avisos.py",
  "tests/panel_operativo/test_bff_admin.py",
  "tests/panel_operativo/test_reloj.py",
]
crea = ["tests/panel_operativo/test_sin_datos_sembrados.py"]
consume = ["pms_conector_service", "conocimiento_service", "arm_jarvis_service"]
arbitro = "tests/panel_operativo/test_sin_datos_sembrados.py; arnés Exit Code 0"
[limites]
"features/panel_operativo/panel_operativo_service.py" = "Solo las siembras del constructor (incluidas las plantillas aprobadas), propiedades, conocimiento, resumen_cierre y la comprobación nueva de cerrar_periodo."
"features/panel_operativo/ui/p06_cierre.ts" = "Solo el tipo y el texto de pendientes."
"tests/panel_operativo/test_avisos.py" = "Solo test_aviso_por_rol_gestor_y_lider, que crea su líder."
"tests/panel_operativo/test_bff_admin.py" = "Solo test_admin_gestion_usuarios_enmascaramiento_y_auditoria, que crea un usuario antes de listar."
"tests/panel_operativo/test_reloj.py" = "Solo test_r5_semillas."
```
Entregables: ningún número ni dato que no salga de los datos.

## Ola 24 — Audio en el lazo, evaluaciones de ventas, envío con falla cerrada y nombres en el tablero

### T-427 — Pasillo central: el lazo del huésped transcribe el audio (apagado por omisión)
`¤pasillo-central` `¤inferencia` `¤canal-whatsapp`
```toml
id = "T-427"
ola = 24
fase = 5
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤integration-engineer"
requisitos = ["RF-GW-05 (medios: recibe audio)", "RF-PRIV-01"]
depende_de = ["T-509", "T-425", "T-426", "T-432", "T-433"]
bloqueada_por = []
propiedad = [
  "app_core/lazo_huesped.py",
  "app_core/contenedor.py",
  ".env.example",
  "infra/gcp/cloudrun.yaml",
  "docs/modulos/app_core.md",
  "tests/app_core/test_lazo_audio.py",
]
crea = ["tests/app_core/test_lazo_audio.py"]
consume = ["canal_whatsapp_service", "inferencia_service", "seguridad_service", "agente_service"]
arbitro = "tests/app_core/test_lazo_audio.py; tests/app_core; tests/canal_whatsapp; arnés Exit Code 0"

[limites]
"app_core/lazo_huesped.py" = "Solo el camino del audio (R1 a R7, R12 y R13) y el parámetro audio_activo."
"app_core/contenedor.py" = "Solo la línea que construye LazoHuesped, para pasarle audio_activo, la construcción de CanalWhatsappService, para pasarle cliente_http=crear_cliente_meta(...), y enviar de _AdaptadorCanalParaArm (R15)."
".env.example" = "Solo la línea AUDIO_TRANSCRIPCION."
"infra/gcp/cloudrun.yaml" = "Solo la variable AUDIO_TRANSCRIPCION en env, sin secretKeyRef."
"docs/modulos/app_core.md" = "Solo la sección del audio en el lazo del huésped."
```
Entregables: `LazoHuesped` transcribe el audio del huésped después del aviso, filtra y tokeniza la transcripción y la atiende como un mensaje normal. Ningún paso guarda el audio. Un audio con texto también se transcribe y el agente recibe el texto y la transcripción. Si la transcripción falla, el huésped recibe la petición de explicarse (T-509), o solo se atiende su texto si lo trae. Cada audio cuenta una vez en el límite de tasa y, si el límite lo corta, recibe como mucho una petición de explicación por minuto. Nace apagado con `AUDIO_TRANSCRIPCION=0`. `AUDIO_TRANSCRIPCION` sigue en `0` hasta cumplir las condiciones de la Enmienda 5 del ADR-0021.

### T-431 — Observabilidad: las evaluaciones de ventas pasan una seguridad real al ARM
`¤arm-jarvis`
```toml
id = "T-431"
ola = 24
fase = 5
estado = "sellada"
sala = "observabilidad"
rol = "¤¤integration-engineer"
requisitos = ["RF-SEC-05"]
depende_de = ["T-416"]
bloqueada_por = []
propiedad = [
  "features/observabilidad/observabilidad_service.py",
  "scripts/run_evals.py",
  "tests/observabilidad/test_ventas_con_seguridad.py",
]
crea = ["tests/observabilidad/test_ventas_con_seguridad.py"]
consume = ["seguridad_service"]
arbitro = "tests/observabilidad/test_ventas_con_seguridad.py; tests/observabilidad; tests/arm_jarvis; arnés Exit Code 0"

[limites]
"features/observabilidad/observabilidad_service.py" = "Solo la construcción de la suite ventas."
"scripts/run_evals.py" = "Solo la construcción de la suite ventas."
```
Entregables: Las dos evaluaciones de ventas (`ObservabilidadService.evaluar` y `scripts/run_evals.py`) construyen `ArmJarvisService` con una `seguridad` real, antes de que T-429 la haga obligatoria. Cada ficha toca solo su sala.

### T-440 — Canal WhatsApp: sin cliente de Meta, el envío falla cerrado
`¤canal-whatsapp`
```toml
id = "T-440"
ola = 24
fase = 9
estado = "sellada"
sala = "canal_whatsapp"
rol = "¤¤integration-engineer"
requisitos = ["RF-GW-02", "RF-GW-05"]
depende_de = ["T-426", "T-432"]
bloqueada_por = []
propiedad = [
  "features/canal_whatsapp/envio_internal.py",
  "features/canal_whatsapp/canal_whatsapp_service.py",
  "features/canal_whatsapp/cliente_meta_internal.py",
  "features/canal_whatsapp/medios_internal.py",
  "docs/modulos/canal_whatsapp.md",
  "tests/integracion/test_fase4.py",
  "tests/integracion/test_fase7.py",
  "tests/integracion/test_terminal_movil_despliegue.py",
  "tests/canal_whatsapp/test_t440_falla_cerrada.py",
]
crea = ["tests/canal_whatsapp/test_t440_falla_cerrada.py"]
consume = []
arbitro = "tests/canal_whatsapp/test_t440_falla_cerrada.py; arnés Exit Code 0"
[limites]
"features/canal_whatsapp/envio_internal.py" = "Solo _ejecutar_con_reintentos."
"features/canal_whatsapp/canal_whatsapp_service.py" = "Solo envio_disponible y su export (R9)."
"features/canal_whatsapp/cliente_meta_internal.py" = "Solo el atributo reintentable de ErrorClienteMeta y los puntos de ClienteMeta que lo fijan."
"features/canal_whatsapp/medios_internal.py" = "Solo la rama sin cliente y el log MEDIO_DESCARGADO de descargar_medio."
"docs/modulos/canal_whatsapp.md" = "Solo la sección nueva de esta ficha."
"tests/integracion/test_fase4.py" = "Solo inyectar el cliente de Meta simulado."
"tests/integracion/test_fase7.py" = "Solo inyectar el cliente de Meta simulado en la fixture contenedor_fase7 y en los tres casos citados en la spec, sin cambiar sus afirmaciones."
"tests/integracion/test_terminal_movil_despliegue.py" = "Solo inyectar el cliente de Meta simulado."
```
Entregables: nada marcado `sent` sin envío; registros sin identificadores en claro, tampoco en logs propios del cliente (A13); solo se reintenta lo que Meta no llegó a recibir (R7 y R8, enmienda del 2026-12-06).

### T-451 — Panel operativo: el tablero muestra el nombre del vendedor
`¤panel-operativo`
```toml
id = "T-451"
ola = 24
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤backend-developer"
requisitos = ["RF-PAN-04", "RF-SEC-05"]
depende_de = ["T-450", "T-449"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/panel_operativo_service.py",
  "features/panel_operativo/ui/p05_tablero.ts",
  "tests/panel_operativo/dobles.py",
  "tests/panel_operativo/test_nombres_en_tablero.py",
]
crea = ["tests/panel_operativo/test_nombres_en_tablero.py"]
consume = ["arm_jarvis_service"]
arbitro = "tests/panel_operativo/test_nombres_en_tablero.py; arnés Exit Code 0"
[limites]
"features/panel_operativo/panel_operativo_service.py" = "Solo tablero_comisiones y sus auxiliares privados."
"features/panel_operativo/ui/p05_tablero.ts" = "Solo el aviso de nombres no disponibles."
"tests/panel_operativo/dobles.py" = "Solo añade nombres_vendedores a DobleArmJarvisService."
```
Entregables: nombre para líder o administrador; sin nombre, el código rotulado.

## Ola 25 — Seguridad en el ARM, arranque productivo, alta de vendedores y transporte de alertas

### T-429 — ARM «Jarvis»: `seguridad` obligatoria en `ArmJarvisService` y retiro del doble por defecto
`¤arm-jarvis`
```toml
id = "T-429"
ola = 25
fase = 5
estado = "pendiente"
sala = "arm_jarvis"
rol = "¤¤integration-engineer"
requisitos = ["RF-SEC-05"]
depende_de = ["T-407", "T-507", "T-431"]
bloqueada_por = []
propiedad = [
  "features/arm_jarvis/arm_jarvis_service.py",
  "tests/agente/test_sin_doble_seguridad_en_servicios.py",
  "tests/arm_jarvis/test_ventas_multiples.py",
  "tests/arm_jarvis/test_asistente_lider.py",
  "tests/arm_jarvis/test_notificacion.py",
  "tests/arm_jarvis/test_tablero.py",
  "tests/arm_jarvis/test_comision.py",
  "tests/arm_jarvis/test_ingesta.py",
  "tests/arm_jarvis/test_consulta_comision.py",
  "tests/arm_jarvis/test_estados.py",
  "tests/arm_jarvis/test_ticket.py",
  "tests/test_contratos_compuertas_vs_dobles.py",
  "docs/modulos/arm_jarvis.md",
  "tests/arm_jarvis/test_seguridad_obligatoria.py",
]
crea = ["tests/arm_jarvis/test_seguridad_obligatoria.py"]
consume = ["seguridad_service"]
arbitro = "tests/arm_jarvis/test_seguridad_obligatoria.py; tests/arm_jarvis; tests/observabilidad; tests/agente/test_sin_doble_seguridad_en_servicios.py; arnés Exit Code 0"

[limites]
"features/arm_jarvis/arm_jarvis_service.py" = "Solo el constructor (seguridad obligatoria) y el import de DobleSeguridad."
"tests/agente/test_sin_doble_seguridad_en_servicios.py" = "Solo retirar EXCEPCIONES."
"tests/test_contratos_compuertas_vs_dobles.py" = "Solo pasar seguridad= en cada construcción."
"docs/modulos/arm_jarvis.md" = "Solo la línea de la compuerta."
```
Entregables: `ArmJarvisService` exige `seguridad` y retira el doble por defecto; se retira la excepción nominal de T-407. Los nueve archivos de `tests/arm_jarvis/` de la propiedad solo pasan `seguridad=` en cada construcción. De otra sala toca solo pruebas con su límite (`tests/agente/test_sin_doble_seguridad_en_servicios.py` y `tests/test_contratos_compuertas_vs_dobles.py`). El código de `observabilidad` y `scripts/run_evals.py` lo cambia T-431 antes, en la ola 24.

### T-430 — Pasillo central: el arranque productivo exige PostgreSQL y Vertex configurado
`¤pasillo-central`
```toml
id = "T-430"
ola = 25
fase = 5
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤solutions-architect"
requisitos = ["RNF-18"]
depende_de = ["T-412", "T-427"]
bloqueada_por = []
propiedad = [
  "app_core/contenedor.py",
  "docs/modulos/app_core.md",
  "docs/modulos/observabilidad.md",
  "tests/app_core/test_o1_entorno_cuota.py",
  "tests/app_core/test_r4_cuota_produccion.py",
  "tests/app_core/test_inferencia_obligatoria_en_produccion.py",
]
crea = ["tests/app_core/test_inferencia_obligatoria_en_produccion.py"]
consume = ["inferencia_service"]
arbitro = "tests/app_core/test_inferencia_obligatoria_en_produccion.py; tests/app_core/test_o1_entorno_cuota.py; tests/app_core/test_r4_cuota_produccion.py; arnés Exit Code 0"

[limites]
"app_core/contenedor.py" = "Solo las dos comprobaciones nuevas (PostgreSQL, justo después de la de la bóveda; inferencia, justo después de construir InferenciaService)."
"docs/modulos/app_core.md" = "Solo la sección del arranque productivo."
"docs/modulos/observabilidad.md" = "Solo el punto del runbook de la cuota sobre APP_ENV=produccion sin PostgreSQL."
"tests/app_core/test_o1_entorno_cuota.py" = "Solo los cuerpos de test_r1_cloud_run_sin_postgres_niega_sea_cual_sea_app_env, test_r1_app_env_desconocido_sin_postgres_niega y test_r3_con_clave_configurada_arranca, sus ayudantes y la línea del docstring sobre R2."
"tests/app_core/test_r4_cuota_produccion.py" = "Solo los cuerpos de test_r4_produccion_sin_database_url_no_tiene_tope y test_r4_produccion_con_sqlite_no_tiene_tope y su docstring."
```
Entregables: El arranque productivo falla cerrado con un mensaje fijo si no hay PostgreSQL, si la inferencia está mal configurada (proyecto, región, clave de API o SDK) o si la bóveda no tiene clave.

### T-454 — Panel operativo: el alta de un vendedor lo registra en el ARM
`¤panel-operativo`
```toml
id = "T-454"
ola = 25
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤backend-developer"
requisitos = ["RF-ARM-01", "RF-PAN-09"]
depende_de = ["T-449", "T-450", "T-451", "T-462"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/panel_operativo_service.py",
  "features/panel_operativo/bff_internal.py",
  "tests/panel_operativo/dobles.py",
  "tests/panel_operativo/test_t454_alta_vendedor.py",
]
crea = ["tests/panel_operativo/test_t454_alta_vendedor.py"]
consume = ["arm_jarvis_service", "seguridad_service"]
arbitro = "tests/panel_operativo/test_t454_alta_vendedor.py; arnés Exit Code 0"
[limites]
"features/panel_operativo/panel_operativo_service.py" = "Solo editar_usuario."
"features/panel_operativo/bff_internal.py" = "Solo administrar_usuario_endpoint."
"tests/panel_operativo/dobles.py" = "Solo añade registrar_vendedor y nombres_vendedores al doble del ARM identificar e identificador_de_numero al de seguridad si faltan."
```
Entregables: alta y baja de vendedor completas; sin ellas el tablero no tiene nombres.

### T-455 — Observabilidad: transporte real de alertas por registro
`¤observabilidad`
```toml
id = "T-455"
ola = 25
fase = 9
estado = "sellada"
sala = "observabilidad"
rol = "¤¤devops-engineer"
requisitos = ["RF-OBS-04"]
depende_de = ["T-447"]
bloqueada_por = []
propiedad = [
  "features/observabilidad/observabilidad_service.py",
  "tests/observabilidad/test_t455_transporte_alertas.py",
]
crea = ["tests/observabilidad/test_t455_transporte_alertas.py"]
consume = []
arbitro = "tests/observabilidad/test_t455_transporte_alertas.py; arnés Exit Code 0"
[limites]
"features/observabilidad/observabilidad_service.py" = "Solo la función pública crear_transporte_alertas y su entrada en __all__."
```
Entregables: `crear_transporte_alertas`.

## Ola 26 — Manifiestos completos, producción sin dobles, Web Push y alertas sin sondeo por minuto

### T-441 — Infraestructura: los manifiestos declaran todas las variables
`¤infra-hibrida`
```toml
id = "T-441"
ola = 26
fase = 9
estado = "pendiente"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RNF-10", "RNF-14"]
depende_de = ["T-412", "T-427", "T-462"]
bloqueada_por = []
propiedad = [
  "infra/gcp/cloudrun.yaml",
  "infra/gcp/cloudbuild.yaml",
  ".env.example",
  "compose.production.yaml",
  "tests/test_manifiestos_variables.py",
]
crea = ["tests/test_manifiestos_variables.py"]
consume = []
arbitro = "tests/test_manifiestos_variables.py; arnés Exit Code 0"
[limites]
"infra/gcp/cloudrun.yaml" = "Solo entradas nuevas en env."
"infra/gcp/cloudbuild.yaml" = "Solo las banderas --update-env-vars y --update-secrets y substitutions."
".env.example" = "Solo el renombrado de VAPID_SUBJECT a VAPID_CLAIMS_SUB y la entrada ID_USUARIO_KEY sin valor."
"compose.production.yaml" = "Solo el comentario de cabecera que lo marca obsoleto."
```
Entregables: manifiestos completos y prueba que los cruza con el código.

### T-442 — Pasillo central: producción no arranca con PMS o CRM de prueba
`¤pasillo-central`
```toml
id = "T-442"
ola = 26
fase = 9
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤solutions-architect"
requisitos = ["RF-PMS-02", "RF-CRM-02", "RNF-10"]
depende_de = ["T-430", "T-456", "T-462"]
bloqueada_por = []
propiedad = [
  "tests/app_core/test_vendedores_app.py",
  "app_core/contenedor.py",
  "docs/modulos/app_core.md",
  "tests/app_core/test_o1_entorno_cuota.py",
  "tests/app_core/test_inferencia_obligatoria_en_produccion.py",
  "tests/app_core/test_produccion_sin_dobles.py",
]
crea = ["tests/app_core/test_produccion_sin_dobles.py"]
consume = ["pms_conector_service", "crm_conector_service", "canal_whatsapp_service"]
arbitro = "tests/app_core/test_produccion_sin_dobles.py; arnés Exit Code 0"
[limites]
"app_core/contenedor.py" = "Solo _AdaptadorPMS, el secreto de eventos del CRM, la comprobación nueva y _AdaptadorCanalParaArm.enviar_plantilla."
"docs/modulos/app_core.md" = "Solo la sección del arranque productivo."
"tests/app_core/test_o1_entorno_cuota.py" = "Solo añadir al entorno de los casos de éxito PMS_PROVEEDOR, CRM_PROVEEDOR, CRM_EVENTS_SECRET, CRM_URL, CRM_TOKEN, CRM_INBOUND_WEBHOOK_URL e ID_USUARIO_KEY."
"tests/app_core/test_inferencia_obligatoria_en_produccion.py" = "Solo añadir al entorno de los casos de éxito PMS_PROVEEDOR, CRM_PROVEEDOR, CRM_EVENTS_SECRET, CRM_URL, CRM_TOKEN, CRM_INBOUND_WEBHOOK_URL e ID_USUARIO_KEY."
"tests/app_core/test_vendedores_app.py" = "Solo la aserción de :233 (A14): una entrada de rechazo en lugar de cero."
```
Entregables: arranque productivo sin dobles.

### T-444 — Panel operativo: Web Push cifrado y sin claves VAPID por defecto
`¤panel-operativo`
```toml
id = "T-444"
ola = 26
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤backend-developer"
requisitos = ["RF-PAN-11", "RF-PAN-12"]
depende_de = ["T-439", "T-524"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/webpush_internal.py",
  "features/panel_operativo/panel_operativo_service.py",
  "features/panel_operativo/estaticos/app.js",
  "tests/panel_operativo/test_webpush.py",
  "tests/panel_operativo/test_avisos.py",
  "tests/integracion/test_terminal_movil_despliegue.py",
]
crea = ["features/panel_operativo/webpush_internal.py", "tests/panel_operativo/test_webpush.py"]
consume = []
arbitro = "tests/panel_operativo/test_webpush.py; arnés Exit Code 0"
[limites]
"features/panel_operativo/panel_operativo_service.py" = "Solo las claves VAPID del constructor, _enviar_push_http, obtener_vapid_public_key y el método nuevo webpush_configurado."
"features/panel_operativo/estaticos/app.js" = "Solo activarAvisosWebPush."
"tests/panel_operativo/test_avisos.py" = "Solo la fixture, para dar claves de prueba generadas al vuelo."
"tests/integracion/test_terminal_movil_despliegue.py" = "Solo dar claves de prueba generadas al vuelo a las pruebas que piden la clave pública."
```
Entregables: RFC 8291 y 8292; sin claves, avisos apagados.

### T-541 — Seguridad: diario de supresiones fuera de la base y su reaplicación tras restaurar
`¤seguridad-canal`
```toml
id = "T-541"
ola = 26
fase = 9
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-PRIV-04", "RNF-15"]
depende_de = ["T-433"]
bloqueada_por = []
propiedad = [
  "features/seguridad/diario_supresiones_internal.py",
  "features/seguridad/titulares_internal.py",
  "features/seguridad/seguridad_service.py",
  "features/seguridad/config_seguridad.yaml",
  "docs/modulos/seguridad.md",
  "tests/seguridad/test_t541_diario_supresiones.py",
]
crea = ["features/seguridad/diario_supresiones_internal.py", "tests/seguridad/test_t541_diario_supresiones.py"]
consume = []
arbitro = "tests/seguridad/test_t541_diario_supresiones.py; tests/seguridad; arnés Exit Code 0"
[limites]
"features/seguridad/titulares_internal.py" = "Solo ejecutar_criptoborrado y la reaplicación del borrado sin volver a escribir el diario."
"features/seguridad/seguridad_service.py" = "Solo reaplicar_supresiones, la construcción del diario (con el parámetro diario y el diario efímero), la expansión de DIARIO_SUPRESIONES_URI en cargar_config, la clave diario_supresiones_efimero de estado() y el punto de entrada de línea de órdenes."
"features/seguridad/config_seguridad.yaml" = "Solo la clave diario_supresiones."
"docs/modulos/seguridad.md" = "Solo la sección nueva del diario de supresiones."
```
Entregables: cada criptoborrado escribe antes su entrada en el diario (falla cerrada si no puede) y `reaplicar_supresiones(desde)` vuelve a borrar lo suprimido después de la fecha de una copia restaurada. ADR-0028 (Aceptado).

## Ola 27 — Tareas programadas, CRM no conectado, métricas con muestra y CRM sin envíos fingidos

### T-443 — Pasillo central: tareas programadas en Cloud Run, sin cierre automático
`¤pasillo-central`
```toml
id = "T-443"
ola = 27
fase = 9
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤devops-engineer"
requisitos = ["RF-AG-08", "RF-CRM-04", "RF-PRIV-03", "RF-OBS-04"]
depende_de = ["T-441", "T-442", "T-455"]
bloqueada_por = []
propiedad = [
  "app_core/tareas_router.py",
  "app_core/main.py",
  "app_core/worker.py",
  "app_core/contenedor.py",
  "app_core/config_app.yaml",
  "infra/gcp/scheduler.yaml",
  "infra/gcp/cloudrun.yaml",
  "infra/gcp/cloudbuild.yaml",
  "docs/modulos/app_core.md",
  "tests/app_core/test_tareas_http.py",
]
crea = ["app_core/tareas_router.py", "infra/gcp/scheduler.yaml", "tests/app_core/test_tareas_http.py"]
consume = ["agente_service", "crm_conector_service", "seguridad_service", "observabilidad_service"]
arbitro = "tests/app_core/test_tareas_http.py; arnés Exit Code 0"
[limites]
"app_core/main.py" = "Solo montar el router."
"app_core/worker.py" = "Solo la fecha por omisión de checkin_del_dia, las funciones nuevas de las tareas y la retirada de cierre_periodo_comisiones."
"app_core/contenedor.py" = "Solo la construcción de ObservabilidadService, para pasarle transporte_alertas."
"app_core/config_app.yaml" = "Solo la entrada de la tarea de cierre."
"infra/gcp/cloudrun.yaml" = "Solo TAREAS_AUDIENCIA y TAREAS_CUENTA_SERVICIO."
"infra/gcp/cloudbuild.yaml" = "Solo TAREAS_AUDIENCIA y TAREAS_CUENTA_SERVICIO."
"docs/modulos/app_core.md" = "Solo la sección de las tareas programadas."
```
Entregables: tareas por HTTP autenticado, aviso de período listo y alertas cableadas.

### T-459 — Observabilidad: métricas sin muestra explícitas
`¤observabilidad`
```toml
id = "T-459"
ola = 27
fase = 9
estado = "pendiente"
sala = "observabilidad"
rol = "¤¤devops-engineer"
requisitos = ["RF-OBS-02", "RF-PAN-09"]
depende_de = ["T-455"]
bloqueada_por = []
propiedad = [
  "features/observabilidad/metricas_internal.py",
  "features/observabilidad/observabilidad_service.py",
  "features/observabilidad/tipos.py",
  "tests/observabilidad/test_t459_metricas_medidas.py",
]
crea = ["tests/observabilidad/test_t459_metricas_medidas.py"]
consume = []
arbitro = "tests/observabilidad/test_t459_metricas_medidas.py; arnés Exit Code 0"
[limites]
"features/observabilidad/metricas_internal.py" = "Solo la función nueva que decide qué métricas tienen muestra."
"features/observabilidad/observabilidad_service.py" = "Solo el método nuevo metricas_medidas y, en alertas_activas, el registro de indicadores sin muestra."
"features/observabilidad/tipos.py" = "Solo Metrica.valor, que admite None."
```
Entregables: `metricas_medidas`.

### T-460 — CRM: sin URL no se finge el envío
`¤crm-conector`
```toml
id = "T-460"
ola = 27
fase = 9
estado = "sellada"
sala = "crm_conector"
rol = "¤¤integration-engineer"
requisitos = ["RF-CRM-04"]
depende_de = ["T-456"]
bloqueada_por = []
propiedad = [
  "features/crm_conector/http_internal.py",
  "features/crm_conector/tipos.py",
  "features/crm_conector/cola_internal.py",
  "tests/integracion/test_fase6.py",
  "tests/crm_conector/test_t460_sin_url.py",
]
crea = ["tests/crm_conector/test_t460_sin_url.py"]
consume = []
arbitro = "tests/crm_conector/test_t460_sin_url.py; arnés Exit Code 0"
[limites]
"features/crm_conector/http_internal.py" = "Solo _transporte_defecto."
"features/crm_conector/tipos.py" = "Solo la excepción nueva CRMSinConfigurar."
"features/crm_conector/cola_internal.py" = "Solo el manejo de CRMSinConfigurar en reintentar_publicacion_manual."
"tests/integracion/test_fase6.py" = "Solo inyectar el transporte en los tres casos que publican."
```
Entregables: el transporte sin URL falla y la venta queda en la cola.

**contrato_pendiente:** la publicación sin URL cuenta como intento y fija `proximo_intento`; corregirlo es de otra ficha.

## Ola 28 — Arranque del panel, salud sin cifras fijas, embeddings y almacén de medios

### T-448 — Pasillo central: arranque del panel en producción
`¤pasillo-central`
```toml
id = "T-448"
ola = 28
fase = 9
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤solutions-architect"
requisitos = ["RF-PAN-01", "RF-PAN-11", "RNF-10"]
depende_de = ["T-439", "T-430", "T-442", "T-444"]
bloqueada_por = []
propiedad = [
  "app_core/contenedor.py",
  "docs/modulos/app_core.md",
  "tests/app_core/test_o1_entorno_cuota.py",
  "tests/app_core/test_inferencia_obligatoria_en_produccion.py",
  "tests/app_core/test_produccion_sin_dobles.py",
  "tests/app_core/test_sal_panel_en_produccion.py",
]
crea = ["tests/app_core/test_sal_panel_en_produccion.py"]
consume = ["panel_operativo_service", "anfitriones_service"]
arbitro = "tests/app_core/test_sal_panel_en_produccion.py; arnés Exit Code 0"
[limites]
"app_core/contenedor.py" = "Solo las dos comprobaciones nuevas tras construir el panel y el argumento anfitriones de PanelOperativoService."
"docs/modulos/app_core.md" = "Solo la sección del arranque productivo."
"tests/app_core/test_o1_entorno_cuota.py" = "Solo añadir las claves VAPID, generadas al vuelo, al entorno de los casos de éxito."
"tests/app_core/test_inferencia_obligatoria_en_produccion.py" = "Solo añadir las claves VAPID, generadas al vuelo, al entorno de los casos de éxito."
"tests/app_core/test_produccion_sin_dobles.py" = "Solo añadir las claves VAPID, generadas al vuelo, al entorno de los casos de éxito."
```
Entregables: secreto de sesión y claves VAPID obligatorios; anfitriones inyectados.

### T-446 — Canal WhatsApp: medios en Cloud Storage y purga según ADR-0025
`¤canal-whatsapp`
```toml
id = "T-446"
ola = 28
fase = 9
estado = "pendiente"
sala = "canal_whatsapp"
rol = "¤¤integration-engineer"
requisitos = ["RF-GW-05", "RNF-15", "RF-PRIV-03"]
depende_de = ["T-426", "T-440"]
bloqueada_por = []
propiedad = [
  "features/canal_whatsapp/almacen_gcs_internal.py",
  "features/canal_whatsapp/medios_internal.py",
  "features/canal_whatsapp/persistencia_internal.py",
  "features/canal_whatsapp/canal_whatsapp_service.py",
  "features/canal_whatsapp/config_canal_whatsapp.yaml",
  "docs/modulos/canal_whatsapp.md",
  "tests/canal_whatsapp/test_almacen_medios.py",
]
crea = ["features/canal_whatsapp/almacen_gcs_internal.py", "tests/canal_whatsapp/test_almacen_medios.py"]
consume = []
arbitro = "tests/canal_whatsapp/test_almacen_medios.py; arnés Exit Code 0"
[limites]
"features/canal_whatsapp/medios_internal.py" = "Solo el almacén y el expira_en y la ubicación de lo guardado."
"features/canal_whatsapp/persistencia_internal.py" = "Solo la consulta de medios con su remitente y la fecha del último mensaje de la conversación."
"features/canal_whatsapp/canal_whatsapp_service.py" = "Solo la elección del almacén, purgar_medios y borrar_medios_de."
"features/canal_whatsapp/config_canal_whatsapp.yaml" = "Solo medios.bucket."
"docs/modulos/canal_whatsapp.md" = "Solo la sección nueva de esta ficha."
```
Entregables: los medios sobreviven a una instancia nueva, vencen según ADR-0025 y se borran a pedido.

### T-527 — Seguridad: `evaluar_pii` mide con una bóveda propia en memoria
`¤seguridad-canal`
```toml
id = "T-527"
ola = 28
fase = 9
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-SEC-05"]
depende_de = ["T-413"]
bloqueada_por = []
propiedad = [
  "features/seguridad/seguridad_service.py",
  "tests/seguridad/test_t413b_boveda_propia.py",
]
crea = ["tests/seguridad/test_t413b_boveda_propia.py"]
consume = []
arbitro = "tests/seguridad/test_t413b_boveda_propia.py; tests/seguridad/test_evaluar_pii.py; arnés Exit Code 0"
[limites]
"features/seguridad/seguridad_service.py" = "Solo evaluar_pii."
```
Entregables: la evaluación de PII no deja filas en la bóveda de la instancia; las métricas no cambian.

### T-528 — Observabilidad: sin bloque `alertas`, `ErrorObservabilidad` y no `KeyError`
`¤observabilidad`
```toml
id = "T-528"
ola = 28
fase = 9
estado = "pendiente"
sala = "observabilidad"
rol = "¤¤devops-engineer"
requisitos = ["RF-OBS-04"]
depende_de = ["T-455"]
bloqueada_por = []
propiedad = [
  "features/observabilidad/observabilidad_service.py",
  "tests/observabilidad/test_t455b_alertas_ausentes.py",
]
crea = ["tests/observabilidad/test_t455b_alertas_ausentes.py"]
consume = []
arbitro = "tests/observabilidad/test_t455b_alertas_ausentes.py; tests/observabilidad/test_t455_transporte_alertas.py; arnés Exit Code 0"
[limites]
"features/observabilidad/observabilidad_service.py" = "Solo la lectura de alertas.canal_aviso en crear_transporte_alertas."
```
Entregables: una configuración sin `alertas`, o con `alertas` que no es un mapa, falla al construir con `ErrorObservabilidad`.

## Ola 29 — Identificadores, token del remitente y retención de medios

### T-469 — Pasillo central: la retención programada alcanza a los medios
`¤pasillo-central` `¤canal-whatsapp`
```toml
id = "T-469"
ola = 29
fase = 9
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤devops-engineer"
requisitos = ["RF-PRIV-03", "RF-PRIV-04"]
depende_de = ["T-430", "T-442", "T-443", "T-446", "T-448"]
bloqueada_por = []
propiedad = [
  "app_core/worker.py",
  "app_core/contenedor.py",
  "docs/modulos/app_core.md",
  "infra/gcp/medios_lifecycle.json",
  "tests/app_core/test_purga_medios.py",
  "tests/app_core/test_o1_entorno_cuota.py",
  "tests/app_core/test_r4_cuota_produccion.py",
  "tests/app_core/test_inferencia_obligatoria_en_produccion.py",
  "tests/app_core/test_produccion_sin_dobles.py",
  "tests/app_core/test_sal_panel_en_produccion.py",
]
crea = ["infra/gcp/medios_lifecycle.json", "tests/app_core/test_purga_medios.py"]
consume = ["canal_whatsapp_service", "seguridad_service"]
arbitro = "tests/app_core/test_purga_medios.py; arnés Exit Code 0"
[limites]
"app_core/worker.py" = "Solo purgar_retencion."
"app_core/contenedor.py" = "Solo la comprobación del bucket en el arranque productivo."
"docs/modulos/app_core.md" = "Solo la sección de la retención de medios."
"tests/app_core/test_o1_entorno_cuota.py" = "Solo añadir S3_BUCKET al entorno de los casos de éxito."
"tests/app_core/test_r4_cuota_produccion.py" = "Solo añadir S3_BUCKET al entorno de los casos de éxito."
"tests/app_core/test_inferencia_obligatoria_en_produccion.py" = "Solo añadir S3_BUCKET al entorno de los casos de éxito."
"tests/app_core/test_produccion_sin_dobles.py" = "Solo añadir S3_BUCKET al entorno de los casos de éxito."
"tests/app_core/test_sal_panel_en_produccion.py" = "Solo añadir S3_BUCKET al entorno de los casos de éxito."
```
Entregables: la tarea de retención purga canal.medios y se declara la regla de ciclo de vida de los audios.

### T-463 — Seguridad: token del remitente con clave secreta
`¤seguridad-canal`
```toml
id = "T-463"
ola = 29
fase = 9
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-SEC-05"]
depende_de = ["T-462"]
bloqueada_por = []
propiedad = [
  "features/seguridad/identidad_internal.py",
  "features/seguridad/identificadores_internal.py",
  "features/seguridad/seguridad_service.py",
  "tests/seguridad/test_t463_token_con_clave.py",
]
crea = ["tests/seguridad/test_t463_token_con_clave.py"]
consume = []
arbitro = "tests/seguridad/test_t463_token_con_clave.py; arnés Exit Code 0"
[limites]
"features/seguridad/identidad_internal.py" = "Solo el cálculo de remitente_token y el recálculo de seguridad.huespedes."
"features/seguridad/identificadores_internal.py" = "Solo la derivación y el recálculo del token."
"features/seguridad/seguridad_service.py" = "Solo la inyección de la clave en la identidad y recalcular_token."
```
Entregables: token HMAC y recálculo de lo guardado.

### T-529 — Herramientas: el id de respaldo de la incidencia pasa a 5 dígitos
`¤herramientas-glamping`
```toml
id = "T-529"
ola = 29
fase = 9
estado = "pendiente"
sala = "herramientas_glamping"
rol = "¤¤backend-developer"
requisitos = ["RF-SEC-05"]
depende_de = ["T-419"]
bloqueada_por = []
propiedad = [
  "features/herramientas_glamping/herramientas_internal.py",
  "tests/herramientas_glamping/test_t419_incidencia_id.py",
  "docs/modulos/herramientas_glamping.md",
]
crea = []
consume = ["pms_conector_service"]
arbitro = "tests/herramientas_glamping/test_t419_incidencia_id.py; arnés Exit Code 0"
[limites]
"features/herramientas_glamping/herramientas_internal.py" = "Solo el id de respaldo de reportar_incidencia."
"tests/herramientas_glamping/test_t419_incidencia_id.py" = "Solo test_r4 (cinco dígitos), test_r5 (documento) y dos casos nuevos: test_r3_variedad_y_anio_utc y test_r8_nada_mas_cambia."
"docs/modulos/herramientas_glamping.md" = "Solo la frase del id de respaldo."
```
Entregables: el id de respaldo es `I-<año UTC>-NNNNN`, que el pattern de T-419 ya admite; la prueba de T-419 exige variedad, año UTC, el documento completo y que nada más cambie (precisiones de QA del 2026-12-07).

### T-531 — Conocimiento: el P95 de la evaluación RAG es el mejor de tres pasadas
`¤conocimiento-rag`
```toml
id = "T-531"
ola = 29
fase = 9
estado = "pendiente"
sala = "conocimiento"
rol = "¤¤data-engineer"
requisitos = ["RF-RAG-04", "RF-OBS-03"]
depende_de = []
bloqueada_por = []
propiedad = [
  "features/conocimiento/evaluador_internal.py",
  "tests/conocimiento/test_t531_p95_mejor_de_tres.py",
]
crea = ["tests/conocimiento/test_t531_p95_mejor_de_tres.py"]
consume = []
arbitro = "tests/conocimiento/test_t531_p95_mejor_de_tres.py; tests/conocimiento; arnés Exit Code 0"
[limites]
"features/conocimiento/evaluador_internal.py" = "Solo la medición de latencia de evaluar_archivo y sus métricas nuevas."
```
Entregables: cada pregunta se mide tres veces con `time.perf_counter` y cuenta la menor; el P95 sale de esas mínimas y la evaluación informa también el P95 de CPU. La calidad no cambia.

## Ola 30 — Token del anfitrión y reconocimiento del vendedor

### T-466 — ARM Jarvis: reconoce al vendedor tras el cambio de token
`¤arm-jarvis`
```toml
id = "T-466"
ola = 30
fase = 9
estado = "pendiente"
sala = "arm_jarvis"
rol = "¤¤backend-developer"
requisitos = ["RF-ARM-01", "RF-SEC-05"]
depende_de = ["T-463"]
bloqueada_por = []
propiedad = [
  "features/arm_jarvis/arm_jarvis_service.py",
  "features/arm_jarvis/persistencia_internal.py",
  "tests/arm_jarvis/test_t466_tokens_vendedores.py",
]
crea = ["tests/arm_jarvis/test_t466_tokens_vendedores.py"]
consume = ["seguridad_service"]
arbitro = "tests/arm_jarvis/test_t466_tokens_vendedores.py; arnés Exit Code 0"
[limites]
"features/arm_jarvis/arm_jarvis_service.py" = "Solo el recálculo al construir."
"features/arm_jarvis/persistencia_internal.py" = "Solo la actualización de telefono_token."
```
Entregables: recálculo de telefono_token al construir.

### T-474 — Seguridad: identificadores de un teléfono sin escribir nada
`¤seguridad-canal`
```toml
id = "T-474"
ola = 30
fase = 9
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-PRIV-04", "RF-PRIV-05"]
depende_de = ["T-463"]
bloqueada_por = []
propiedad = [
  "features/seguridad/seguridad_service.py",
  "features/seguridad/identidad_internal.py",
  "tests/seguridad/test_t474_identificadores.py",
]
crea = ["tests/seguridad/test_t474_identificadores.py"]
consume = []
arbitro = "tests/seguridad/test_t474_identificadores.py; arnés Exit Code 0"
[limites]
"features/seguridad/seguridad_service.py" = "Solo el método identificadores_de."
"features/seguridad/identidad_internal.py" = "Solo extraer el cálculo que usa identificar."
```
Entregables: consulta sin efectos de remitente_token y numero_hash.

### T-473 — Pasillo central: la purga aplica los plazos de 30 días
`¤pasillo-central` `¤canal-whatsapp`
```toml
id = "T-473"
ola = 30
fase = 9
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤devops-engineer"
requisitos = ["RF-PRIV-03"]
depende_de = ["T-469", "T-470", "T-472"]
bloqueada_por = []
propiedad = [
  "app_core/worker.py",
  "docs/modulos/app_core.md",
  "tests/app_core/test_purga_medios.py",
  "tests/app_core/test_t473_plazos_medios.py",
]
crea = ["tests/app_core/test_t473_plazos_medios.py"]
consume = ["canal_whatsapp_service", "pms_conector_service"]
arbitro = "tests/app_core/test_t473_plazos_medios.py; arnés Exit Code 0"
[limites]
"app_core/worker.py" = "Solo el argumento checkout_de en purgar_retencion."
"docs/modulos/app_core.md" = "Solo la sección de la retención de medios."
"tests/app_core/test_purga_medios.py" = "Solo las afirmaciones sobre checkout_de y sobre la limitación documentada."
```
Entregables: la purga programada consulta el check-out de cada remitente.

### T-532 — Observabilidad: un rojo por latencia se distingue de un rojo por calidad
`¤observabilidad`
```toml
id = "T-532"
ola = 30
fase = 9
estado = "pendiente"
sala = "observabilidad"
rol = "¤¤devops-engineer"
requisitos = ["RF-OBS-03"]
depende_de = ["T-531", "T-431"]
bloqueada_por = []
propiedad = [
  "scripts/run_evals.py",
  "tests/observabilidad/test_t532_rojo_por_latencia.py",
]
crea = ["tests/observabilidad/test_t532_rojo_por_latencia.py"]
consume = ["conocimiento_service"]
arbitro = "tests/observabilidad/test_t532_rojo_por_latencia.py; arnés Exit Code 0"
[limites]
"scripts/run_evals.py" = "Solo la rama rag de evaluar_suite."
```
Entregables: `FALLO_LATENCIA` aparte de `FALLO_UMBRAL`, con el P95 de pared y el de CPU en el resumen; el límite de 150 ms y la salida con código 1 no cambian.

## Ola 31 — Borrado a pedido del titular desde el panel

### T-475 — Panel operativo: borrado a pedido del titular
`¤panel-operativo` `¤seguridad-canal`
```toml
id = "T-475"
ola = 31
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PRIV-04", "RF-PRIV-05", "RF-PAN-09"]
depende_de = ["T-446", "T-474"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/panel_operativo_service.py",
  "features/panel_operativo/bff_internal.py",
  "features/panel_operativo/estaticos/app.js",
  "tests/panel_operativo/dobles.py",
  "docs/modulos/panel_operativo.md",
  "tests/panel_operativo/test_t475_borrado_titular.py",
]
crea = ["tests/panel_operativo/test_t475_borrado_titular.py"]
consume = ["seguridad_service", "canal_whatsapp_service"]
arbitro = "tests/panel_operativo/test_t475_borrado_titular.py; arnés Exit Code 0"
[limites]
"features/panel_operativo/panel_operativo_service.py" = "Solo atender_borrado_titular y borrados_pendientes."
"features/panel_operativo/bff_internal.py" = "Solo las dos rutas de privacidad/borrados."
"features/panel_operativo/estaticos/app.js" = "Solo la sección de borrado de datos del administrador."
"tests/panel_operativo/dobles.py" = "Solo métodos nuevos en los dobles de seguridad y de canal."
"docs/modulos/panel_operativo.md" = "Solo la sección nueva de esta ficha."
```
Entregables: el administrador borra a pedido, con el plazo de 15 días a la vista. Requisito antes de producción.

### T-487 — Infraestructura: ingress, conector de VPC y manifiestos únicos
`¤infra-hibrida`
```toml
id = "T-487"
ola = 31
fase = 9
estado = "pendiente"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RNF-10", "RNF-14", "INV_RED_AISLADA", "INV_MISMO_COMPOSE"]
depende_de = ["T-441", "T-443", "T-440"]
bloqueada_por = []
propiedad = [
  "infra/gcp/cloudrun.yaml",
  "infra/gcp/cloudbuild.yaml",
  "infra/gcp/README.md",
  "tests/test_manifiestos_red.py",
]
crea = ["tests/test_manifiestos_red.py"]
consume = []
arbitro = "tests/test_manifiestos_red.py; arnés Exit Code 0"
[limites]
"infra/gcp/cloudrun.yaml" = "Solo las anotaciones de ingress y de red, y las variables META_PHONE_NUMBER_ID y META_WABA_ID en env, sin secretKeyRef."
"infra/gcp/cloudbuild.yaml" = "Solo las banderas de ingress y de red, el Job migrar, la retirada del paso de migración desde Cloud Build y sus sustituciones."
"infra/gcp/README.md" = "Solo la sección de red."
```
Entregables: conector de VPC, ingress y migraciones por el Job migrar, declarados y comprobados; `META_PHONE_NUMBER_ID` y `META_WABA_ID` en el manifiesto (R10), con lo que empieza el envío real por Meta: por eso depende de T-440.

### T-489 — Canal WhatsApp: los eventos entrantes se borran a los 7 días
`¤canal-whatsapp`
```toml
id = "T-489"
ola = 31
fase = 9
estado = "pendiente"
sala = "canal_whatsapp"
rol = "¤¤backend-developer"
requisitos = ["RF-PRIV-03"]
depende_de = ["T-446"]
bloqueada_por = []
propiedad = [
  "features/canal_whatsapp/canal_whatsapp_service.py",
  "features/canal_whatsapp/persistencia_internal.py",
  "features/canal_whatsapp/config_canal_whatsapp.yaml",
  "docs/modulos/canal_whatsapp.md",
  "tests/canal_whatsapp/test_t489_retencion_eventos.py",
]
crea = ["tests/canal_whatsapp/test_t489_retencion_eventos.py"]
consume = []
arbitro = "tests/canal_whatsapp/test_t489_retencion_eventos.py; arnés Exit Code 0"
[limites]
"features/canal_whatsapp/canal_whatsapp_service.py" = "Solo purgar_eventos."
"features/canal_whatsapp/persistencia_internal.py" = "Solo el borrado de eventos por antigüedad."
"features/canal_whatsapp/config_canal_whatsapp.yaml" = "Solo retencion.eventos_dias."
"docs/modulos/canal_whatsapp.md" = "Solo la sección nueva de esta ficha."
```
Entregables: purgar_eventos en la compuerta del canal.

### T-490 — Observabilidad: las trazas se borran a los 90 días
`¤observabilidad`
```toml
id = "T-490"
ola = 31
fase = 9
estado = "pendiente"
sala = "observabilidad"
rol = "¤¤backend-developer"
requisitos = ["RF-PRIV-03"]
depende_de = ["T-459"]
bloqueada_por = []
propiedad = [
  "features/observabilidad/observabilidad_service.py",
  "features/observabilidad/trazas_internal.py",
  "docs/modulos/observabilidad.md",
  "tests/observabilidad/test_t490_retencion_trazas.py",
]
crea = ["tests/observabilidad/test_t490_retencion_trazas.py"]
consume = []
arbitro = "tests/observabilidad/test_t490_retencion_trazas.py; arnés Exit Code 0"
[limites]
"features/observabilidad/observabilidad_service.py" = "Solo purgar_trazas."
"features/observabilidad/trazas_internal.py" = "Solo el borrado de trazas y tramos por antigüedad."
"docs/modulos/observabilidad.md" = "Solo la sección nueva de esta ficha."
```
Entregables: purgar_trazas en la compuerta de observabilidad.

## Ola 32 — Aviso con la voz y borrado en las salas

### T-476 — Seguridad: el aviso de privacidad informa la transcripción del audio
`¤seguridad-canal`
```toml
id = "T-476"
ola = 32
fase = 9
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-PRIV-01"]
depende_de = ["T-422", "T-474"]
bloqueada_por = []
propiedad = [
  "features/seguridad/consentimiento_internal.py",
  "docs/modulos/seguridad.md",
  "tests/seguridad/test_consentimiento.py",
  "tests/integracion/test_fase5.py",
  "tests/seguridad/test_identidad.py",
  "tests/seguridad/test_aviso_primer_mensaje.py",
  "tests/seguridad/test_t476_aviso_audio.py",
]
crea = ["tests/seguridad/test_t476_aviso_audio.py"]
consume = []
arbitro = "tests/seguridad/test_t476_aviso_audio.py; arnés Exit Code 0"
[limites]
"features/seguridad/consentimiento_internal.py" = "Solo el texto y la versión del aviso."
"docs/modulos/seguridad.md" = "Solo la sección del aviso."
"tests/seguridad/test_consentimiento.py" = "Solo las aserciones sobre la versión del aviso."
"tests/integracion/test_fase5.py" = "Solo las aserciones sobre la versión del aviso."
"tests/seguridad/test_identidad.py" = "Solo las aserciones sobre la versión del aviso."
"tests/seguridad/test_aviso_primer_mensaje.py" = "Solo el literal y la versión del aviso."
```
Entregables: el aviso versión 2.1 dice que el audio se convierte en texto, cuánto se conserva y que la voz no identifica.

### T-477 — Agente: borrar la memoria de conversación de un titular
`¤agente-conversacional`
```toml
id = "T-477"
ola = 32
fase = 9
estado = "pendiente"
sala = "agente"
rol = "¤¤backend-developer"
requisitos = ["RF-PRIV-04"]
depende_de = ["T-475"]
bloqueada_por = []
propiedad = [
  "features/agente/agente_service.py",
  "features/agente/memoria_internal.py",
  "docs/modulos/agente.md",
  "tests/agente/test_t477_borrado_titular.py",
]
crea = ["tests/agente/test_t477_borrado_titular.py"]
consume = []
arbitro = "tests/agente/test_t477_borrado_titular.py; arnés Exit Code 0"
[limites]
"features/agente/agente_service.py" = "Solo borrar_datos_de."
"features/agente/memoria_internal.py" = "Solo borrar_de_titular."
"docs/modulos/agente.md" = "Solo la sección nueva de esta ficha."
```
Entregables: se eliminan las conversaciones y los mensajes del remitente.

### T-478 — Canal WhatsApp: borrar metadatos y eventos de un titular
`¤canal-whatsapp`
```toml
id = "T-478"
ola = 32
fase = 9
estado = "pendiente"
sala = "canal_whatsapp"
rol = "¤¤backend-developer"
requisitos = ["RF-PRIV-04"]
depende_de = ["T-446", "T-475", "T-489"]
bloqueada_por = []
propiedad = [
  "features/canal_whatsapp/canal_whatsapp_service.py",
  "features/canal_whatsapp/persistencia_internal.py",
  "docs/modulos/canal_whatsapp.md",
  "tests/canal_whatsapp/test_t478_borrado_titular.py",
]
crea = ["tests/canal_whatsapp/test_t478_borrado_titular.py"]
consume = ["seguridad_service"]
arbitro = "tests/canal_whatsapp/test_t478_borrado_titular.py; arnés Exit Code 0"
[limites]
"features/canal_whatsapp/canal_whatsapp_service.py" = "Solo borrar_datos_de."
"features/canal_whatsapp/persistencia_internal.py" = "Solo las consultas y borrados de este pedido."
"docs/modulos/canal_whatsapp.md" = "Solo la sección nueva de esta ficha."
```
Entregables: se eliminan los medios, los metadatos de mensajes y los eventos entrantes del remitente.

### T-479 — PMS: anonimizar las reservas enlazadas a un titular
`¤pms-conector`
```toml
id = "T-479"
ola = 32
fase = 9
estado = "pendiente"
sala = "pms_conector"
rol = "¤¤backend-developer"
requisitos = ["RF-PRIV-04"]
depende_de = ["T-470", "T-475"]
bloqueada_por = []
propiedad = [
  "features/pms_conector/pms_conector_service.py",
  "features/pms_conector/persistencia_internal.py",
  "docs/modulos/pms_conector.md",
  "tests/pms_conector/test_t479_anonimizar_titular.py",
]
crea = ["tests/pms_conector/test_t479_anonimizar_titular.py"]
consume = []
arbitro = "tests/pms_conector/test_t479_anonimizar_titular.py; arnés Exit Code 0"
[limites]
"features/pms_conector/pms_conector_service.py" = "Solo anonimizar_titular, nombres_retenidos, borrados_vencidos y confirmar_borrado_vencido."
"features/pms_conector/persistencia_internal.py" = "Solo las consultas y cambios de este pedido."
"docs/modulos/pms_conector.md" = "Solo la sección nueva de esta ficha."
```
Entregables: se anonimizan las reservas terminadas; las vigentes conservan solo nombre y contacto hasta 30 días después del check-out.

## Ola 33 — Borrado: ventas y bóveda

### T-480 — ARM: anonimizar las ventas que nombran a un titular
`¤arm-jarvis`
```toml
id = "T-480"
ola = 33
fase = 9
estado = "pendiente"
sala = "arm_jarvis"
rol = "¤¤backend-developer"
requisitos = ["RF-PRIV-04"]
depende_de = ["T-466", "T-475"]
bloqueada_por = []
propiedad = [
  "features/arm_jarvis/arm_jarvis_service.py",
  "features/arm_jarvis/persistencia_internal.py",
  "features/arm_jarvis/config_arm_jarvis.yaml",
  "docs/modulos/arm_jarvis.md",
  "tests/arm_jarvis/test_t480_anonimizar_cliente.py",
]
crea = ["tests/arm_jarvis/test_t480_anonimizar_cliente.py"]
consume = ["seguridad_service"]
arbitro = "tests/arm_jarvis/test_t480_anonimizar_cliente.py; arnés Exit Code 0"
[limites]
"features/arm_jarvis/arm_jarvis_service.py" = "Solo anonimizar_cliente y anonimizar_vencidas."
"features/arm_jarvis/config_arm_jarvis.yaml" = "Solo la clave tributario."
"features/arm_jarvis/persistencia_internal.py" = "Solo las consultas y cambios de este pedido."
"docs/modulos/arm_jarvis.md" = "Solo la sección nueva de esta ficha."
```
Entregables: las ventas conservan solo la identidad tributaria mientras dure el plazo; el resto se anonimiza.

### T-482 — Seguridad: borrar la bóveda de las dos claves del titular y su ficha de huésped
`¤seguridad-canal`
```toml
id = "T-482"
ola = 33
fase = 9
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-PRIV-04"]
depende_de = ["T-476"]
bloqueada_por = []
propiedad = [
  "features/seguridad/seguridad_service.py",
  "features/seguridad/titulares_internal.py",
  "features/seguridad/pii_internal.py",
  "docs/modulos/seguridad.md",
  "tests/seguridad/test_t482_borrado_boveda.py",
]
crea = ["tests/seguridad/test_t482_borrado_boveda.py"]
consume = []
arbitro = "tests/seguridad/test_t482_borrado_boveda.py; arnés Exit Code 0"
[limites]
"features/seguridad/seguridad_service.py" = "Solo borrar_datos_de."
"features/seguridad/titulares_internal.py" = "Solo el borrado de este pedido."
"features/seguridad/pii_internal.py" = "Solo guardar la fila del teléfono del titular."
"docs/modulos/seguridad.md" = "Solo la sección nueva de esta ficha."
```
Entregables: no queda ningún valor descifrable del titular ni su ficha de huésped.

### T-484 — Inferencia: embeddings de Vertex
`¤inferencia`
```toml
id = "T-484"
ola = 33
fase = 9
estado = "pendiente"
sala = "inferencia"
rol = "¤¤integration-engineer"
requisitos = ["RF-RAG-03", "RF-PRIV-01"]
depende_de = ["T-425"]
bloqueada_por = []
propiedad = [
  "features/inferencia/inferencia_service.py",
  "features/inferencia/tipos.py",
  "features/inferencia/config_inferencia.yaml",
  "docs/modulos/inferencia.md",
  "tests/inferencia/test_t484_embeddings.py",
]
crea = ["tests/inferencia/test_t484_embeddings.py"]
consume = []
arbitro = "tests/inferencia/test_t484_embeddings.py; arnés Exit Code 0"
[limites]
"features/inferencia/inferencia_service.py" = "Solo embeber."
"features/inferencia/tipos.py" = "Solo Vectores."
"features/inferencia/config_inferencia.yaml" = "Solo la clave embeddings."
"docs/modulos/inferencia.md" = "Solo la sección de embeddings."
```
Entregables: InferenciaService.embeber con falla cerrada y tope diario.

### T-523 — Panel operativo: la auditoría del panel registra quién actuó
`¤panel-operativo`
```toml
id = "T-523"
ola = 33
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤backend-developer"
requisitos = ["RF-SEC-06", "RF-PAN-09"]
depende_de = ["T-437", "T-438"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/panel_operativo_service.py",
  "tests/panel_operativo/test_t523_auditoria_actor.py",
]
crea = ["tests/panel_operativo/test_t523_auditoria_actor.py"]
consume = ["seguridad_service (EventoAuditoria, Rol, auditar)", "observabilidad_service"]
arbitro = "tests/panel_operativo/test_t523_auditoria_actor.py; tests/panel_operativo; arnés Exit Code 0"
[limites]
"features/panel_operativo/panel_operativo_service.py" = "Solo _registrar_auditoria, _auditar_accion, sus llamadas (para pasar el rol) y el import de seguridad_service."
```
Entregables: cada acción del panel queda en el audit log con su usuario y su rol, no como «anonimo», y su evento de log ya no se pierde. Afecta a T-701 R14.

## Ola 34 — Borrado: CRM

### T-481 — CRM: borrar de la base local los datos de un titular
`¤crm-conector`
```toml
id = "T-481"
ola = 34
fase = 9
estado = "pendiente"
sala = "crm_conector"
rol = "¤¤backend-developer"
requisitos = ["RF-PRIV-04"]
depende_de = ["T-460", "T-480"]
bloqueada_por = []
propiedad = [
  "features/crm_conector/crm_conector_service.py",
  "features/crm_conector/persistencia_internal.py",
  "docs/modulos/crm_conector.md",
  "tests/crm_conector/test_t481_anonimizar_titular.py",
]
crea = ["tests/crm_conector/test_t481_anonimizar_titular.py"]
consume = []
arbitro = "tests/crm_conector/test_t481_anonimizar_titular.py; arnés Exit Code 0"
[limites]
"features/crm_conector/crm_conector_service.py" = "Solo anonimizar_titular."
"features/crm_conector/persistencia_internal.py" = "Solo las consultas y cambios de este pedido."
"docs/modulos/crm_conector.md" = "Solo la sección nueva de esta ficha."
```
Entregables: derivaciones y publicaciones locales quedan sin datos del titular.

### T-486 — Seguridad: saber si un texto trae datos personales sin escribir nada
`¤seguridad-canal`
```toml
id = "T-486"
ola = 34
fase = 9
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-PRIV-01"]
depende_de = ["T-428", "T-467", "T-482"]
bloqueada_por = []
propiedad = [
  "features/seguridad/seguridad_service.py",
  "features/seguridad/pii_internal.py",
  "docs/modulos/seguridad.md",
  "tests/seguridad/test_t486_contiene_pii.py",
]
crea = ["tests/seguridad/test_t486_contiene_pii.py"]
consume = []
arbitro = "tests/seguridad/test_t486_contiene_pii.py; arnés Exit Code 0"
[limites]
"features/seguridad/seguridad_service.py" = "Solo contiene_pii."
"features/seguridad/pii_internal.py" = "Solo separar la detección sin guardado."
"docs/modulos/seguridad.md" = "Solo la sección nueva de esta ficha."
```
Entregables: contiene_pii, sin efectos.

### T-491 — Pasillo central: la retención programada alcanza eventos y trazas
`¤pasillo-central`
```toml
id = "T-491"
ola = 34
fase = 9
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤devops-engineer"
requisitos = ["RF-PRIV-03"]
depende_de = ["T-469", "T-473", "T-479", "T-480", "T-482", "T-489", "T-490"]
bloqueada_por = []
propiedad = [
  "app_core/worker.py",
  "docs/modulos/app_core.md",
  "tests/app_core/test_purga_medios.py",
  "tests/app_core/test_t491_retencion_eventos_trazas.py",
]
crea = ["tests/app_core/test_t491_retencion_eventos_trazas.py"]
consume = ["canal_whatsapp_service", "observabilidad_service", "pms_conector_service", "arm_jarvis_service", "seguridad_service"]
arbitro = "tests/app_core/test_t491_retencion_eventos_trazas.py; arnés Exit Code 0"
[limites]
"app_core/worker.py" = "Solo purgar_retencion."
"docs/modulos/app_core.md" = "Solo la sección de la retención."
"tests/app_core/test_purga_medios.py" = "Solo las claves del resultado y los dobles."
```
Entregables: la tarea programada aplica eventos, trazas y los borrados diferidos de reservas y ventas.

### T-701 — Panel operativo (ADR-0010): inbox completo de conversaciones de huéspedes
`¤panel-operativo`
```toml
id = "T-701"
ola = 34
fase = 8
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-07 (extensión)", "TASK-008"]
depende_de = ["T-801", "T-523", "T-524", "T-525"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/bff_internal.py",
  "features/panel_operativo/panel_operativo_service.py",
  "features/panel_operativo/tipos.py",
  "features/panel_operativo/ui/p13_inbox_huespedes.ts",
  "features/panel_operativo/estaticos/app.js",
  "features/panel_operativo/estaticos/styles.css",
  "features/panel_operativo/ui/tests/bffSimulado.ts",
  "features/panel_operativo/ui/tests/inbox/inbox.spec.ts",
  "tests/panel_operativo/dobles.py",
  "tests/panel_operativo/test_bff_inbox.py",
  "tests/e2e/test_inbox_huespedes.py",
  "docs/modulos/panel_operativo.md",
]
crea = ["features/panel_operativo/ui/tests/inbox/inbox.spec.ts", "tests/panel_operativo/test_bff_inbox.py"]
consume = ["agente_service", "seguridad_service", "canal_whatsapp_service", "observabilidad_service"]
arbitro = "tests/e2e/test_inbox_huespedes.py; arnés Exit Code 0"
entorno_arbitro = "doble_testclient_fastapi"
fecha_arbitro = "2026-11-03"
comando_arbitro = "pytest tests/e2e/test_inbox_huespedes.py"

# Archivos compartidos dentro de la propia sala (rutas exactas de UX/UI, 2026-11-25). No son pruebas de otra sala (R2):
# el árbitro los admite como límite de alcance, no como permiso para tocar otra sala.
[limites]
"features/panel_operativo/estaticos/app.js" = "Solo el registro de la ruta y la navegación de P-13. No cambia el código de otras pantallas."
"features/panel_operativo/estaticos/styles.css" = "Solo añade clases con el prefijo .inbox-; el valor claro de --aviso pasa a #8A5300; y, solo en tema oscuro, el color del texto de .banner-offline y .boton-aviso pasa a var(--fondo). No cambia otros tokens ni otras propiedades de las clases que ya existen."
"features/panel_operativo/ui/tests/bffSimulado.ts" = "Solo añade respuestas simuladas de los endpoints del inbox. No cambia las que ya existen."
"tests/panel_operativo/dobles.py" = "Solo añade dobles para el inbox. No cambia los dobles que ya existen."
"docs/modulos/panel_operativo.md" = "Solo la sección de P-13."
```
Entregables: vista de inbox completo de conversaciones de huéspedes (`ADR-0010`, opción 2). **Estado:** Pendiente de validación e2e con navegador real (Playwright) y tráfico real de WhatsApp (validada con TestClient).

## Ola 35 — Borrado completo desde el panel

### T-483 — Panel operativo: el pedido de borrado alcanza todas las salas
`¤panel-operativo`
```toml
id = "T-483"
ola = 35
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤backend-developer"
requisitos = ["RF-PRIV-04", "RF-PRIV-05"]
depende_de = ["T-475", "T-477", "T-478", "T-479", "T-480", "T-481", "T-482"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/panel_operativo_service.py",
  "features/panel_operativo/persistencia_internal.py",
  "features/panel_operativo/estaticos/app.js",
  "tests/panel_operativo/dobles.py",
  "tests/panel_operativo/test_t475_borrado_titular.py",
  "docs/modulos/panel_operativo.md",
  "tests/panel_operativo/test_t483_borrado_completo.py",
]
crea = ["tests/panel_operativo/test_t483_borrado_completo.py"]
consume = ["seguridad_service", "canal_whatsapp_service", "agente_service", "pms_conector_service", "arm_jarvis_service", "crm_conector_service"]
arbitro = "tests/panel_operativo/test_t483_borrado_completo.py; arnés Exit Code 0"
[limites]
"features/panel_operativo/panel_operativo_service.py" = "Solo atender_borrado_titular."
"features/panel_operativo/persistencia_internal.py" = "Solo borrar notas y etiquetas de una conversación."
"features/panel_operativo/estaticos/app.js" = "Solo los mensajes de la sección de borrado de datos."
"tests/panel_operativo/dobles.py" = "Solo métodos nuevos en los dobles de las salas."
"tests/panel_operativo/test_t475_borrado_titular.py" = "Solo las aserciones sobre las salas que se llaman."
"docs/modulos/panel_operativo.md" = "Solo la sección del borrado de datos."
```
Entregables: el borrado a pedido recorre todas las salas, conserva solo lo que D1 y D2 ordenan y lo dice. Requisito antes de producción.

### T-445 — Conocimiento: embeddings de Vertex con corpus por audiencia
`¤conocimiento-rag`
```toml
id = "T-445"
ola = 35
fase = 9
estado = "pendiente"
sala = "conocimiento"
rol = "¤¤machine-learning-engineer"
requisitos = ["RF-RAG-03"]
depende_de = ["T-484", "T-486"]
bloqueada_por = []
propiedad = [
  "features/conocimiento/embeddings_internal.py",
  "features/conocimiento/conocimiento_service.py",
  "features/conocimiento/chunker_internal.py",
  "features/conocimiento/indexador_internal.py",
  "features/conocimiento/recuperador_internal.py",
  "features/conocimiento/persistencia_internal.py",
  "features/conocimiento/tipos.py",
  "features/conocimiento/config_conocimiento.yaml",
  "scripts/seed_knowledge.py",
  "docs/modulos/conocimiento.md",
  "tests/conocimiento/test_chunking.py",
  "tests/conocimiento/test_citacion.py",
  "tests/conocimiento/test_indexacion.py",
  "tests/conocimiento/test_recuperacion.py",
  "tests/integracion/test_fase3.py",
  "tests/observabilidad/test_t416_enrutador_con_seguridad.py",
  "tests/conocimiento/test_embeddings_reales.py",
]
crea = ["tests/conocimiento/test_embeddings_reales.py"]
consume = []
arbitro = "tests/conocimiento/test_embeddings_reales.py; arnés Exit Code 0"
[limites]
"features/conocimiento/embeddings_internal.py" = "Solo la elección del embebedor y la dimensión."
"features/conocimiento/conocimiento_service.py" = "Solo los argumentos embebedor y contiene_pii y la audiencia."
"features/conocimiento/chunker_internal.py" = "Solo la cabecera audiencia."
"features/conocimiento/indexador_internal.py" = "Solo el vector, la audiencia y el rechazo de datos personales."
"features/conocimiento/recuperador_internal.py" = "Solo el uso del vector guardado, la audiencia y la guarda de la consulta."
"features/conocimiento/persistencia_internal.py" = "Solo la columna audiencia y su filtro."
"features/conocimiento/tipos.py" = "Solo audiencia y el error de datos personales."
"features/conocimiento/config_conocimiento.yaml" = "Solo embeddings."
"scripts/seed_knowledge.py" = "Solo la audiencia de cada documento."
"docs/modulos/conocimiento.md" = "Solo la sección de embeddings y audiencia."
"tests/conocimiento/test_chunking.py" = "Solo la audiencia en las cabeceras de prueba."
"tests/conocimiento/test_citacion.py" = "Solo la audiencia en las cabeceras de prueba."
"tests/conocimiento/test_indexacion.py" = "Solo la audiencia en las cabeceras de prueba."
"tests/conocimiento/test_recuperacion.py" = "Solo la audiencia en las cabeceras de prueba."
"tests/integracion/test_fase3.py" = "Solo la audiencia en las cabeceras de prueba."
"tests/observabilidad/test_t416_enrutador_con_seguridad.py" = "Solo la audiencia en las cabeceras de prueba."
```
Entregables: búsqueda semántica con Vertex, sin datos personales y sin que lo interno llegue a un huésped.

### T-493 — Seguridad: todo numero_hash se calcula con clave
`¤seguridad-canal`
```toml
id = "T-493"
ola = 35
fase = 9
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-SEC-05", "RF-PRIV-04"]
depende_de = ["T-462", "T-463", "T-474", "T-482", "T-486", "T-541"]
bloqueada_por = []
propiedad = [
  "features/seguridad/identificadores_internal.py",
  "features/seguridad/numero_hash_internal.py",
  "features/seguridad/identidad_internal.py",
  "features/seguridad/seguridad_service.py",
  "features/seguridad/titulares_internal.py",
  "features/seguridad/diario_supresiones_internal.py",
  "docs/modulos/seguridad.md",
  "tests/seguridad/test_t493_numero_hash_con_clave.py",
]
crea = ["tests/seguridad/test_t493_numero_hash_con_clave.py", "features/seguridad/numero_hash_internal.py"]
consume = []
arbitro = "tests/seguridad/test_t493_numero_hash_con_clave.py; arnés Exit Code 0"
[limites]
"features/seguridad/identificadores_internal.py" = "Solo la derivación y el recálculo de numero_hash."
"features/seguridad/identidad_internal.py" = "Solo el cálculo y el uso de numero_hash."
"features/seguridad/seguridad_service.py" = "Solo la conversión al arrancar, la clave ausente y las entradas que reciben numero_hash o titular_hash."
"features/seguridad/titulares_internal.py" = "Solo la búsqueda de las filas de un titular."
"features/seguridad/diario_supresiones_internal.py" = "Solo el recálculo de titular_hash de las entradas del diario (R8)."
"docs/modulos/seguridad.md" = "Solo la sección nueva de esta ficha y la nota de rotación del diario de supresiones (R8)."
```
Entregables: ninguna tabla de seguridad permite recuperar un número probando.

### T-543 — ARM: el notificador no da por enviado un mensaje que el canal no envió
`¤arm-jarvis`
```toml
id = "T-543"
ola = 35
fase = 9
estado = "sellada"
sala = "arm_jarvis"
rol = "¤¤backend-developer"
requisitos = ["RF-ARM-06"]
depende_de = []
bloqueada_por = []
propiedad = [
  "tests/arm_jarvis/test_notificacion.py",
  "features/arm_jarvis/notificador_internal.py",
  "features/arm_jarvis/dobles_internal.py",
  "tests/arm_jarvis/test_t543_notificador_sin_falso_envio.py",
]
crea = ["tests/arm_jarvis/test_t543_notificador_sin_falso_envio.py"]
consume = []
arbitro = "tests/arm_jarvis/test_t543_notificador_sin_falso_envio.py; tests/arm_jarvis; arnés Exit Code 0"
[limites]
"features/arm_jarvis/dobles_internal.py" = "Solo lo que devuelven enviar y enviar_plantilla de DobleCanalWhatsApp y la clase nueva ResultadoEnvioDoble."
"tests/arm_jarvis/test_notificacion.py" = "Solo la aserción de :120, que pasa a error == excepcion y error_clase no vacío."
```
Entregables: `notificar_validacion` y `notificar_rechazo` devuelven `True` solo si el canal devolvió un resultado con `estado` `sent`, `delivered` o `read`; `None`, `failed`, un resultado sin `estado` o un canal sin método de envío acaban en `notificaciones_fallidas` sin texto del error y emiten el evento `NOTIFICACION_FALLIDA` sin destinatario. Prioridad media, antes del tráfico real.

## Ola 36 — Embeddings en producción

### T-485 — Pasillo central: el conocimiento recibe el embebedor y el detector
`¤pasillo-central`
```toml
id = "T-485"
ola = 36
fase = 9
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤integration-engineer"
requisitos = ["RF-RAG-03"]
depende_de = ["T-445", "T-469"]
bloqueada_por = []
propiedad = [
  "app_core/contenedor.py",
  "docs/modulos/app_core.md",
  "tests/app_core/test_t485_embeddings.py",
]
crea = ["tests/app_core/test_t485_embeddings.py"]
consume = ["conocimiento_service", "inferencia_service", "seguridad_service"]
arbitro = "tests/app_core/test_t485_embeddings.py; arnés Exit Code 0"
[limites]
"app_core/contenedor.py" = "Solo la construcción de ConocimientoService y el orden de InferenciaService."
"docs/modulos/app_core.md" = "Solo la sección de embeddings."
```
Entregables: producción usa Vertex para el conocimiento.

### T-488 — Infraestructura: retirar compose.production.yaml
`¤infra-hibrida`
```toml
id = "T-488"
ola = 36
fase = 9
estado = "pendiente"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RNF-14", "INV_MISMO_COMPOSE"]
depende_de = ["T-441", "T-443", "T-487"]
bloqueada_por = []
propiedad = [
  "compose.production.yaml",
  "compose.yaml",
  "scripts/arnes_glamping.py",
  "tests/test_compose.py",
  "tests/app_core/test_mcp_compose.py",
  "tests/integracion/test_aislamiento_produccion.py",
  "tests/test_manifiestos_variables.py",
  "tests/test_t488_sin_compose_de_produccion.py",
]
crea = ["tests/test_t488_sin_compose_de_produccion.py"]
consume = []
arbitro = "tests/test_t488_sin_compose_de_produccion.py; arnés Exit Code 0"
[limites]
"compose.production.yaml" = "Solo su eliminación."
"compose.yaml" = "Solo el comentario de cabecera."
"scripts/arnes_glamping.py" = "Solo validar_compose."
"tests/test_compose.py" = "Solo la prueba de la sobrescritura de producción."
"tests/app_core/test_mcp_compose.py" = "Solo las pruebas que leen la sobrescritura de producción."
"tests/integracion/test_aislamiento_produccion.py" = "Solo las pruebas que leen la sobrescritura de producción."
"tests/test_manifiestos_variables.py" = "Solo los casos de la sobrescritura de producción."
```
Entregables: un solo compose, el de desarrollo local.

### T-492 — Infraestructura: las copias de seguridad caducan a los 7 días
`¤infra-hibrida`
```toml
id = "T-492"
ola = 36
fase = 9
estado = "sellada"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RNF-15"]
depende_de = []
bloqueada_por = []
propiedad = [
  "infra/gcp/setup_cloud_sql.sh",
  "infra/backups/backup.sh",
  "infra/backups/README.md",
  "tests/test_t492_rotacion_copias.py",
]
crea = ["tests/test_t492_rotacion_copias.py"]
consume = []
arbitro = "tests/test_t492_rotacion_copias.py; arnés Exit Code 0"
[limites]
"infra/gcp/setup_cloud_sql.sh" = "Solo las banderas de retención de copias y de registros."
"infra/backups/backup.sh" = "Solo la eliminación de copias vencidas."
"infra/backups/README.md" = "Solo la rotación y la regla de restauración."
```
Entregables: rotación de 7 días declarada y comprobada.

### T-702 — Panel operativo: estado del asistente en el inicio (P-02), los handoffs (P-08) y la salud del sistema (P-11)
`¤panel-operativo`
```toml
id = "T-702"
ola = 36
fase = 8
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-09", "RF-AG-05"]
depende_de = ["T-417", "T-420", "T-701"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/bff_internal.py",
  "features/panel_operativo/panel_operativo_service.py",
  "features/panel_operativo/tipos.py",
  "features/panel_operativo/estaticos/app.js",
  "features/panel_operativo/estaticos/styles.css",
  "features/panel_operativo/ui/tests/asistente/estado.spec.ts",
  "features/panel_operativo/ui/tests/bffSimulado.ts",
  "tests/panel_operativo/dobles.py",
  "tests/panel_operativo/test_bff_estado_asistente.py",
  "docs/modulos/panel_operativo.md",
]
crea = ["features/panel_operativo/ui/tests/asistente/estado.spec.ts", "tests/panel_operativo/test_bff_estado_asistente.py"]
consume = ["agente_service (estado_asistente)", "seguridad_service", "observabilidad_service"]
arbitro = "tests/panel_operativo/test_bff_estado_asistente.py; features/panel_operativo/ui/tests/asistente/estado.spec.ts; arnés Exit Code 0"

# Archivos compartidos dentro de la propia sala; T-701 (ola 12) también los toca.
[limites]
"features/panel_operativo/bff_internal.py" = "Solo GET /inicio, GET /admin/salud y, si la especificación lo decide, el endpoint de handoffs (P-08) añaden estado_asistente a su respuesta."
"features/panel_operativo/panel_operativo_service.py" = "Solo lee agente.estado_asistente() para el inicio y para estado_sistema."
"features/panel_operativo/tipos.py" = "Solo añade el campo del estado del asistente a EstadoSistema."
"features/panel_operativo/estaticos/app.js" = "Solo muestra el estado del asistente en las vistas de inicio, de salud y de handoffs (P-08)."
"features/panel_operativo/estaticos/styles.css" = "Solo añade clases .asistente-; no cambia tokens ni clases existentes."
"features/panel_operativo/ui/tests/bffSimulado.ts" = "Solo añade las respuestas simuladas de estado_asistente; no cambia las que ya existen."
"tests/panel_operativo/dobles.py" = "Solo añade estado_asistente a DobleAgenteService; no cambia los dobles existentes."
"docs/modulos/panel_operativo.md" = "Solo las secciones de P-02, P-08 y de salud del sistema (P-11)."
```
Entregables: `GET /inicio` (`bff_internal.py`, `inicio_endpoint`) y `GET /admin/salud` (`bff_internal.py`, `salud_sistema_endpoint`, que sirve `PanelOperativoService.estado_sistema`) exponen el `EstadoAsistente` que devuelve `agente.estado_asistente()` por la compuerta. La interfaz lo muestra en el inicio, en la salud del sistema y en P-08 Handoffs (franja `role="status"` y chip «Asistente en pausa», en `estaticos/app.js` y `estaticos/styles.css`; la pausa usa `--aviso`). P-08 lo toma de `GET /inicio`. La salud del sistema es una vista mínima: una rama `salud` en `navegar` que llama a `GET /panel/api/admin/salud`, con la franja del asistente; las métricas OP-01 a OP-10 y el resto de P-11 no entran. Su arnés de interfaz va en `ui/tests/asistente/estado.spec.ts`. La pausa muestra su causa (`motivo`) y no presenta "disponible" como garantía de cuota ni de proveedor activos. Los textos de cara al equipo los fija el UX/UI y el PR trae pegado el Playwright en verde.

## Ola 37 — Inventario, respaldo, reintentos y teléfonos

### T-500 — Infraestructura: el respaldo falla cerrado
`¤infra-hibrida`
```toml
id = "T-500"
ola = 37
fase = 9
estado = "sellada"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RNF-15"]
depende_de = ["T-492"]
bloqueada_por = []
propiedad = [
  "infra/backups/backup.sh",
  "infra/backups/restaurar.sh",
  "infra/backups/README.md",
  "tests/test_respaldo_falla_cerrado.py",
]
crea = ["tests/test_respaldo_falla_cerrado.py"]
consume = []
arbitro = "tests/test_respaldo_falla_cerrado.py; arnés Exit Code 0"
[limites]
"infra/backups/backup.sh" = "Solo la clave, el volcado y la limpieza."
"infra/backups/restaurar.sh" = "Solo la clave, los requisitos de la restauración y la limpieza del descifrado."
"infra/backups/README.md" = "Solo el uso de la clave, los fallos y el procedimiento de la clave expuesta."
```
Entregables: sin clave por defecto ni volcado sintético.

### T-512 — CRM: la ventana de reintentos cuenta desde el primer envío
`¤crm-conector`
```toml
id = "T-512"
ola = 37
fase = 9
estado = "pendiente"
sala = "crm_conector"
rol = "¤¤integration-engineer"
requisitos = ["RF-CRM-04"]
depende_de = ["T-456", "T-481"]
bloqueada_por = []
propiedad = [
  "features/crm_conector/crm_conector_service.py",
  "tests/crm_conector/test_primer_intento.py",
]
crea = ["tests/crm_conector/test_primer_intento.py"]
consume = []
arbitro = "tests/crm_conector/test_primer_intento.py; arnés Exit Code 0"
[limites]
"features/crm_conector/crm_conector_service.py" = "Solo el registro del primer intento fallido en publicar_venta y publicar_anulacion."
```
Entregables: una fila nunca enviada no caduca en su primer fallo.

### T-513 — Seguridad: teléfonos pendientes y fechas partidas
`¤seguridad-canal`
```toml
id = "T-513"
ola = 37
fase = 9
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-SEC-05", "RF-PRIV-01"]
depende_de = ["T-467", "T-428", "T-486"]
bloqueada_por = []
propiedad = [
  "features/seguridad/pii_internal.py",
  "tests/seguridad/test_telefonos_pendientes.py",
]
crea = ["tests/seguridad/test_telefonos_pendientes.py"]
consume = []
arbitro = "tests/seguridad/test_telefonos_pendientes.py; arnés Exit Code 0"
[limites]
"features/seguridad/pii_internal.py" = "Solo RX_TELEFONO."
```
Entregables: las formas medidas por QA no llegan en claro ni parten fechas.

## Ola 38 — Datos sensibles y variables de privacidad

### T-494 — Infraestructura: variables de la página de privacidad
`¤infra-hibrida`
```toml
id = "T-494"
ola = 38
fase = 9
estado = "pendiente"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RF-PRIV-01"]
depende_de = ["T-441", "T-487", "T-509"]
bloqueada_por = []
propiedad = [
  ".env.example",
  "infra/gcp/cloudrun.yaml",
  "infra/gcp/cloudbuild.yaml",
  "tests/test_variables_privacidad.py",
]
crea = ["tests/test_variables_privacidad.py"]
consume = []
arbitro = "tests/test_variables_privacidad.py; arnés Exit Code 0"
[limites]
".env.example" = "Solo las siete variables PRIVACIDAD de este pedido."
"infra/gcp/cloudrun.yaml" = "Solo las siete variables PRIVACIDAD en env."
"infra/gcp/cloudbuild.yaml" = "Solo las siete variables PRIVACIDAD y sus sustituciones."
```
Entregables: los manifiestos declaran las variables de la página, sin datos escritos.

### T-496 — Seguridad: marca de datos sensibles y de salud
`¤seguridad-canal`
```toml
id = "T-496"
ola = 38
fase = 9
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-PRIV-01", "RF-SEC-05"]
depende_de = ["T-422", "T-433", "T-486", "T-493"]
bloqueada_por = []
propiedad = [
  "features/seguridad/sensibles_internal.py",
  "features/seguridad/datos_sensibles.yaml",
  "features/seguridad/seguridad_service.py",
  "tests/seguridad/datos_sensibles.jsonl",
  "docs/modulos/seguridad.md",
  "tests/seguridad/test_datos_sensibles.py",
]
crea = ["tests/seguridad/test_datos_sensibles.py", "features/seguridad/sensibles_internal.py", "features/seguridad/datos_sensibles.yaml", "tests/seguridad/datos_sensibles.jsonl"]
consume = []
arbitro = "tests/seguridad/test_datos_sensibles.py; arnés Exit Code 0"
[limites]
"features/seguridad/seguridad_service.py" = "Solo añadir la marca en filtrar_entrada y filtrar_transcripcion."
"docs/modulos/seguridad.md" = "Solo la sección de datos sensibles."
```
Entregables: los mensajes sensibles salen marcados sin guardar la categoría.

### T-457 — Panel operativo: «CRM no conectado»
`¤panel-operativo`
```toml
id = "T-457"
ola = 38
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-09", "RF-CRM-04"]
depende_de = ["T-456", "T-444", "T-451", "T-702"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/panel_operativo_service.py",
  "features/panel_operativo/tipos.py",
  "features/panel_operativo/estaticos/app.js",
  "tests/panel_operativo/dobles.py",
  "tests/panel_operativo/test_t457_crm_no_conectado.py",
  "tests/panel_operativo/test_bff_ventas.py",
]
crea = ["tests/panel_operativo/test_t457_crm_no_conectado.py"]
consume = ["crm_conector_service"]
arbitro = "tests/panel_operativo/test_t457_crm_no_conectado.py; arnés Exit Code 0"
[limites]
"features/panel_operativo/panel_operativo_service.py" = "Solo estado_sistema y reintentar_publicacion_crm."
"features/panel_operativo/tipos.py" = "Solo el campo crm_conectado de EstadoSistema."
"features/panel_operativo/estaticos/app.js" = "Solo el aviso en la vista de salud."
"tests/panel_operativo/dobles.py" = "Solo añade conectado y reintentar_publicacion al doble del CRM."
"tests/panel_operativo/test_bff_ventas.py" = "Solo test_reintentar_publicacion_crm."
```
Entregables: la salud del sistema declara que no hay CRM.

## Ola 39 — Página de privacidad, derivación y testigo

### T-495 — Web pública: página de privacidad
`¤web-huespedes`
```toml
id = "T-495"
ola = 39
fase = 9
estado = "pendiente"
sala = "web_huespedes"
rol = "¤¤frontend-developer"
requisitos = ["RF-PRIV-01"]
depende_de = ["T-494", "T-509"]
bloqueada_por = []
propiedad = [
  "features/web_huespedes/rutas.py",
  "features/web_huespedes/web_huespedes_service.py",
  "features/web_huespedes/templates/privacidad.html",
  "features/web_huespedes/config_web_huespedes.yaml",
  "tests/web_huespedes/test_privacidad.py",
]
crea = ["tests/web_huespedes/test_privacidad.py", "features/web_huespedes/templates/privacidad.html"]
consume = []
arbitro = "tests/web_huespedes/test_privacidad.py; arnés Exit Code 0"
[limites]
"features/web_huespedes/rutas.py" = "Solo la ruta /privacidad."
"features/web_huespedes/web_huespedes_service.py" = "Solo aviso_publico."
"features/web_huespedes/config_web_huespedes.yaml" = "Solo la clave privacidad."
```
Entregables: el enlace del aviso muestra los contenidos del art. 12.

### T-497 — Pasillo central: derivación ante un dato sensible
`¤pasillo-central`
```toml
id = "T-497"
ola = 39
fase = 9
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤integration-engineer"
requisitos = ["RF-PRIV-01", "RF-AG-05"]
depende_de = ["T-496", "T-427", "T-509"]
bloqueada_por = []
propiedad = [
  "app_core/lazo_huesped.py",
  "docs/modulos/app_core.md",
  "tests/app_core/test_lazo_sensibles.py",
]
crea = ["tests/app_core/test_lazo_sensibles.py"]
consume = []
arbitro = "tests/app_core/test_lazo_sensibles.py; arnés Exit Code 0"
[limites]
"app_core/lazo_huesped.py" = "Solo el desvío por la marca."
"docs/modulos/app_core.md" = "Solo la sección del desvío."
```
Entregables: un mensaje marcado va a una persona y no al modelo.

### T-514 — Seguridad: testigo de ID_USUARIO_KEY
`¤seguridad-canal`
```toml
id = "T-514"
ola = 39
fase = 9
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-SEC-05"]
depende_de = ["T-493", "T-496"]
bloqueada_por = []
propiedad = [
  "features/seguridad/testigo_clave_internal.py",
  "features/seguridad/seguridad_service.py",
  "features/seguridad/persistencia_internal.py",
  "docs/modulos/seguridad.md",
  "tests/seguridad/test_testigo_clave.py",
]
crea = ["tests/seguridad/test_testigo_clave.py", "features/seguridad/testigo_clave_internal.py"]
consume = []
arbitro = "tests/seguridad/test_testigo_clave.py; arnés Exit Code 0"
[limites]
"features/seguridad/seguridad_service.py" = "Solo la comprobación al arrancar."
"features/seguridad/persistencia_internal.py" = "Solo la tabla local y las consultas del testigo."
"docs/modulos/seguridad.md" = "Solo la sección del testigo."
```
Entregables: una clave equivocada impide arrancar.

### T-458 — Panel operativo: salud y reindexación sin cifras fijas
`¤panel-operativo`
```toml
id = "T-458"
ola = 39
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-09"]
depende_de = ["T-449", "T-457", "T-459"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/panel_operativo_service.py",
  "features/panel_operativo/tipos.py",
  "features/panel_operativo/estaticos/app.js",
  "tests/panel_operativo/dobles.py",
  "tests/panel_operativo/test_bff_admin.py",
  "tests/panel_operativo/test_t458_salud_real.py",
]
crea = ["tests/panel_operativo/test_t458_salud_real.py"]
consume = ["observabilidad_service", "conocimiento_service"]
arbitro = "tests/panel_operativo/test_t458_salud_real.py; arnés Exit Code 0"
[limites]
"features/panel_operativo/panel_operativo_service.py" = "Solo estado_sistema y reindexar."
"features/panel_operativo/tipos.py" = "Solo los tipos de EstadoSistema que admiten None."
"features/panel_operativo/estaticos/app.js" = "Solo la vista de salud y el resultado de reindexar."
"tests/panel_operativo/dobles.py" = "Solo añade los métodos que consumen estado_sistema y reindexar."
"tests/panel_operativo/test_bff_admin.py" = "Solo test_salud_sistema_y_reindexar_conocimiento."
```
Entregables: toda cifra sale de los datos o es «Sin datos».

## Ola 40 — Aviso ampliado

### T-498 — Seguridad: el aviso declara datos sensibles y retención del proveedor
`¤seguridad-canal`
```toml
id = "T-498"
ola = 40
fase = 9
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-PRIV-01"]
depende_de = ["T-422", "T-476", "T-497"]
bloqueada_por = []
propiedad = [
  "features/seguridad/consentimiento_internal.py",
  "docs/modulos/seguridad.md",
  "tests/seguridad/test_consentimiento.py",
  "tests/integracion/test_fase5.py",
  "tests/seguridad/test_identidad.py",
  "tests/seguridad/test_aviso_primer_mensaje.py",
  "tests/seguridad/test_t476_aviso_audio.py",
  "tests/seguridad/test_aviso_sensibles.py",
]
crea = ["tests/seguridad/test_aviso_sensibles.py"]
consume = []
arbitro = "tests/seguridad/test_aviso_sensibles.py; arnés Exit Code 0"
[limites]
"features/seguridad/consentimiento_internal.py" = "Solo el texto y la versión del aviso."
"docs/modulos/seguridad.md" = "Solo la sección del aviso."
"tests/seguridad/test_consentimiento.py" = "Solo las aserciones sobre la versión del aviso."
"tests/integracion/test_fase5.py" = "Solo las aserciones sobre la versión del aviso."
"tests/seguridad/test_identidad.py" = "Solo las aserciones sobre la versión del aviso."
"tests/seguridad/test_aviso_primer_mensaje.py" = "Solo el literal y la versión del aviso."
"tests/seguridad/test_t476_aviso_audio.py" = "Solo el literal y la versión del aviso."
```
Entregables: aviso versión 2.2 con las frases aprobadas.

### T-517 — Web pública: el pie enlaza al aviso
`¤web-huespedes`
```toml
id = "T-517"
ola = 40
fase = 9
estado = "pendiente"
sala = "web_huespedes"
rol = "¤¤frontend-developer"
requisitos = ["RF-PRIV-01"]
depende_de = ["T-495"]
bloqueada_por = []
propiedad = [
  "features/web_huespedes/templates/base.html",
  "tests/web_huespedes/test_pie_privacidad.py",
]
crea = ["tests/web_huespedes/test_pie_privacidad.py"]
consume = []
arbitro = "tests/web_huespedes/test_pie_privacidad.py; arnés Exit Code 0"
[limites]
"features/web_huespedes/templates/base.html" = "Solo el párrafo aviso-privacidad del pie."
```
Entregables: el pie deja de contradecir el aviso y enlaza a /privacidad.

### T-461 — Panel operativo: identificadores de usuario sin la terminación del teléfono
`¤panel-operativo`
```toml
id = "T-461"
ola = 40
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤backend-developer"
requisitos = ["RF-PAN-09", "RF-SEC-05"]
depende_de = ["T-454", "T-458", "T-462"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/panel_operativo_service.py",
  "tests/panel_operativo/dobles.py",
  "tests/panel_operativo/test_t461_identificador_usuario.py",
]
crea = ["tests/panel_operativo/test_t461_identificador_usuario.py"]
consume = ["seguridad_service"]
arbitro = "tests/panel_operativo/test_t461_identificador_usuario.py; arnés Exit Code 0"
[limites]
"features/panel_operativo/panel_operativo_service.py" = "Solo la asignación del identificador en editar_usuario."
"tests/panel_operativo/dobles.py" = "Solo añade identificador_de_numero al doble de seguridad si falta."
```
Entregables: usuarios con igual terminación quedan separados.

## Ola 41 — Plazo de 12 meses en las salas

### T-518 — Seguridad: la bóveda y la ficha de huésped duran 365 días
`¤seguridad-canal`
```toml
id = "T-518"
ola = 41
fase = 9
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-PRIV-03"]
depende_de = ["T-482", "T-493"]
bloqueada_por = ["contador: campos y plazo tributarios (ADR-0027)"]
propiedad = [
  "features/seguridad/retencion_internal.py",
  "docs/modulos/seguridad.md",
  "tests/seguridad/test_plazo_titular.py",
]
crea = ["tests/seguridad/test_plazo_titular.py"]
consume = []
arbitro = "tests/seguridad/test_plazo_titular.py; arnés Exit Code 0"
[limites]
"features/seguridad/retencion_internal.py" = "Solo los plazos de la bóveda y de la ficha de huésped."
"docs/modulos/seguridad.md" = "Solo la sección de la retención."
```
Entregables: ningún dato de contacto sin obligación tributaria dura más de 365 días.

**Estado:** bloqueada por el contador (campos y plazo tributarios) y sin spec; la spec se escribe antes del rojo. Nadie la toma para rojo hasta entonces.

### T-519 — Agente: las conversaciones sin actividad se pueden listar
`¤agente-enrutador`
```toml
id = "T-519"
ola = 41
fase = 9
estado = "pendiente"
sala = "agente"
rol = "¤¤developer-architect"
requisitos = ["RF-PRIV-03"]
depende_de = ["T-477"]
bloqueada_por = ["contador: campos y plazo tributarios (ADR-0027)"]
propiedad = [
  "features/agente/agente_service.py",
  "features/agente/memoria_internal.py",
  "docs/modulos/agente.md",
  "tests/agente/test_conversaciones_vencidas.py",
]
crea = ["tests/agente/test_conversaciones_vencidas.py"]
consume = []
arbitro = "tests/agente/test_conversaciones_vencidas.py; arnés Exit Code 0"
[limites]
"features/agente/agente_service.py" = "Solo el listado de conversaciones vencidas."
"features/agente/memoria_internal.py" = "Solo la consulta por último mensaje."
"docs/modulos/agente.md" = "Solo la sección de la retención."
```
Entregables: la compuerta entrega las conversaciones cuyo último mensaje es anterior al corte.

**Estado:** bloqueada por el contador (campos y plazo tributarios) y sin spec; la spec se escribe antes del rojo. Nadie la toma para rojo hasta entonces.

### T-520 — PMS: las reservas se anonimizan 365 días después de la salida
`¤pms-conector`
```toml
id = "T-520"
ola = 41
fase = 9
estado = "pendiente"
sala = "pms_conector"
rol = "¤¤integration-engineer"
requisitos = ["RF-PRIV-03"]
depende_de = ["T-479", "T-491"]
bloqueada_por = ["contador: campos y plazo tributarios (ADR-0027)"]
propiedad = [
  "features/pms_conector/pms_conector_service.py",
  "features/pms_conector/persistencia_internal.py",
  "docs/modulos/pms_conector.md",
  "tests/pms_conector/test_vencidas_por_plazo.py",
]
crea = ["tests/pms_conector/test_vencidas_por_plazo.py"]
consume = []
arbitro = "tests/pms_conector/test_vencidas_por_plazo.py; arnés Exit Code 0"
[limites]
"features/pms_conector/pms_conector_service.py" = "Solo el vencimiento por plazo."
"features/pms_conector/persistencia_internal.py" = "Solo las consultas de este pedido."
"docs/modulos/pms_conector.md" = "Solo la sección de la retención."
```
Entregables: las reservas con salida hace más de 365 días quedan anonimizadas.

**Estado:** bloqueada por el contador (campos y plazo tributarios) y sin spec; la spec se escribe antes del rojo. Nadie la toma para rojo hasta entonces.

### T-521 — ARM: los datos de contacto de ventas vencen a los 365 días
`¤arm-jarvis`
```toml
id = "T-521"
ola = 41
fase = 9
estado = "pendiente"
sala = "arm_jarvis"
rol = "¤¤developer-architect"
requisitos = ["RF-PRIV-03"]
depende_de = ["T-480", "T-491"]
bloqueada_por = ["contador: campos y plazo tributarios (ADR-0027)"]
propiedad = [
  "features/arm_jarvis/arm_jarvis_service.py",
  "features/arm_jarvis/persistencia_internal.py",
  "docs/modulos/arm_jarvis.md",
  "tests/arm_jarvis/test_vencidas_por_plazo.py",
]
crea = ["tests/arm_jarvis/test_vencidas_por_plazo.py"]
consume = []
arbitro = "tests/arm_jarvis/test_vencidas_por_plazo.py; arnés Exit Code 0"
[limites]
"features/arm_jarvis/arm_jarvis_service.py" = "Solo el vencimiento por plazo."
"features/arm_jarvis/persistencia_internal.py" = "Solo las consultas de este pedido."
"docs/modulos/arm_jarvis.md" = "Solo la sección de la retención."
```
Entregables: las ventas vencidas conservan solo la identidad tributaria.

**Estado:** bloqueada por el contador (campos y plazo tributarios) y sin spec; la spec se escribe antes del rojo. Nadie la toma para rojo hasta entonces.

## Ola 42 — Plazo de 12 meses en la purga programada

### T-522 — Pasillo central: la purga programada aplica el plazo de 12 meses
`¤seguridad-canal`
```toml
id = "T-522"
ola = 42
fase = 9
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤developer-architect"
requisitos = ["RF-PRIV-03"]
depende_de = ["T-473", "T-478", "T-481", "T-483", "T-491", "T-518", "T-519", "T-520", "T-521"]
bloqueada_por = ["contador: campos y plazo tributarios (ADR-0027)"]
propiedad = [
  "app_core/worker.py",
  "docs/modulos/app_core.md",
  "tests/app_core/test_purga_plazo_titular.py",
]
crea = ["tests/app_core/test_purga_plazo_titular.py"]
consume = []
arbitro = "tests/app_core/test_purga_plazo_titular.py; arnés Exit Code 0"
[limites]
"app_core/worker.py" = "Solo purgar_retencion."
"docs/modulos/app_core.md" = "Solo la sección de la retención."
```
Entregables: cada titular vencido (salida si reservó por este chat; último mensaje en los demás casos) se borra en todas las salas.

**Estado:** bloqueada por el contador (campos y plazo tributarios) y sin spec; la spec se escribe antes del rojo. Nadie la toma para rojo hasta entonces.

**contrato_pendiente:** no está verificado cómo obtiene el pasillo, para quien no reservó, el `numero_hash` y el teléfono que piden `seguridad.borrar_datos_de` y `arm.anonimizar_cliente`. Se resuelve en la spec.

### T-464 — Panel operativo: token del anfitrión sin respaldo por terminación
`¤panel-operativo`
```toml
id = "T-464"
ola = 42
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤backend-developer"
requisitos = ["RF-ANF-01", "RF-SEC-05"]
depende_de = ["T-461", "T-467"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/panel_operativo_service.py",
  "tests/panel_operativo/dobles.py",
  "tests/panel_operativo/test_t464_token_anfitrion.py",
]
crea = ["tests/panel_operativo/test_t464_token_anfitrion.py"]
consume = ["seguridad_service"]
arbitro = "tests/panel_operativo/test_t464_token_anfitrion.py; arnés Exit Code 0"
[limites]
"features/panel_operativo/panel_operativo_service.py" = "Solo la obtención de telefono_token en registrar_anfitrion."
"tests/panel_operativo/dobles.py" = "Solo tokenizar del doble de seguridad."
```
Entregables: alta de anfitrión que falla cerrada.

### T-452 — Infraestructura: alertas de Cloud Run en lugar del sondeo por minuto
`¤infra-hibrida`
```toml
id = "T-452"
ola = 27
fase = 9
estado = "pendiente"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RF-OBS-04", "RNF-05"]
depende_de = ["T-447"]
bloqueada_por = []
propiedad = [
  ".github/workflows/health_probe.yml",
  "infra/gcp/alertas.md",
  "tests/test_alertas_infra.py",
]
crea = ["infra/gcp/alertas.md", "tests/test_alertas_infra.py"]
consume = []
arbitro = "tests/test_alertas_infra.py; arnés Exit Code 0"
```
Entregables: se quita el cron y se escribe el brief de alertas.

**contrato_pendiente:** antes de dar producción por lista hay que evidenciar el uptime check que sostiene RNF-05; el sellado del código no lo exige.

### T-530 — Infraestructura: la clave del respaldo solo por el entorno, nunca como argumento
`¤infra-hibrida`
```toml
id = "T-530"
ola = 40
fase = 9
estado = "pendiente"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RNF-15"]
depende_de = ["T-500"]
bloqueada_por = []
propiedad = [
  "infra/backups/backup.sh",
  "infra/backups/restaurar.sh",
  "infra/backups/README.md",
  "tests/test_t530_clave_por_entorno.py",
]
crea = ["tests/test_t530_clave_por_entorno.py"]
consume = []
arbitro = "tests/test_t530_clave_por_entorno.py; tests/test_respaldo_falla_cerrado.py; arnés Exit Code 0"
[limites]
"infra/backups/backup.sh" = "Solo la lectura de la clave y la línea de uso."
"infra/backups/restaurar.sh" = "Solo la lectura de la clave y la línea de uso."
"infra/backups/README.md" = "Solo los ejemplos de uso y la procedencia de la clave."
```
Entregables: los guiones ya no aceptan la clave como argumento (se ve en la lista de procesos); solo `BACKUP_ENCRYPTION_KEY`, cargada desde Secret Manager.

### T-499 — Seguridad: inventario de datos con los encargados vigentes
`¤privacidad-datos`
```toml
id = "T-499"
ola = 42
fase = 9
estado = "pendiente"
sala = "seguridad"
rol = "¤¤security-engineer"
requisitos = ["RF-PRIV-02", "RF-PRIV-06"]
depende_de = []
bloqueada_por = []
propiedad = [
  "docs/privacidad/INVENTARIO.md",
  "tests/seguridad/test_inventario_datos.py",
  "tests/seguridad/test_inventario_vigente.py",
]
crea = ["tests/seguridad/test_inventario_vigente.py"]
consume = []
arbitro = "tests/seguridad/test_inventario_vigente.py; arnés Exit Code 0"
[limites]
"tests/seguridad/test_inventario_datos.py" = "Solo la lista de encargados."
```
Entregables: el inventario dice quién trata hoy los datos.

### T-555 — Pasillo: el entorno de extremo a extremo lleva un número de WhatsApp de prueba
`¤pasillo-central`
```toml
id = "T-555"
ola = 37
fase = 9
estado = "sellada"
sala = "pasillo_central"
rol = "¤¤qa-engineer"
requisitos = ["RF-WEB-04", "RNF-08"]
depende_de = []
bloqueada_por = []
propiedad = ["tests/e2e/conftest.py", "tests/app_core/test_t555_entorno_e2e.py"]
crea = ["tests/app_core/test_t555_entorno_e2e.py"]
consume = []
arbitro = "tests/app_core/test_t555_entorno_e2e.py; tests/e2e; humo Playwright; arnés Exit Code 0"
[limites]
"tests/e2e/conftest.py" = "Solo añadir WEB_WHATSAPP_NUMERO (valor de prueba, nunca un número real) a ENTORNO_TEST."
```
Entregables: ENTORNO_TEST con un número ficticio (593000000000) para que la web pública no falle cerrada en las pruebas de extremo a extremo. Prioridad alta (desbloquea T-538).

### T-556 — Infraestructura: `.env.example` declara el contacto de emergencia del glamping
`¤infra-hibrida`
```toml
id = "T-556"
ola = 42
fase = 9
estado = "sellada"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RF-PMS-03", "RNF-08"]
depende_de = []
bloqueada_por = []
propiedad = [".env.example"]
crea = []
consume = []
arbitro = "tests/test_compose.py::test_env_example_cubre_las_variables_referenciadas; arnés Exit Code 0"
[limites]
".env.example" = "Solo la línea CONTACTO_EMERGENCIA_GLAMPING_IMBABURA= vacía, con su comentario."
```
Entregables: `.env.example` cubre la variable que referencia T-535; desbloquea el PR #64 de la tanda H.

---

## Ola 43 — WhatsApp caído o incierto

### T-533 — Panel operativo: un envío por WhatsApp que falla se dice, y nunca va a un número inventado
`¤panel-operativo`
```toml
id = "T-533"
ola = 43
fase = 9
estado = "sellada"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-01", "RF-PAN-05", "RF-PAN-08", "RF-PAN-13"]
depende_de = ["T-440"]
bloqueada_por = []
propiedad = [
  "docs/modulos/panel_operativo.md",
  "features/panel_operativo/sesiones_internal.py",
  "features/panel_operativo/panel_operativo_service.py",
  "features/panel_operativo/bff_internal.py",
  "features/panel_operativo/estaticos/app.js",
  "features/panel_operativo/ui/tests/acceso/acceso.spec.ts",
  "tests/panel_operativo/test_t533_whatsapp_no_disponible.py",
  "features/panel_operativo/ui/tests/acceso/whatsapp_no_disponible.spec.ts",
]
crea = [
  "tests/panel_operativo/test_t533_whatsapp_no_disponible.py",
  "features/panel_operativo/ui/tests/acceso/whatsapp_no_disponible.spec.ts",
]
consume = ["canal_whatsapp_service"]
arbitro = "tests/panel_operativo/test_t533_whatsapp_no_disponible.py; tests/panel_operativo; tests/e2e; humo Playwright; arnés Exit Code 0"
[limites]
"features/panel_operativo/sesiones_internal.py" = "Solo solicitar_codigo y verificar_codigo (con su actor_token de auditoría)."
"features/panel_operativo/estaticos/app.js" = "Solo los textos del paso del código en renderizarAcceso."
"features/panel_operativo/ui/tests/acceso/acceso.spec.ts" = "Solo el caso del rechazo del servidor, que pasa a un correo mal formado."
"features/panel_operativo/panel_operativo_service.py" = "Solo responder, responder_inbox, resolver_incidencia y los valores por defecto de huesped_telefono (registrar_handoff_interno, registrar_conversacion_inbox, registrar_incidencia_interna y las vistas del inbox). No toca registrar_anfitrion (T-464)."
"features/panel_operativo/bff_internal.py" = "Solo los endpoints POST /sesion/codigo y POST /incidencias/{incidencia_id}/resolver."
"docs/modulos/panel_operativo.md" = "Solo el tipo de codigos_acceso.usuario_id (text)."
```
Entregables: pedir y verificar el código responden igual con cuenta y sin ella (código fantasma); con WhatsApp caído el login dice lo mismo a todos y se queda en el paso del correo, y responder y responder_inbox rechazan sin guardar el mensaje; resolver_incidencia resuelve y dice que el huésped no fue avisado; ninguna conversación sin número envía a `+593990000000`. Textos de UXUI Glamping. Tanda G con T-440: T-440 no se fusiona sin esta ficha. Se adelanta en la práctica a T-464 (ola 42), que parte del código que deje esta.

### T-534 — Canal WhatsApp: un envío que Meta pudo recibir queda «incierto» y el webhook lo concilia
`¤canal-whatsapp`
```toml
id = "T-534"
ola = 43
fase = 9
estado = "pendiente"
sala = "canal_whatsapp"
rol = "¤¤backend-developer"
requisitos = ["RF-GW-02"]
depende_de = ["T-440"]
bloqueada_por = []
propiedad = [
  "features/canal_whatsapp/envio_internal.py",
  "features/canal_whatsapp/persistencia_internal.py",
  "features/canal_whatsapp/canal_whatsapp_service.py",
  "tests/canal_whatsapp/test_t534_envio_incierto.py",
]
crea = ["tests/canal_whatsapp/test_t534_envio_incierto.py"]
consume = []
arbitro = "tests/canal_whatsapp/test_t534_envio_incierto.py; tests/canal_whatsapp; arnés Exit Code 0"
[limites]
"features/canal_whatsapp/envio_internal.py" = "Solo la rama de _ejecutar_con_reintentos que corta por reintentable=False, su firma (destinatario, canal, tipo y plantilla por palabra clave), sus dos llamadas en enviar y enviar_plantilla y el método nuevo _registrar_incierto."
"features/canal_whatsapp/persistencia_internal.py" = "Solo el CHECK de estado de canal.mensajes_meta y la consulta de conciliación."
"features/canal_whatsapp/canal_whatsapp_service.py" = "Solo actualizar_estado y la lectura de recipient_id del estado del webhook."
```
Entregables: un fallo no reintentable deja una fila `incierto` con el destinatario tokenizado; el primer estado del webhook con un wamid desconocido para ese destinatario, dentro de 24 h, la concilia. La migración `docs/spec/migraciones/202612070001_canal_whatsapp_estado_incierto.sql` entra con el commit de gobernanza que trae la ficha (ADR-0023) y se aplica antes de desplegar.

### T-535 — PMS: el contacto de emergencia sale de la configuración y nunca es un número inventado
`¤pms-conector`
```toml
id = "T-535"
ola = 43
fase = 9
estado = "sellada"
sala = "pms_conector"
rol = "¤¤backend-developer"
requisitos = ["RF-PMS-03"]
depende_de = ["T-556"]
bloqueada_por = []
propiedad = [
  "features/pms_conector/fake_internal.py",
  "features/pms_conector/plataforma_internal.py",
  "features/pms_conector/pms_conector_service.py",
  "features/pms_conector/config_pms_conector.yaml",
  "tests/pms_conector/test_t535_contacto_emergencia.py",
]
crea = ["tests/pms_conector/test_t535_contacto_emergencia.py"]
consume = []
arbitro = "tests/pms_conector/test_t535_contacto_emergencia.py; tests/pms_conector; arnés Exit Code 0"
[limites]
"features/pms_conector/plataforma_internal.py" = "Solo el valor de contacto_emergencia en las instrucciones de check-in, el parámetro que lo recibe, propiedad_id en su SELECT y el aviso PMS_CONTACTO_EMERGENCIA_NO_CONFIGURADO."
"features/pms_conector/pms_conector_service.py" = "Solo pasar a PlataformaPMS los contactos de emergencia de la configuración."
"features/pms_conector/config_pms_conector.yaml" = "Solo la clave contactos_emergencia."
"features/pms_conector/fake_internal.py" = "Solo los dos contactos de emergencia de :372 y :382, que pasan a vacío."
```
Entregables: el adaptador real deja de dar al huésped el número fijo `+593994445566` como contacto de emergencia; el valor sale de la configuración por propiedad y, sin él, el campo va vacío.

### T-557 — Infraestructura: `.env.example` declara las variables nuevas de la tanda I y de T-541
`¤infra-hibrida`
```toml
id = "T-557"
ola = 43
fase = 9
estado = "sellada"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RNF-08"]
depende_de = []
bloqueada_por = []
propiedad = [".env.example"]
crea = []
consume = []
arbitro = "tests/test_compose.py::test_env_example_cubre_las_variables_referenciadas; arnés Exit Code 0"
[limites]
".env.example" = "Solo las diez líneas de T-536, T-537, T-541, T-545 y T-548 (docs/spec/tareas/T-557.md), con sus comentarios; las de contacto y DIARIO_SUPRESIONES_URI vacías."
```
Entregables: `.env.example` cubre las variables que añaden T-536, T-537, T-541, T-545 y T-548; `test_compose` no cae con ninguna.

---

## Ola 44 — Contactos sin números inventados (2)

### T-537 — CRM: el contacto de escalamiento llega por configuración y nunca es un número inventado
`¤crm-conector`
```toml
id = "T-537"
ola = 44
fase = 9
estado = "sellada"
sala = "crm_conector"
rol = "¤¤backend-developer"
requisitos = ["RF-MCP-06"]
depende_de = ["T-557"]
bloqueada_por = []
propiedad = [
  "features/crm_conector/crm_conector_service.py",
  "features/crm_conector/config_crm_conector.yaml",
  "tests/crm_conector/test_t537_contacto_escalamiento.py",
]
crea = ["tests/crm_conector/test_t537_contacto_escalamiento.py"]
consume = []
arbitro = "tests/crm_conector/test_t537_contacto_escalamiento.py; tests/crm_conector; arnés Exit Code 0"
[limites]
"features/crm_conector/crm_conector_service.py" = "Solo la obtención de contacto_humano_escalamiento en solicitar_humano sin bandeja y los logs escalamiento_sin_contacto y escalamiento_sin_bandeja, sin número."
"features/crm_conector/config_crm_conector.yaml" = "Solo contacto_humano_escalamiento."
```
Entregables: sin bandeja activa, `solicitar_humano` no entrega `+593999999999`: el contacto llega por variable de entorno y, sin él, la respuesta lo omite y queda un aviso.

### T-538 — Web de huéspedes: el número de WhatsApp público llega por configuración y nunca es inventado
`¤web-huespedes`
```toml
id = "T-538"
ola = 44
fase = 9
estado = "sellada"
sala = "web_huespedes"
rol = "¤¤backend-developer"
requisitos = ["RF-WEB-03"]
depende_de = ["T-555"]
bloqueada_por = []
propiedad = [
  "features/web_huespedes/web_huespedes_service.py",
  "tests/web_huespedes/test_t538_whatsapp_numero.py",
  "tests/web_huespedes/test_contacto.py",
]
crea = ["tests/web_huespedes/test_t538_whatsapp_numero.py"]
consume = []
arbitro = "tests/web_huespedes/test_t538_whatsapp_numero.py; tests/web_huespedes; arnés Exit Code 0"
[limites]
"features/web_huespedes/web_huespedes_service.py" = "Solo la lectura de whatsapp_numero e ip_hmac_secreto en el constructor, sal_ip_efimera y crear_enlace_contacto."
"tests/web_huespedes/test_contacto.py" = "Solo fijar WEB_WHATSAPP_NUMERO con monkeypatch en los dos casos que construyen el servicio con cargar_config()."
```
Entregables: la web pública no arma enlaces `wa.me/593999999999`: sin `WEB_WHATSAPP_NUMERO`, `crear_enlace_contacto` falla cerrada con `ErrorWebHuespedes` y la ruta muestra su mensaje; sin `WEB_IP_HMAC_SECRET`, el servicio usa una sal aleatoria por instancia y lo marca con `sal_ip_efimera()` (R4), nunca una sal escrita en el código.

### T-540 — Panel operativo: el Service Worker no se instala con la precarga a medias
`¤panel-operativo`
```toml
id = "T-540"
ola = 44
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-11"]
depende_de = ["T-524", "T-525"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/estaticos/sw.js",
  "features/panel_operativo/ui/tests/sw/precarga_fallida.spec.ts",
]
crea = ["features/panel_operativo/ui/tests/sw/precarga_fallida.spec.ts"]
consume = []
arbitro = "features/panel_operativo/ui/tests/sw/precarga_fallida.spec.ts; features/panel_operativo/ui/tests/sw/precarga.spec.ts; humo Playwright; arnés Exit Code 0"
[limites]
"features/panel_operativo/estaticos/sw.js" = "Solo los manejadores install y activate y el mensaje_usuario de la respuesta sin red."
```
Entregables: si la precarga falla, la instalación falla y el Service Worker anterior sigue activo; activate solo borra cachés anteriores cuando la nueva está completa; texto sin red de UXUI Glamping. Prioridad media; ficha hija de T-524.

---

## Ola 45 — Diario de supresiones en la nube y restauración

### T-544 — Pasillo central: producción no arranca con la sal de IP ni el diario de supresiones efímeros
`¤pasillo-central`
```toml
id = "T-544"
ola = 45
fase = 9
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤backend-developer"
requisitos = ["RNF-15", "RF-PRIV-04"]
depende_de = ["T-538", "T-541", "T-430", "T-442"]
bloqueada_por = []
propiedad = [
  "app_core/contenedor.py",
  "tests/app_core/test_t544_produccion_sin_efimeros.py",
  "tests/app_core/test_produccion_sin_dobles.py",
  "tests/app_core/test_o1_entorno_cuota.py",
  "tests/app_core/test_inferencia_obligatoria_en_produccion.py",
]
crea = ["tests/app_core/test_t544_produccion_sin_efimeros.py"]
consume = ["web_huespedes_service", "seguridad_service"]
arbitro = "tests/app_core/test_t544_produccion_sin_efimeros.py; tests/app_core; tests/integracion; arnés Exit Code 0"
[limites]
"app_core/contenedor.py" = "Solo las dos comprobaciones nuevas del arranque productivo."
"tests/app_core/test_produccion_sin_dobles.py" = "Solo añadir WEB_IP_HMAC_SECRET y DIARIO_SUPRESIONES_URI (gs://) al entorno de los casos de éxito."
"tests/app_core/test_o1_entorno_cuota.py" = "Solo añadir WEB_IP_HMAC_SECRET y DIARIO_SUPRESIONES_URI (gs://) al entorno de los casos de éxito."
"tests/app_core/test_inferencia_obligatoria_en_produccion.py" = "Solo añadir WEB_IP_HMAC_SECRET y DIARIO_SUPRESIONES_URI (gs://) al entorno de los casos de éxito."
```
Entregables: en producción, sin secreto de IP de la web pública o sin diario de supresiones en Cloud Storage, el arranque se niega con un mensaje fijo.

### T-545 — Panel operativo: límite de frecuencia de /sesion/codigo y purga de códigos vencidos
`¤panel-operativo`
```toml
id = "T-545"
ola = 45
fase = 9
estado = "sellada"
sala = "panel_operativo"
rol = "¤¤backend-developer"
requisitos = ["RF-PAN-01"]
depende_de = ["T-533", "T-557"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/panel_operativo_service.py",
  "docs/modulos/panel_operativo.md",
  "features/panel_operativo/sesiones_internal.py",
  "features/panel_operativo/persistencia_internal.py",
  "features/panel_operativo/bff_internal.py",
  "features/panel_operativo/config_panel_operativo.yaml",
  "tests/panel_operativo/test_t545_limite_codigo.py",
]
crea = ["tests/panel_operativo/test_t545_limite_codigo.py"]
consume = []
arbitro = "tests/panel_operativo/test_t545_limite_codigo.py; tests/panel_operativo; tests/e2e; humo Playwright; arnés Exit Code 0"
[limites]
"features/panel_operativo/sesiones_internal.py" = "Solo los límites, el registro y la purga en solicitar_codigo, y los parámetros reloj y observabilidad de GestorSesiones."
"features/panel_operativo/persistencia_internal.py" = "Solo la tabla solicitudes_codigo, sus consultas y purgar_codigos."
"features/panel_operativo/bff_internal.py" = "Solo POST /sesion/codigo: la IP del cliente y la respuesta 429."
"features/panel_operativo/config_panel_operativo.yaml" = "Solo acceso.limites y acceso.proxies_confiables."
"features/panel_operativo/panel_operativo_service.py" = "Solo solicitar_codigo (parámetro ip), reloj_sesiones y observabilidad para GestorSesiones, proxies_confiables y el auxiliar privado que expande las variables de acceso."
"docs/modulos/panel_operativo.md" = "Solo la tabla solicitudes_codigo, la purga y el límite, junto a codigos_acceso."
```
Entregables: como mucho 3 códigos por correo y 10 por IP cada 15 minutos, igual para todos los correos; solo claves HMAC en la tabla; purga de códigos vencidos. Prioridad alta, antes del tráfico real.

### T-546 — ARM: el nombre del vendedor en sus plantillas
`¤arm-jarvis`
```toml
id = "T-546"
ola = 45
fase = 9
estado = "sellada"
sala = "arm_jarvis"
rol = "¤¤backend-developer"
requisitos = ["RF-ARM-06"]
depende_de = ["T-543"]
bloqueada_por = []
propiedad = [
  "features/arm_jarvis/notificador_internal.py",
  "features/arm_jarvis/dobles_internal.py",
  "tests/arm_jarvis/test_t546_nombre_en_plantillas.py",
  "tests/arm_jarvis/test_t543_notificador_sin_falso_envio.py",
]
crea = ["tests/arm_jarvis/test_t546_nombre_en_plantillas.py"]
consume = []
arbitro = "tests/arm_jarvis/test_t546_nombre_en_plantillas.py; tests/arm_jarvis; arnés Exit Code 0"
[limites]
"features/arm_jarvis/notificador_internal.py" = "Solo los parámetros de enviar_plantilla y el nombre en enviar."
"features/arm_jarvis/dobles_internal.py" = "Solo el argumento nombre de DobleCanalWhatsApp.enviar."
"tests/arm_jarvis/test_t543_notificador_sin_falso_envio.py" = "Solo añadir *, nombre: str | None = None a la firma de enviar del canal falso."
```
Entregables: las plantillas del ARM llevan el nombre del vendedor como primera variable y enviar lo recibe por palabra clave. Prioridad media.

---

## Ola 46 — El ARM sin relleno en las plantillas

### T-547 — Pasillo central: el adaptador del ARM usa el nombre y deja de rellenar con «Vendedor»
`¤pasillo-central`
```toml
id = "T-547"
ola = 46
fase = 9
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤backend-developer"
requisitos = ["RF-ARM-06", "RF-GW-03"]
depende_de = ["T-546", "T-442", "T-427"]
bloqueada_por = []
propiedad = [
  "app_core/contenedor.py",
  "tests/app_core/test_t547_plantillas_con_nombre.py",
]
crea = ["tests/app_core/test_t547_plantillas_con_nombre.py"]
consume = ["canal_whatsapp_service"]
arbitro = "tests/app_core/test_t547_plantillas_con_nombre.py; tests/app_core; tests/integracion; arnés Exit Code 0"
[limites]
"app_core/contenedor.py" = "Solo _AdaptadorCanalParaArm: el nombre en la conversión de enviar y el relleno de enviar_plantilla."
```
Entregables: el adaptador pone el nombre del vendedor como primera variable y ya no rellena con «Vendedor». Retira el límite declarado de T-442. Prioridad media.

### T-548 — Web pública: la IP del cliente desde la derecha de X-Forwarded-For
`¤web-huespedes`
```toml
id = "T-548"
ola = 46
fase = 9
estado = "sellada"
sala = "web_huespedes"
rol = "¤¤backend-developer"
requisitos = ["RF-WEB-05"]
depende_de = ["T-538", "T-557"]
bloqueada_por = []
propiedad = [
  "features/web_huespedes/rutas.py",
  "features/web_huespedes/web_huespedes_service.py",
  "features/web_huespedes/config_web_huespedes.yaml",
  "tests/web_huespedes/test_t548_ip_cliente.py",
]
crea = ["tests/web_huespedes/test_t548_ip_cliente.py"]
consume = []
arbitro = "tests/web_huespedes/test_t548_ip_cliente.py; tests/web_huespedes; tests/e2e; arnés Exit Code 0"
[limites]
"features/web_huespedes/rutas.py" = "Solo _extraer_ip_cliente y su llamada."
"features/web_huespedes/web_huespedes_service.py" = "Solo la lectura de limites.proxies_confiables en el constructor y proxies_confiables."
"features/web_huespedes/config_web_huespedes.yaml" = "Solo limites.proxies_confiables."
```
Entregables: el límite por IP de la web pública no se esquiva cambiando la primera entrada de X-Forwarded-For. Prioridad alta, antes de abrir la web pública.

### T-549 — Infraestructura: CI publica el certificado .test_verdict.json y falla si no existe
`¤infra-hibrida`
```toml
id = "T-549"
ola = 46
fase = 9
estado = "sellada"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RNF-12", "RF-OBS-04"]
depende_de = []
bloqueada_por = []
propiedad = [
  "scripts/comprobar_certificado.py",
  ".github/workflows/ci.yml",
  "tests/test_t549_ci_certificado.py",
]
crea = ["tests/test_t549_ci_certificado.py", "scripts/comprobar_certificado.py"]
consume = []
arbitro = "tests/test_t549_ci_certificado.py; arnés Exit Code 0"
[limites]
".github/workflows/ci.yml" = "Solo el paso Publicar certificado y un paso nuevo inmediatamente antes que comprueba el certificado."
```
Entregables: el artefacto test_verdict de CI contiene .test_verdict.json y CI falla si el certificado falta o no trae veredicto. Prioridad media.

### T-551 — Panel operativo: todo dato del servidor se pinta escapado (XSS almacenado)
`¤panel-operativo`
```toml
id = "T-551"
ola = 46
fase = 9
estado = "sellada"
sala = "panel_operativo"
rol = "¤¤security-engineer"
requisitos = ["RF-PAN-10", "RNF-07"]
depende_de = ["T-533"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/estaticos/app.js",
  "features/panel_operativo/estaticos/index.html",
  "features/panel_operativo/ui/tests/seguridad/xss_panel.spec.ts",
  "tests/panel_operativo/test_t551_sin_interpolacion_cruda.py",
]
crea = ["features/panel_operativo/ui/tests/seguridad/xss_panel.spec.ts", "tests/panel_operativo/test_t551_sin_interpolacion_cruda.py"]
consume = []
arbitro = "tests/panel_operativo/test_t551_sin_interpolacion_cruda.py; features/panel_operativo/ui/tests/seguridad/xss_panel.spec.ts; tests/panel_operativo; humo Playwright; arnés Exit Code 0"
[limites]
"features/panel_operativo/estaticos/app.js" = "Solo escaparHtml, las interpolaciones del inventario, todos los atributos on…= (pasan a data-* con addEventListener) y las clases cerradas."
"features/panel_operativo/estaticos/index.html" = "Solo el onclick de cerrar sesión, que pasa a data-accion."
```
Entregables: ningún dato del servidor se ejecuta en el panel; ids en data-* con listeners; guarda de fuente sin interpolaciones crudas. Prioridad alta; condición del CTO: no hay tráfico real de WhatsApp sin esta ficha en main.

---

## Ola 47 — Textos del tablero, después del XSS

### T-536 — Agente: el contacto humano del escalamiento llega por configuración y nunca es un número inventado
`¤agente`
```toml
id = "T-536"
ola = 47
fase = 9
estado = "sellada"
sala = "agente"
rol = "¤¤ai-engineer"
requisitos = ["RF-AG-05"]
depende_de = ["T-557"]
bloqueada_por = []
propiedad = [
  "tests/agente/test_degradacion.py",
  "features/agente/bucle_herramientas_internal.py",
  "features/agente/config_agente.yaml",
  "tests/agente/test_t536_contacto_humano.py",
]
crea = ["tests/agente/test_t536_contacto_humano.py"]
consume = []
arbitro = "tests/agente/test_t536_contacto_humano.py; tests/agente; arnés Exit Code 0"
[limites]
"features/agente/bucle_herramientas_internal.py" = "Solo cómo se obtiene contacto_humano (con su auxiliar privado que resuelve ${VAR:-}) y los textos que lo interpolan en la respuesta de escalamiento."
"features/agente/config_agente.yaml" = "Solo contacto_humano de cada propiedad y contacto_humano_defecto."
"tests/agente/test_degradacion.py" = "Solo la aserción de :182, que pasa a poner CONTACTO_HUMANO_GLAMPING con monkeypatch y afirmar ese valor."
```
Entregables: el escalamiento no entrega al huésped un número fijo: `contacto_humano` llega por variable de entorno y, sin él, el texto omite el número.

### T-559 — Web de huéspedes: con N=0 la IP sale de client.host, nunca de X-Forwarded-For (prueba)
`¤web-huespedes`
```toml
id = "T-559"
ola = 47
fase = 9
estado = "sellada"
sala = "web_huespedes"
rol = "¤¤qa-engineer"
requisitos = ["RF-WEB-05"]
depende_de = ["T-548"]
bloqueada_por = []
propiedad = ["tests/web_huespedes/test_t559_sin_proxy.py"]
crea = ["tests/web_huespedes/test_t559_sin_proxy.py"]
consume = []
arbitro = "tests/web_huespedes/test_t559_sin_proxy.py; arnés Exit Code 0"
[limites]
"tests/web_huespedes/test_t559_sin_proxy.py" = "Solo A3b y A3c; las pruebas pasan sobre el código de T-548 y deben matar m3b y m3c."
```
Entregables: la prueba de N=0 que le faltaba a T-548; su exigencia es que muera la mutación, no un rojo que falle. Prioridad media.

### T-550 — Panel operativo: los errores se muestran en la página, no con alert()
`¤panel-operativo`
```toml
id = "T-550"
ola = 47
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-10", "RF-PAN-11"]
depende_de = ["T-533", "T-551"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/estaticos/app.js",
  "features/panel_operativo/ui/tests/acceso/whatsapp_no_disponible.spec.ts",
  "features/panel_operativo/ui/tests/avisos/avisos_en_pagina.spec.ts",
  "tests/panel_operativo/test_t550_sin_alert.py",
]
crea = ["features/panel_operativo/ui/tests/avisos/avisos_en_pagina.spec.ts", "tests/panel_operativo/test_t550_sin_alert.py"]
consume = []
arbitro = "tests/panel_operativo/test_t550_sin_alert.py; features/panel_operativo/ui/tests/avisos/avisos_en_pagina.spec.ts; tests/panel_operativo; humo Playwright; arnés Exit Code 0"
[limites]
"features/panel_operativo/estaticos/app.js" = "Solo las 11 llamadas a alert() del inventario y el auxiliar que pinta el aviso junto al control."
"features/panel_operativo/ui/tests/acceso/whatsapp_no_disponible.spec.ts" = "Solo el caso lo escrito no se borra, que lee el aviso de la página en lugar del diálogo."
```
Entregables: ningún alert() en el panel; cada error se ve junto al control que falló, con role alert, y los informativos con role status. Prioridad media.

---

## Ola 48 — «Con el equipo» en lugar de «Handoffs»

### T-542 — Infraestructura: bucket del diario de supresiones, procedimiento de restauración y variables nuevas
`¤infra-hibrida`
```toml
id = "T-542"
ola = 48
fase = 9
estado = "pendiente"
sala = "infraestructura"
rol = "¤¤devops-engineer"
requisitos = ["RNF-15", "RF-PRIV-04"]
depende_de = ["T-541", "T-535", "T-536", "T-537", "T-538", "T-522", "T-557"]
bloqueada_por = []
propiedad = [
  "infra/gcp/setup_diario_supresiones.sh",
  "infra/gcp/cloudrun.yaml",
  "infra/backups/README.md",
  ".env.example",
  "tests/test_t542_diario_supresiones_infra.py",
]
crea = ["infra/gcp/setup_diario_supresiones.sh", "tests/test_t542_diario_supresiones_infra.py"]
consume = ["seguridad_service"]
arbitro = "tests/test_t542_diario_supresiones_infra.py; tests/test_t492_rotacion_copias.py; arnés Exit Code 0"
[limites]
"infra/gcp/cloudrun.yaml" = "Solo las nueve variables nuevas, con secretKeyRef."
"infra/backups/README.md" = "Solo añadir los cuatro pasos a la sección 4, sin quitar ninguna frase."
".env.example" = "Solo la línea CONTACTO_EMERGENCIA_DEPARTAMENTO_CENTRO=, sin valor (las demás las añaden T-556 y T-557)."
```
Entregables: script del bucket con retención bloqueada (lo corre Antigravity por brief del CTO), procedimiento de restauración en cuatro pasos y las variables nuevas declaradas sin valor. ADR-0028 (Aceptado).

### T-561 — Agente: el prompt nunca lleva un `${…}` sin resolver (un solo resolutor en la sala)
`¤agente-enrutador`
```toml
id = "T-561"
ola = 48
fase = 9
estado = "pendiente"
sala = "agente"
rol = "¤¤ai-engineer"
requisitos = ["RF-AG-05"]
depende_de = ["T-536"]
bloqueada_por = []
propiedad = [
  "features/agente/entorno_internal.py",
  "features/agente/prompts_internal.py",
  "features/agente/bucle_herramientas_internal.py",
  "tests/agente/test_t561_prompt_sin_marcador.py",
]
crea = ["features/agente/entorno_internal.py", "tests/agente/test_t561_prompt_sin_marcador.py"]
consume = []
arbitro = "tests/agente/test_t561_prompt_sin_marcador.py; tests/agente; arnés Exit Code 0"
[limites]
"features/agente/prompts_internal.py" = "Solo resolver los valores de la propiedad en armar_prompt (R2 y R3)."
"features/agente/bucle_herramientas_internal.py" = "Solo sustituir el auxiliar privado de T-536 por la importación de resolver_marcador."
```
Entregables: un solo resolutor de `${VAR:-defecto}` en la sala; el prompt del agente nunca lleva un marcador sin resolver. Prioridad media.

### T-526 — Panel operativo: textos del tablero de comisiones (vacíos, «Por validar», período y modal)
`¤panel-operativo`
```toml
id = "T-526"
ola = 48
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-04", "RF-ARM-08"]
depende_de = ["T-438", "T-451", "T-524", "T-551", "T-550"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/panel_operativo_service.py",
  "features/panel_operativo/ui/p05_tablero.ts",
  "tests/panel_operativo/test_t438b_tablero_textos.py",
  "features/panel_operativo/estaticos/app.js",
]
crea = ["tests/panel_operativo/test_t438b_tablero_textos.py"]
consume = ["arm_jarvis_service", "comisiones_service"]
arbitro = "tests/panel_operativo/test_t438b_tablero_textos.py; tests/panel_operativo; arnés Exit Code 0"
[limites]
"features/panel_operativo/panel_operativo_service.py" = "Solo la clave ventas_disponibles de tablero_comisiones y la rama sin comisiones de estado_cuenta_vendedor."
"features/panel_operativo/estaticos/app.js" = "Solo el texto del botón del inicio que navega a handoffs y el texto del error sin_red de apiFetch."
"features/panel_operativo/ui/p05_tablero.ts" = "Solo los textos de listas vacías, la columna Por validar, el selector de período, el título del modal y las celdas sin dato del estado de cuenta."
```
Entregables: el tablero distingue «sin ventas» de «sin fuente de ventas», muestra la comisión pendiente en «Por validar», arma el selector de período con `periodo_id` y rotula el modal como R9 de T-438. Textos de UXUI Glamping (`briefs\2026-12-06_UXUI_revision_T-438.md`). Dueña: UXUI Glamping.

---

## Ola 49 — Errores del panel en la página

### T-539 — Panel operativo: «Handoffs» pasa a «Con el equipo» en título, barra y chip
`¤panel-operativo`
```toml
id = "T-539"
ola = 49
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤frontend-developer"
requisitos = ["RF-PAN-05", "RF-PAN-13"]
depende_de = ["T-526"]
bloqueada_por = []
propiedad = [
  "tests/panel_operativo/test_t539_textos_con_el_equipo.py",
  "features/panel_operativo/componentes_internal.py",
  "features/panel_operativo/ui/p08_handoffs.ts",
  "features/panel_operativo/ui/p12_terminal_movil.ts",
  "features/panel_operativo/ui/p13_inbox_huespedes.ts",
  "features/panel_operativo/estaticos/app.js",
  "features/panel_operativo/ui/tests/textos/con_el_equipo.spec.ts",
]
crea = ["features/panel_operativo/ui/tests/textos/con_el_equipo.spec.ts", "tests/panel_operativo/test_t539_textos_con_el_equipo.py"]
consume = []
arbitro = "features/panel_operativo/ui/tests/textos/con_el_equipo.spec.ts; humo Playwright; arnés Exit Code 0"
[limites]
"features/panel_operativo/ui/p08_handoffs.ts" = "Solo el título de la vista."
"features/panel_operativo/ui/p12_terminal_movil.ts" = "Solo el texto del enlace handoffs de la barra inferior y la descripción de los avisos (:70)."
"features/panel_operativo/ui/p13_inbox_huespedes.ts" = "Solo el texto del chip del filtro handoff y el del chip de estado (:42)."
"features/panel_operativo/estaticos/app.js" = "Solo el título de la vista de handoffs."
"features/panel_operativo/componentes_internal.py" = "Solo el texto del enlace handoffs de la barra (:439)."
```
Entregables: «Handoffs» desaparece de lo que ve el equipo: título de P-08 «Conversaciones con el equipo por zona», chip de P-13 y barra de P-12 «Con el equipo» (o «Atención» si no cabe a 360 px). Textos de UXUI Glamping; ficha hija de T-526. Dueña: UXUI Glamping.

---

## Ola 50 — Resolver incidencia sin 500 y CSP del panel

### T-553 — Panel operativo: resolver una incidencia no da 500 si falla el aviso
`¤panel-operativo`
```toml
id = "T-553"
ola = 50
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤backend-developer"
requisitos = ["RF-PAN-08"]
depende_de = ["T-533", "T-545", "T-550"]
bloqueada_por = []
propiedad = ["features/panel_operativo/panel_operativo_service.py", "tests/panel_operativo/test_t553_resolver_sin_500.py"]
crea = ["tests/panel_operativo/test_t553_resolver_sin_500.py"]
consume = []
arbitro = "tests/panel_operativo/test_t553_resolver_sin_500.py; tests/panel_operativo; arnés Exit Code 0"
[limites]
"features/panel_operativo/panel_operativo_service.py" = "Solo resolver_incidencia: el PMS primero, cualquier fallo del aviso como huesped_avisado False con AVISO_INCIDENCIA_FALLIDO, y el reintento sin efectos."
```
Entregables: resolver nunca da 500 por el aviso una vez cerrada en el PMS; el reintento no vuelve al PMS. Prioridad media.

### T-552 — Pasillo: el panel se sirve con Content-Security-Policy
`¤panel-operativo`
```toml
id = "T-552"
ola = 50
fase = 9
estado = "pendiente"
sala = "pasillo_central"
rol = "¤¤backend-developer"
requisitos = ["RF-PAN-10", "RNF-07"]
depende_de = ["T-550", "T-551"]
bloqueada_por = []
propiedad = ["app_core/panel_crm_router.py", "tests/app_core/test_t552_csp_panel.py", "tests/e2e/test_t552_csp_panel_navegador.py"]
crea = ["tests/app_core/test_t552_csp_panel.py", "tests/e2e/test_t552_csp_panel_navegador.py"]
consume = ["panel_operativo_service"]
arbitro = "tests/app_core/test_t552_csp_panel.py; tests/e2e/test_t552_csp_panel_navegador.py; tests/app_core; humo Playwright; arnés Exit Code 0"
[limites]
"app_core/panel_crm_router.py" = "Solo la cabecera Content-Security-Policy en /panel, /panel/ y /panel/estaticos."
```
Entregables: CSP con script-src 'self' sin unsafe-inline en todo lo que sirve el panel. Prioridad alta; defensa en profundidad de T-551.

---

## Ola 51 — La notificación solo abre rutas del panel

### T-554 — Panel operativo: el aviso al teléfono solo abre rutas del panel
`¤panel-operativo`
```toml
id = "T-554"
ola = 51
fase = 9
estado = "pendiente"
sala = "panel_operativo"
rol = "¤¤security-engineer"
requisitos = ["RF-PAN-12", "RNF-07"]
depende_de = ["T-540", "T-551", "T-553"]
bloqueada_por = []
propiedad = [
  "features/panel_operativo/estaticos/sw.js",
  "features/panel_operativo/ui/tests/seguridad/ruta_push.spec.ts",
  "tests/panel_operativo/test_t554_ruta_push.py",
]
crea = ["features/panel_operativo/ui/tests/seguridad/ruta_push.spec.ts", "tests/panel_operativo/test_t554_ruta_push.py"]
consume = []
arbitro = "features/panel_operativo/ui/tests/seguridad/ruta_push.spec.ts; tests/panel_operativo/test_t554_ruta_push.py; tests/panel_operativo; humo Playwright; arnés Exit Code 0"
[limites]
"features/panel_operativo/estaticos/sw.js" = "Solo rutaSegura y su uso en push y notificationclick."
```
Entregables: la notificación solo abre rutas del propio panel. Prioridad media.


---

## Ola 52 — Proxies del panel: N=0 y N negativo, probados

### T-560 — Panel operativo: con N=0 la IP sale de client.host y N negativo no arranca (pruebas)
`¤panel-operativo`
```toml
id = "T-560"
ola = 52
fase = 9
estado = "sellada"
sala = "panel_operativo"
rol = "¤¤qa-engineer"
requisitos = ["RF-PAN-01"]
depende_de = ["T-545"]
bloqueada_por = []
propiedad = ["tests/panel_operativo/test_t560_sin_proxy.py"]
crea = ["tests/panel_operativo/test_t560_sin_proxy.py"]
consume = []
arbitro = "tests/panel_operativo/test_t560_sin_proxy.py; arnés Exit Code 0"
[limites]
"tests/panel_operativo/test_t560_sin_proxy.py" = "Solo A6b y A6c; las pruebas pasan sobre el código de T-545 y deben matar m6b y m6c."
```
Entregables: las pruebas de N=0 y N negativo que le faltaban a T-545; su exigencia es que mueran las mutaciones, no un rojo que falle. Prioridad media.
---

## Ola 53 — Archivo de fichas selladas y trampas del entorno

### T-564 — Pasillo central: archivar las fichas selladas sin perder prompts ni trazabilidad, y `docs/TRAMPAS_Y_RETIRADOS.md`
`¤tareas-glamping` `¤spec-glamping`
```toml
id = "T-564"
ola = 53
fase = 9
estado = "sellada"
sala = "pasillo_central"
rol = "¤¤qa-engineer"
requisitos = ["INV_ESPECIFICACION_VIVA"]
depende_de = []
bloqueada_por = []
propiedad = ["scripts/generar_prompts.py", "scripts/generar_trazabilidad.py", "scripts/archivar_selladas.py", "tests/test_tareas_sin_colision.py", "tests/test_especificacion.py", "tests/test_archivo_tareas.py", "governance/tareas/archivo/SELLADAS.md", "governance/tareas/README.md", "docs/spec/TRAZABILIDAD.md", "docs/TRAMPAS_Y_RETIRADOS.md"]
crea = ["scripts/archivar_selladas.py", "tests/test_archivo_tareas.py", "governance/tareas/archivo/SELLADAS.md", "docs/TRAMPAS_Y_RETIRADOS.md"]
consume = []
arbitro = "tests/test_archivo_tareas.py; arnés Exit Code 0"
[limites]
"tests/test_tareas_sin_colision.py" = "Solo _tareas() lee las dos fuentes; ninguna regla cambia."
"tests/test_especificacion.py" = "Solo las líneas de ids de tareas y de fuentes de fantasmas pasan a las dos fuentes."
"docs/spec/TRAZABILIDAD.md" = "Solo la regeneración con el orden (ola, id)."
"governance/tareas/README.md" = "Solo una línea que presenta archivo/SELLADAS.md."
"governance/tareas/archivo/SELLADAS.md" = "Se crea con su cabecera y sin fichas; las fichas llegan en el commit de gobernanza."
```
Entregables: los cuatro lectores de fichas consultan `TASKS.md` y `governance/tareas/archivo/SELLADAS.md`; `scripts/archivar_selladas.py` mueve las selladas con sello comprobable (`sellada_en`, ancestro de `origin/main`); la matriz se ordena por (ola, id); `docs/TRAMPAS_Y_RETIRADOS.md` con trampas del entorno y lo retirado. Spec en `docs/spec/tareas/T-564.md`. Fusionada en el PR #70 (`d925fdf`); se da de alta ya sellada en el commit de gobernanza que mueve las fichas.

---

## 4. Cómo tomar una tanda en paralelo

1. **Seleccionar la tanda activa (Ola 1 a 8 en Etapa I; Ola 9 a 12 en Etapa II):** Lanzar hasta **4 agentes en paralelo**, asignando a cada agente una tarea de la misma ola con su prompt atómico (`docs/spec/prompts/T-NNN.md`).
2. **Triaje obligatorio:** Cada agente inicia con `mcp_orchestrate_triage` indicando su `T-NNN` y su rastro; el rol asignado coincide con `rol` en el bloque TOML.
3. **Diseño documental y desarrollo Clean-Room:** En las Olas 1 a 8, cada agente actualiza primero `docs/modulos/<sala>.md`, implementa el contrato dentro de su `propiedad` y escribe sus dobles en `tests/<sala>/dobles.py`. Ningún agente toca archivos fuera de su `propiedad`.
4. **Sellado de la tarea:** Cada agente ejecuta `ejecutar_arnes_glamping` en Exit Code 0, consolida huellas `¦` a `¤`, cambia `estado = "sellada"` y cierra con `mcp_close_session`.
5. **Comprobación con plataformas de nube al final:** Solo cuando las 8 tandas de salas están selladas y enlazadas en `app_core` (Ola 9), se ejecutan las tandas de comprobación contra plataformas de nube y producción (Olas 10 a 12).

`¤tareas-glamping/`

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
