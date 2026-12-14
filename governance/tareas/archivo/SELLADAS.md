# Archivo de fichas selladas
`¤tareas-glamping`

> Fichas que salieron de [`TASKS.md`](../TASKS.md) porque están selladas y su sello se comprueba: `estado = "sellada"` y `sellada_en`, el sha del commit de `main` que las selló. Las mueve `scripts/archivar_selladas.py` sin cambiar su texto, salvo la línea `sellada_en`. `TASKS.md` sigue siendo el backlog vivo; los lectores de fichas consultan los dos archivos. No se edita a mano.

## Ola 1

Sección original de `TASKS.md`: «Ola 1 — Tanda 1 Clean-Room: Canal WhatsApp, Seguridad Base, Agente MVP y Web Pública».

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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
```
Entregables: diseño en `docs/modulos/web_huespedes.md`, rutas `/`, `/propiedades/{id}` y `/contacto`, plantillas Jinja2 con los tokens de `docs/FRONTEND.md` §6, carga del catálogo y límites por IP.

## Ola 2

Sección original de `TASKS.md`: «Ola 2 — Tanda 2 Clean-Room: Observabilidad Base, Motor RAG Sintético, Conector PMS Fake y Panel Base».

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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
```
Entregables: diseño en `docs/modulos/panel_operativo.md`, `sesiones_internal.py` (código por WhatsApp, cookie, CSRF), `bff_internal.py` con las rutas de sesión, handoffs e incidencias, `ui/` con P-01, P-02, P-08, P-09, P-10 (`docs/FRONTEND.md` §4), build en `estaticos/`, `esquema panel`. Los dobles de las compuertas consumidas viven en `tests/panel_operativo/dobles.py`. **Hecho cuando** un gestor de la zona A recibe 403 al tocar la zona B y las pruebas de US-09/US-10 pasan contra los dobles.

## Ola 3

Sección original de `TASKS.md`: «Ola 3 — Tanda 3 Clean-Room: Herramientas MCP Huéspedes, Búsqueda Web, Enrutador Multi-Propiedad y CRM Fake».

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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
```
Entregables: diseño en `docs/modulos/crm_conector.md`, `base_internal.py` (ABC `CRMConnector`), `fake_internal.py` (contactos, oportunidades, conversaciones asignables por zona, eventos), `registrar_receptor`, `esquema crm` (referencias). `publicar_venta`, cola y eventos firmados se completan en `T-601` (Ola 8).

## Ola 4

Sección original de `TASKS.md`: «Ola 4 — Tanda 4 Clean-Room: Calendario PMS Propio, Políticas RLS, Dominio Anfitriones y Administración del Panel».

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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
```
Entregables: P-11 usuarios, roles y bloqueos, auditoría, solicitudes de titulares, salud del sistema; auditoría de accesibilidad y presupuesto de rendimiento; función de comprobación de interfaz purificada sobre el build expuesta por la sala.

## Ola 5

Sección original de `TASKS.md`: «Ola 5 — Tanda 5 Clean-Room: Herramientas MCP Anfitrión, Blindaje de Seguridad, Observabilidad/Evals y Caché de Agente».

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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
```
Entregables: `cache_internal.py` (exclusión por términos de precio/disponibilidad), decisión de modelo registrada en la traza, acuse «un momento…» si una herramienta tarda más de 3 s.

## Ola 6

Sección original de `TASKS.md`: «Ola 6 — Tanda 6 Clean-Room: Web Solo Publicados, Motor de Comisiones, ARM «Jarvis» y Validación de Ventas en Panel».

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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
```
Entregables: P-03, P-04, P-07 (`docs/FRONTEND.md` §4), componentes `TarjetaVenta`, `HojaCorreccion`, `DialogoMotivo`, `ChatJarvis` probados contra dobles en `tests/panel_operativo/dobles.py`.

## Ola 7

Sección original de `TASKS.md`: «Ola 7 — Tanda 7 Clean-Room: Canal de Vendedores, Herramientas MCP Ventas, Estados de Cuenta Anfitriones y Tablero del Panel».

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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
```
Entregables: P-05, P-06 y el resto de P-11 (`docs/FRONTEND.md` §4), componentes `TarjetaMetrica`, `GraficoBarras`, `TablaDensa`.

## Ola 8

Sección original de `TASKS.md`: «Ola 8 — Tanda 8 Clean-Room: Firma/Cola CRM, Tablero ARM, Exportación de Comisiones y Terminal Móvil PWA».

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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
```
Entregables: manifiesto PWA, iconos propios y service worker que guarda solo el shell estático; pantalla P-12 (`docs/FRONTEND.md` §4); suscripción Web Push con claves VAPID leídas de entorno; `Idempotency-Key` en todas las acciones mutadoras del BFF.

## Ola 9

Sección original de `TASKS.md`: «Ola 9 — Tanda 9 Orquestación en Pasillo Central: Ensamblaje Modular de Compuertas y Contenedores».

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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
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
sellada_en = "aa04eede8b225d6911e070344ffe046e1f2abef6"
```
Entregables: enlace de `canal_vendedores.modo` y compuertas de `arm_jarvis`, `comisiones` y `anfitriones` en `app_core/contenedor.py`, `app_core/config_app.yaml` y `.env.example`, verificado en `tests/app_core/test_vendedores_app.py`.

## Ola 12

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
sellada_en = "e5c85784b0e98bd61c0e236788b73360107e6686"
[limites]
"features/panel_operativo/bff_internal.py" = "Solo la ruta /panel/sw.js: crear_router_bff la registra y crear_app_panel pierde su copia."
"features/panel_operativo/estaticos/sw.js" = "Solo la línea de CACHE_NAME y, en install, la precarga de SHELL_ASSETS con cache 'reload'. No cambia la lista SHELL_ASSETS ni fetch, activate, push o notificationclick."
"tests/app_core/test_worker_y_panel.py" = "Solo añade la prueba del montaje real de /panel/sw.js. No cambia las que ya existen."
"docs/modulos/panel_operativo.md" = "Solo la fila de GET /panel/sw.js y el nuevo archivo privado en la tabla de la sala."
```
Entregables: el servidor calcula el nombre de la caché del Service Worker a partir de los estáticos que precarga; ninguna ficha que cambie esos estáticos necesita tocar `sw.js`.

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
sellada_en = "f246af310b16313ae3e84129abe43f7070d27d79"
[limites]
".env.example" = "Solo las líneas PRIVACIDAD_URL=https://example.com/privacidad y PII_VAULT_KEY_ANTERIOR= (vacía), con sus comentarios."
```
Entregables: `.env.example` cubre las variables que añaden T-422 y T-423 antes de que lleguen; T-509 deja de tocar `.env.example`.

## Ola 13

Sección original de `TASKS.md`: «Ola 13 — Tanda 13 Corrección C1 Pasillo Central».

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
sellada_en = "28067d7521a522401ffb670deb27a08a62d2340c"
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
sellada_en = "feff7e8300cc16c956d2392d29688a49ea93dbb5"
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
sellada_en = "feff7e8300cc16c956d2392d29688a49ea93dbb5"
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
sellada_en = "feff7e8300cc16c956d2392d29688a49ea93dbb5"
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

## Ola 14

Sección original de `TASKS.md`: «Ola 14 — Tanda 14 Corrección C2, teléfonos internacionales y remitente en la reserva».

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
sellada_en = "de381e8b4de0d4e6e816e631f845e641af29dca3"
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
sellada_en = "feff7e8300cc16c956d2392d29688a49ea93dbb5"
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
sellada_en = "feff7e8300cc16c956d2392d29688a49ea93dbb5"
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
sellada_en = "feff7e8300cc16c956d2392d29688a49ea93dbb5"
[limites]
"features/pms_conector/pms_conector_service.py" = "Solo el argumento remitente_token, su guardado y fecha_checkout_de."
"features/pms_conector/persistencia_internal.py" = "Solo la columna remitente_token."
"docs/modulos/pms_conector.md" = "Solo la sección nueva de esta ficha."
```
Entregables: enlace local entre la reserva y el remitente, y la fecha de check-out por remitente.

## Ola 15

Sección original de `TASKS.md`: «Ola 15 — Tanda 15 Corrección C3 Escritura Conforme».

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
sellada_en = "242c972977ce3743765dced13a2ea4bebdfe63b7"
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
sellada_en = "feff7e8300cc16c956d2392d29688a49ea93dbb5"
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
sellada_en = "feff7e8300cc16c956d2392d29688a49ea93dbb5"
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
sellada_en = "feff7e8300cc16c956d2392d29688a49ea93dbb5"
[limites]
"tests/integracion/test_fase3.py" = "Solo la línea 227 y su importación: año de la incidencia en America/Guayaquil."
```
Entregables: parámetro `reloj`, siembra y años desde él; pruebas de calendario y contrato con fechas relativas.

## Ola 16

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
sellada_en = "ff592e0c9f812ceb67a3c0f36a89c2be9eef6de3"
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
sellada_en = "ff592e0c9f812ceb67a3c0f36a89c2be9eef6de3"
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
sellada_en = "ff592e0c9f812ceb67a3c0f36a89c2be9eef6de3"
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
sellada_en = "ff592e0c9f812ceb67a3c0f36a89c2be9eef6de3"
```
Entregables: la compuerta añade `AgenteService.estado_asistente()`, que devuelve `EstadoAsistente(disponible, motivo, desde, derivadas)` (tipo nuevo en `features/agente/tipos.py`). Solo se añade un método: las firmas existentes no cambian (regla 4). `docs/modulos/agente.md` documenta el método y el tipo. Va en la ola 16 porque ninguna otra ficha de esa ola reclama archivos de `agente`; `T-407` (ola 17) y `T-415` (ola 18) vuelven a tocar `agente_service.py` y `agente.md` después.

## Ola 17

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
sellada_en = "ff592e0c9f812ceb67a3c0f36a89c2be9eef6de3"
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

sellada_en = "b4922df032a360140839738a5ca56c2abcc3de31"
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
sellada_en = "b4922df032a360140839738a5ca56c2abcc3de31"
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

sellada_en = "ff592e0c9f812ceb67a3c0f36a89c2be9eef6de3"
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

## Ola 18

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
sellada_en = "e5c85784b0e98bd61c0e236788b73360107e6686"
```
Entregables: si los argumentos de una llamada no validan (`EntradaInvalida`), el bucle devuelve al modelo un error tipado para que corrija la llamada, dentro del tope de iteraciones, en lugar de degradar el turno a `herramienta_caida`. El mensaje de error pasa por `tokenizar_estructura` antes de volver al modelo, porque puede repetir argumentos con PII (A5).

## Ola 19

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

sellada_en = "feff7e8300cc16c956d2392d29688a49ea93dbb5"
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

sellada_en = "b4922df032a360140839738a5ca56c2abcc3de31"
[limites]
"features/herramientas_glamping/esquemas/reportar_incidencia.json" = "Solo el pattern de incidencia_id pasa a ^I-[0-9]{4}-[0-9]{4,5}$ y se le agrega x-pii-exento."
"features/herramientas_glamping/herramientas_internal.py" = "Solo el id de respaldo (línea 496) pasa de 4 hexadecimales a 4 dígitos decimales."
"tests/herramientas_glamping/test_x_pii_esquemas.py" = "Solo añade a la tabla R1 la entrada (\"reportar_incidencia\", \"incidencia_id\"): {\"x-pii-exento\": True}."
```
Entregables: `incidencia_id` queda acotado a `^I-[0-9]{4}-[0-9]{4,5}$` y declarado `x-pii-exento`, para que nunca tenga forma de teléfono. Se descarta `{4,8}`: el Arquitecto midió que con sufijos de 6 a 8 dígitos cerca del 90 % se detecta como TELEFONO. El id de respaldo de `herramientas_internal.py` usa 4 dígitos decimales en lugar de 4 hexadecimales, para cumplir el pattern. `docs/modulos/herramientas_glamping.md` documenta el pattern y la exención. `tests/herramientas_glamping/test_x_pii_esquemas.py` lo creó T-408 y ya está en `main`; su caso `test_r1_anotaciones_obligatorias` exige que las rutas anotadas sean exactamente las de la tabla `R1`, así que la propiedad lo incorpora, solo para añadir a `R1` la entrada de `incidencia_id` (decisión del CTO, 2026-11-25). Su A10 admite la exención de incidencia_id solo si el pattern rechaza sufijos de 6 dígitos o más, y T-419 la cumple sin tocarla. `test_t419_incidencia_id.py` prueba el pattern acotado, la exención declarada, las cero fugas del detector sobre ids válidos y el id de respaldo en dígitos.

## Ola 20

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
sellada_en = "e5c85784b0e98bd61c0e236788b73360107e6686"
[limites]
"features/herramientas_glamping/herramientas_internal.py" = "Solo el despacho y la ejecución de crear_reserva_preliminar."
"tests/herramientas_glamping/test_contratos.py" = "Solo el argumento opcional nuevo del doble del PMS."
```
Entregables: la reserva que crea el asistente para un huésped lleva su remitente.

## Ola 21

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
sellada_en = "b4922df032a360140839738a5ca56c2abcc3de31"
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
sellada_en = "feff7e8300cc16c956d2392d29688a49ea93dbb5"
[limites]
"features/crm_conector/crm_conector_service.py" = "Solo la rama ninguno, conectado, publicar_venta, publicar_anulacion, procesar_cola y reintentar_publicacion."
"features/crm_conector/cola_internal.py" = "Solo la comprobación de la ventana en procesar_cola_reintentos."
"features/crm_conector/config_crm_conector.yaml" = "Solo el comentario de proveedores."
```
Entregables: `CRM_PROVEEDOR=ninguno` persiste sin reintentar y no finge éxito.

## Ola 22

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

sellada_en = "b4922df032a360140839738a5ca56c2abcc3de31"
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

sellada_en = "feff7e8300cc16c956d2392d29688a49ea93dbb5"
[limites]
"features/canal_whatsapp/canal_whatsapp_service.py" = "Solo el método con_audio."
"features/canal_whatsapp/medios_internal.py" = "Solo eliminar en AlmacenamientoMedios y GestorMedios.con_audio."
"features/canal_whatsapp/persistencia_internal.py" = "Solo eliminar_medio."
"docs/modulos/canal_whatsapp.md" = "Solo la sección del audio."
```
Entregables: `CanalWhatsappService.con_audio` entrega los bytes y el tipo MIME de un audio a una función y elimina siempre el medio, del almacén y de `canal.medios`, también cuando algo falla.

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
sellada_en = "e5c85784b0e98bd61c0e236788b73360107e6686"
[limites]
"features/arm_jarvis/arm_jarvis_service.py" = "Solo el método nuevo nombres_vendedores y su exportación del error."
"features/arm_jarvis/tipos.py" = "Solo la excepción ConsultaNoAutorizada."
```
Entregables: `nombres_vendedores`. Bloquea pagar comisiones desde el tablero.

## Ola 23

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

sellada_en = "b4922df032a360140839738a5ca56c2abcc3de31"
[limites]
"features/canal_whatsapp/canal_whatsapp_service.py" = "Solo la función pública crear_cliente_meta y su entrada en __all__."
"docs/modulos/canal_whatsapp.md" = "Solo la sección del cliente de Meta."
```
Entregables: La sala `canal_whatsapp` trae el cliente real de la Cloud API de Meta (`enviar`, `obtener_url_medio`, `descargar_bytes`), con un solo intento por llamada, plazo, URL de descarga acotada a los dominios de Meta, sin redirecciones, tamaño máximo y sin el token en repr, mensajes ni logs. `crear_cliente_meta` devuelve `None` si faltan `META_ACCESS_TOKEN` o `META_PHONE_NUMBER_ID`.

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
sellada_en = "feff7e8300cc16c956d2392d29688a49ea93dbb5"
[limites]
"features/observabilidad/observabilidad_service.py" = "Solo el parámetro nuevo del constructor y el método notificar_alertas."
"features/observabilidad/config_observabilidad.yaml" = "Solo alertas.repetir_min."
```
Entregables: `notificar_alertas` con transporte inyectable.

## Ola 24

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

sellada_en = "e5c85784b0e98bd61c0e236788b73360107e6686"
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
sellada_en = "e5c85784b0e98bd61c0e236788b73360107e6686"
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

## Ola 25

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
sellada_en = "b4922df032a360140839738a5ca56c2abcc3de31"
[limites]
"features/observabilidad/observabilidad_service.py" = "Solo la función pública crear_transporte_alertas y su entrada en __all__."
```
Entregables: `crear_transporte_alertas`.

## Ola 27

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
sellada_en = "b4922df032a360140839738a5ca56c2abcc3de31"
[limites]
"features/crm_conector/http_internal.py" = "Solo _transporte_defecto."
"features/crm_conector/tipos.py" = "Solo la excepción nueva CRMSinConfigurar."
"features/crm_conector/cola_internal.py" = "Solo el manejo de CRMSinConfigurar en reintentar_publicacion_manual."
"tests/integracion/test_fase6.py" = "Solo inyectar el transporte en los tres casos que publican."
```
Entregables: el transporte sin URL falla y la venta queda en la cola.

**contrato_pendiente:** la publicación sin URL cuenta como intento y fija `proximo_intento`; corregirlo es de otra ficha.

## Ola 35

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
sellada_en = "a8fb3dff3ddc106ce0adaa622507ff9f134ed739"
[limites]
"features/arm_jarvis/dobles_internal.py" = "Solo lo que devuelven enviar y enviar_plantilla de DobleCanalWhatsApp y la clase nueva ResultadoEnvioDoble."
"tests/arm_jarvis/test_notificacion.py" = "Solo la aserción de :120, que pasa a error == excepcion y error_clase no vacío."
```
Entregables: `notificar_validacion` y `notificar_rechazo` devuelven `True` solo si el canal devolvió un resultado con `estado` `sent`, `delivered` o `read`; `None`, `failed`, un resultado sin `estado` o un canal sin método de envío acaban en `notificaciones_fallidas` sin texto del error y emiten el evento `NOTIFICACION_FALLIDA` sin destinatario. Prioridad media, antes del tráfico real.

## Ola 36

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
sellada_en = "b4922df032a360140839738a5ca56c2abcc3de31"
[limites]
"infra/gcp/setup_cloud_sql.sh" = "Solo las banderas de retención de copias y de registros."
"infra/backups/backup.sh" = "Solo la eliminación de copias vencidas."
"infra/backups/README.md" = "Solo la rotación y la regla de restauración."
```
Entregables: rotación de 7 días declarada y comprobada.

## Ola 37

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
sellada_en = "b4922df032a360140839738a5ca56c2abcc3de31"
[limites]
"infra/backups/backup.sh" = "Solo la clave, el volcado y la limpieza."
"infra/backups/restaurar.sh" = "Solo la clave, los requisitos de la restauración y la limpieza del descifrado."
"infra/backups/README.md" = "Solo el uso de la clave, los fallos y el procedimiento de la clave expuesta."
```
Entregables: sin clave por defecto ni volcado sintético.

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
sellada_en = "a8fb3dff3ddc106ce0adaa622507ff9f134ed739"
[limites]
"tests/e2e/conftest.py" = "Solo añadir WEB_WHATSAPP_NUMERO (valor de prueba, nunca un número real) a ENTORNO_TEST."
```
Entregables: ENTORNO_TEST con un número ficticio (593000000000) para que la web pública no falle cerrada en las pruebas de extremo a extremo. Prioridad alta (desbloquea T-538).

## Ola 42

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
sellada_en = "a8fb3dff3ddc106ce0adaa622507ff9f134ed739"
[limites]
".env.example" = "Solo la línea CONTACTO_EMERGENCIA_GLAMPING_IMBABURA= vacía, con su comentario."
```
Entregables: `.env.example` cubre la variable que referencia T-535; desbloquea el PR #64 de la tanda H.

## Ola 43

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
sellada_en = "e5c85784b0e98bd61c0e236788b73360107e6686"
[limites]
"features/panel_operativo/sesiones_internal.py" = "Solo solicitar_codigo y verificar_codigo (con su actor_token de auditoría)."
"features/panel_operativo/estaticos/app.js" = "Solo los textos del paso del código en renderizarAcceso."
"features/panel_operativo/ui/tests/acceso/acceso.spec.ts" = "Solo el caso del rechazo del servidor, que pasa a un correo mal formado."
"features/panel_operativo/panel_operativo_service.py" = "Solo responder, responder_inbox, resolver_incidencia y los valores por defecto de huesped_telefono (registrar_handoff_interno, registrar_conversacion_inbox, registrar_incidencia_interna y las vistas del inbox). No toca registrar_anfitrion (T-464)."
"features/panel_operativo/bff_internal.py" = "Solo los endpoints POST /sesion/codigo y POST /incidencias/{incidencia_id}/resolver."
"docs/modulos/panel_operativo.md" = "Solo el tipo de codigos_acceso.usuario_id (text)."
```
Entregables: pedir y verificar el código responden igual con cuenta y sin ella (código fantasma); con WhatsApp caído el login dice lo mismo a todos y se queda en el paso del correo, y responder y responder_inbox rechazan sin guardar el mensaje; resolver_incidencia resuelve y dice que el huésped no fue avisado; ninguna conversación sin número envía a `+593990000000`. Textos de UXUI Glamping. Tanda G con T-440: T-440 no se fusiona sin esta ficha. Se adelanta en la práctica a T-464 (ola 42), que parte del código que deje esta.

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
sellada_en = "a8fb3dff3ddc106ce0adaa622507ff9f134ed739"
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
sellada_en = "fcef6b2f56692f17311bd5fd77abbab7bc623934"
[limites]
".env.example" = "Solo las diez líneas de T-536, T-537, T-541, T-545 y T-548 (docs/spec/tareas/T-557.md), con sus comentarios; las de contacto y DIARIO_SUPRESIONES_URI vacías."
```
Entregables: `.env.example` cubre las variables que añaden T-536, T-537, T-541, T-545 y T-548; `test_compose` no cae con ninguna.

## Ola 44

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
sellada_en = "f246af310b16313ae3e84129abe43f7070d27d79"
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
sellada_en = "a8fb3dff3ddc106ce0adaa622507ff9f134ed739"
[limites]
"features/web_huespedes/web_huespedes_service.py" = "Solo la lectura de whatsapp_numero e ip_hmac_secreto en el constructor, sal_ip_efimera y crear_enlace_contacto."
"tests/web_huespedes/test_contacto.py" = "Solo fijar WEB_WHATSAPP_NUMERO con monkeypatch en los dos casos que construyen el servicio con cargar_config()."
```
Entregables: la web pública no arma enlaces `wa.me/593999999999`: sin `WEB_WHATSAPP_NUMERO`, `crear_enlace_contacto` falla cerrada con `ErrorWebHuespedes` y la ruta muestra su mensaje; sin `WEB_IP_HMAC_SECRET`, el servicio usa una sal aleatoria por instancia y lo marca con `sal_ip_efimera()` (R4), nunca una sal escrita en el código.

## Ola 45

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
sellada_en = "fcef6b2f56692f17311bd5fd77abbab7bc623934"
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
sellada_en = "fcef6b2f56692f17311bd5fd77abbab7bc623934"
[limites]
"features/arm_jarvis/notificador_internal.py" = "Solo los parámetros de enviar_plantilla y el nombre en enviar."
"features/arm_jarvis/dobles_internal.py" = "Solo el argumento nombre de DobleCanalWhatsApp.enviar."
"tests/arm_jarvis/test_t543_notificador_sin_falso_envio.py" = "Solo añadir *, nombre: str | None = None a la firma de enviar del canal falso."
```
Entregables: las plantillas del ARM llevan el nombre del vendedor como primera variable y enviar lo recibe por palabra clave. Prioridad media.

## Ola 46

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
sellada_en = "fcef6b2f56692f17311bd5fd77abbab7bc623934"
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
sellada_en = "fcef6b2f56692f17311bd5fd77abbab7bc623934"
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
sellada_en = "a8fb3dff3ddc106ce0adaa622507ff9f134ed739"
[limites]
"features/panel_operativo/estaticos/app.js" = "Solo escaparHtml, las interpolaciones del inventario, todos los atributos on…= (pasan a data-* con addEventListener) y las clases cerradas."
"features/panel_operativo/estaticos/index.html" = "Solo el onclick de cerrar sesión, que pasa a data-accion."
```
Entregables: ningún dato del servidor se ejecuta en el panel; ids en data-* con listeners; guarda de fuente sin interpolaciones crudas. Prioridad alta; condición del CTO: no hay tráfico real de WhatsApp sin esta ficha en main.

## Ola 47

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
sellada_en = "f246af310b16313ae3e84129abe43f7070d27d79"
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
sellada_en = "f246af310b16313ae3e84129abe43f7070d27d79"
[limites]
"tests/web_huespedes/test_t559_sin_proxy.py" = "Solo A3b y A3c; las pruebas pasan sobre el código de T-548 y deben matar m3b y m3c."
```
Entregables: la prueba de N=0 que le faltaba a T-548; su exigencia es que muera la mutación, no un rojo que falle. Prioridad media.

## Ola 52

Sección original de `TASKS.md`: «Ola 52 — Proxies del panel: N=0 y N negativo, probados».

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
sellada_en = "f246af310b16313ae3e84129abe43f7070d27d79"
[limites]
"tests/panel_operativo/test_t560_sin_proxy.py" = "Solo A6b y A6c; las pruebas pasan sobre el código de T-545 y deben matar m6b y m6c."
```
Entregables: las pruebas de N=0 y N negativo que le faltaban a T-545; su exigencia es que mueran las mutaciones, no un rojo que falle. Prioridad media.

## Fin del archivo

`¤tareas-glamping/`

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
