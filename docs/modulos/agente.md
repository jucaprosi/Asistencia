# Módulo `agente` — Agente Google Gemini / Claude y enrutador multi-propiedad
`¤agente-enrutador`

| Campo | Valor |
| :--- | :--- |
| Sala | `features/agente/` |
| Compuerta | `agente_service.py` → `AgenteService` |
| Privados | `enrutador_internal.py`, `prompts_internal.py`, `bucle_herramientas_internal.py`, `memoria_internal.py`, `cache_internal.py`, `cliente_modelo_internal.py`, `tipos.py` |
| Config | `config_agente.yaml` |
| Rol | `¤¤machine-learning-engineer` |
| Requisitos | RF-AG-01..07 · RNF-01, 02, 16 · INV_PROPIEDAD_RESUELTA, INV_SIN_FUGA_ENTRE_PROPIEDADES, INV_CACHE_SIN_PRECIOS, INV_PII_FUERA_DEL_MODELO |
| Tareas | TASK-001 (02, 04, 05, 06), TASK-004 (01, 03), TASK-005 (07), T-903 (ADR-0019) |

## Propósito
Atender conversaciones de huéspedes: resolver la propiedad, componer el prompt del glamping/propiedad aislando datos sintéticos, exponer solo las herramientas del rol, ejecutar el bucle de *tool use* con Google Gemini (`gemini-3.8-flash` y `gemini-3.5-flash-lite` vía Vertex AI, a través de la compuerta de la sala `inferencia`; ADR-0021) con tope de 6 iteraciones, mantener memoria persistida de los últimos 30 mensajes (24 horas) redactada de PII y degradar de forma explícita ante caídas de servicios externos o del modelo. El ARM consume el modelo por la misma compuerta `inferencia_service.py`, no por esta sala: compuerta de inferencia inyectada por `app_core` (ADR-0021).

## Tipos del dominio (`tipos.py`)

```python
class ModoAgente(str, Enum): ACTIVO, SILENCIO           # silencio durante handoff
@dataclass(frozen=True)
class ContextoConversacion: conversacion_id: str; identidad_token: str; rol: str; propiedad_id: str | None; modo: ModoAgente; ventana_24h_hasta: datetime | None
@dataclass(frozen=True)
class Respuesta: texto: str; botones: tuple[tuple[str, str], ...]; lista: tuple[tuple[str, str], ...]; herramientas_usadas: tuple[str, ...]; chunks_citados: tuple[str, ...]; modelo: str; tokens_in: int; tokens_out: int; costo_usd: Decimal; degradada: bool
@dataclass(frozen=True)
class EstadoAsistente: disponible: bool; motivo: str; desde: datetime | None; derivadas: int   # T-417: motivo es un código ("" si disponible), nunca texto de cara al usuario
@dataclass(frozen=True)
class ResolucionPropiedad: propiedad_id: str | None; metodo: Literal["codigo_reserva", "nombre", "direccion", "contexto", "pregunta"]; candidatas: tuple[str, ...]
@dataclass(frozen=True)
class LlamadaHerramienta: id: str; nombre: str; argumentos: Mapping[str, Any]
@dataclass(frozen=True)
class RespuestaModelo: texto: str; llamadas_herramientas: tuple[LlamadaHerramienta, ...]; tokens_in: int; tokens_out: int; costo_usd: Decimal; modelo: str
@dataclass(frozen=True)
class MensajeMemoria: mensaje_id: str; conversacion_id: str; direccion: Literal["in", "out"]; tipo: str; contenido_token: str; traza_id: str | None; instante: datetime
```

## Arquitectura de Módulos Privados

- **`prompts_internal.py` (`PromptsManager`):** Carga en arranque la plantilla `docs/prompts/system-prompt-glamping.md` e inyecta únicamente los datos sintéticos de la propiedad resuelta (`config_agente.yaml`). Garantiza `INV_SIN_FUGA_ENTRE_PROPIEDADES` asegurando que variables de una propiedad nunca se mezclan con otra. Calcula el hash SHA-256 canónico del prompt para versionarlo en cada traza de observabilidad.
- **`cliente_modelo_internal.py` (`ClienteModelo`, `DobleClienteModelo`):** Gestiona la comunicación con el modelo de lenguaje aplicando timeout de 30 s (`timeout_modelo_s`). Mide tokens entrantes y salientes y calcula costos en USD. Ante timeouts lanza `TimeoutModelo` y ante errores lanza `ModeloNoDisponible`. Incluye doble de pruebas programable para simulaciones clean-room.
- **`bucle_herramientas_internal.py` (`BucleHerramientas`):** Orquesta el ciclo de invocación al modelo y ejecución de herramientas con tope por defecto de 6 iteraciones (`tope_iteraciones`). Verifica `INV_PROPIEDAD_RESUELTA` antes de despachar herramientas que requieren propiedad. Emite acuse «un momento…» si una herramienta tarda más de 3 s (`acuse_si_tarda_s`), registrando `acuse_espera_herramienta` en observabilidad y notificando por canal. Si una herramienta falla o el PMS/RAG cae, no inventa disponibilidad ni datos; genera respuesta degradada ofreciendo handoff humano configurado y registra el motivo en la traza. Si el bucle supera 6 iteraciones, escala con motivo `limite_iteraciones`. Recibe `seguridad` obligatoria por palabra clave (T-407): antes de anexar cada resultado al historial pasa la salida por `seguridad.tokenizar_estructura` con las rutas `x-pii` y los exentos con `pattern` del `esquema_salida` de la herramienta (`_campos_de_esquema`: `properties` → `a.b`, `items` → `lista[]`; sin anotaciones o fuera de `herramientas_disponibles`, sin campos) y `titular_hash = identidad.numero_hash` o `None`. Si la tokenización lanza, falla cerrado: degrada con `herramienta_caida`, no anexa la salida y registra `ERROR` `salida_herramienta_no_tokenizada` con `herramienta` y `tipo_error`, sin valores. **Argumentos inválidos (T-415):** si la compuerta de herramientas lanza `EntradaInvalida` (importada solo de `herramientas_glamping_service`), el turno no se degrada: el bucle anexa un mensaje `tool` con el `id` y el `name` de la llamada y el contenido `{"error": "entrada_invalida", "mensaje": <mensaje_usuario>}` pasado por `tokenizar_estructura` (conversación del turno y `titular_hash`, sin campos), registra `WARNING` `argumentos_invalidos` con `herramienta` y `traza_id` (sin mensaje ni argumentos) y sigue con las demás llamadas del turno. Cada reintento es una vuelta más del modelo dentro de `tope_iteraciones`. Si tokenizar el error lanza, falla cerrado: degrada con `herramienta_caida` y registra `ERROR` `error_entrada_no_tokenizado` con `herramienta` y `tipo_error`. Las demás excepciones de la herramienta siguen degradando con `herramienta_caida`.
- **`cache_internal.py` (`CacheSemantico`, `seleccionar_modelo`):** Implementa el caché semántico persistente (`agente_cache_semantico`) y el enrutamiento inteligente entre modelo principal (`claude-opus-5-5`) y económico (`claude-haiku-5-5`). Garantiza la invariante `INV_CACHE_SIN_PRECIOS`: rechaza almacenar o servir respuestas o consultas que contengan términos de precio, costo, tarifa, cotización o disponibilidad. Enruta preguntas frecuentes de bajo riesgo (horario, ubicación, wifi, clima) al modelo económico y consultas críticas o con herramientas al modelo principal, registrando la decisión en la traza para auditar RNF-16 (costo ≤ 0.10 USD).
- **`memoria_internal.py` (`MemoriaConversacion`):** Persiste el estado de las conversaciones y los mensajes en tablas SQLite/PostgreSQL que implementan el `esquema agente`. Aplica la invariante `INV_PII_FUERA_DEL_MODELO`: almacena exclusivamente `contenido_token` (redactado de PII). Recupera los últimos 30 mensajes dentro de una ventana de 24 horas. Permite la conservación íntegra del contexto y el historial tras reinicios simulados del contenedor.

## Compuerta (`agente_service.py`)

```python
class AgenteService:
    def __init__(self, config, *, seguridad, herramientas=None, conocimiento=None, canal=None, observabilidad=None,
                 pms=None, memoria=None, cliente_modelo=None, inferencia=None) -> None: ...  # T-407: seguridad obligatoria, sin doble por defecto
    def atender(self, mensaje: MensajeLimpio) -> Respuesta: ...                               # entrada principal (RF-AG-04, 05)
    def resolver_propiedad(self, mensaje: MensajeLimpio, contexto: ContextoConversacion) -> ResolucionPropiedad: ...  # RF-AG-01 (TASK-004)
    def herramientas_para(self, rol: str, propiedad_id: str | None) -> tuple[str, ...]: ...   # RF-AG-03 (TASK-004)
    def entrar_en_silencio(self, conversacion_id: str, motivo: str) -> None: ...               # handoff
    def reanudar(self, conversacion_id: str) -> None: ...
    def enviar_checkins_del_dia(self, fecha: date) -> int: ...                                 # tarea programada (US-03)
    def contexto(self, conversacion_id: str) -> ContextoConversacion: ...                     # RF-AG-06
    def estado_asistente(self) -> EstadoAsistente: ...                                         # RF-AG-05, T-417: estado para el panel
```

**`estado_asistente` (T-417).** Barato y sin efectos: solo consulta `inferencia.estado()` y un estado privado en proceso (cada instancia de Cloud Run cuenta lo suyo; el agregado entre instancias requeriría persistencia y queda fuera de alcance).
- **R1/R2.** `disponible` es `True` solo con una inferencia inyectada cuyo `estado().disponible` es `True`. El `motivo` es un código: `sin_inferencia` sin compuerta, `estado_inferencia_ilegible` si `estado()` lanza (no propaga) y, en los demás casos, el `motivo` de `EstadoInferencia`.
- **R3.** `desde` (UTC, reloj `_ahora()` del módulo) se abre al observar la indisponibilidad por primera vez, no cambia mientras dure y vuelve a `None` con `derivadas = 0` en la transición a disponible, que es el único punto de reinicio.
- **R4.** `atender` consulta la inferencia por sí mismo y suma 1 a `derivadas` cuando entrega una respuesta `degradada` con texto mientras el agente está indisponible. El silencio por handoff (texto vacío) y la degradación con el agente disponible no suman.
- **Pausa dinámica (T-420).** Cada respuesta de `_generar_degradacion` lleva `motivo_degradacion` (`""` si no se degradó). Si la respuesta del bucle trae un código de `MOTIVOS_PAUSA` (`tope_diario_alcanzado`, `proveedor_no_disponible`, `timeout_modelo`, `modelo_no_disponible`), se abre la pausa con ese código. Cualquier otra respuesta del bucle la cierra, porque el modelo sí respondió (también una degradación por herramienta o por límite de iteraciones). El silencio por handoff, la pregunta de propiedad y el acierto del caché no la tocan.
- **R5 de T-420.** `disponible` es `True` solo con la configuración disponible y sin pausa. Si la configuración no está disponible, su motivo manda; si no, el motivo es el de la pausa. La respuesta que abre la pausa ya cuenta como derivada. Mientras dure, `atender` sigue llamando al modelo en cada mensaje para detectar la vuelta. El estado vive en el proceso, como el de T-417.

## Configuración (`config_agente.yaml`)
`modelos {principal: ${MODELO_PRINCIPAL}, economico: ${MODELO_ECONOMICO}}`, `clave_api: ${ANTHROPIC_API_KEY}`, `tope_iteraciones: 6`, `timeout_modelo_s: 30`, `memoria {mensajes: 30, horas: 24}`, `prompts {enrutador: docs/prompts/system-prompt-enrutador.md, glamping: ..., departamentos: ...}`, `propiedades {glamping: {...}, departamento_centro: {...}}`, `escalamiento {contacto_humano_defecto, nombre_gestor_defecto}`.

## Compuertas que consume
`seguridad` (obligatoria; `autorizar`, `tokenizar`, `tokenizar_estructura` para las salidas de herramientas, `rehidratar` vía `filtrar_salida`), `herramientas_glamping` (ejecución de herramientas), `conocimiento` (recuperación para preguntas sin herramienta), `pms_conector` (solo a través de herramientas; nunca directo), `canal_whatsapp` (`enviar`, `enviar_plantilla` para check-in), `observabilidad` (iniciar traza, spans, logs estructurados, cerrar traza).

## Errores
`PropiedadAmbigua` (se convierte en pregunta con lista), `ModeloNoDisponible` (→ respuesta degradada + handoff), `TimeoutModelo` (→ degradada + handoff), `TopeIteraciones` (→ escalamiento con motivo limite_iteraciones), `HerramientaFallida` (se comunica sin inventar disponibilidad/datos), `PropiedadRequeridaNoResuelta` (violación de `INV_PROPIEDAD_RESUELTA`), `ConversacionEnSilencio` (no responde).

## Persistencia (`esquema agente`)
- `agente.conversaciones`: `conversacion_id PK, identidad_token, canal, propiedad_id, estado, modo, resultado, abstenciones_seguidas, ventana_24h_hasta, creada, actualizada`.
- `agente.mensajes`: `mensaje_id PK, conversacion_id FK, direccion, tipo, contenido_token, traza_id, instante`.
- `agente.envios_programados`: `codigo_reserva, plantilla, fecha, mensaje_id, creado_en PK (codigo_reserva, plantilla, fecha)` (`INV_ENVIO_UNICO`).
- `agente.cache_semantico`: `hash_consulta PK, embedding, respuesta, creado_en, expira_en`.

## Invariantes Garantizadas
- **`INV_PII_FUERA_DEL_MODELO`:** Todo texto ingresado al modelo y almacenado en `agente.mensajes` (`contenido_token`) está purificado de PII, incluida la salida de cada herramienta (T-407). La rehidratación a texto claro se ejecuta exclusivamente al retornar vía `seguridad_service.filtrar_salida`.
- **`INV_PROPIEDAD_RESUELTA`:** Ninguna herramienta con dependencia de propiedad se ejecuta sin que `propiedad_id` esté previamente validado y resuelto en el contexto. Ante ambigüedad, el agente pregunta con lista de opciones sin invocar herramientas.
- **`INV_SIN_FUGA_ENTRE_PROPIEDADES`:** La renderización de prompts aísla estrictamente la información de cada propiedad sin filtrar datos de inmuebles vecinos.
- **`INV_ENVIO_UNICO`:** `enviar_checkins_del_dia` aplica `INSERT ... ON CONFLICT DO NOTHING` en `agente.envios_programados` garantizando que una reserva no reciba instrucciones duplicadas en un mismo día tras reinicios.
- **`INV_ALLOWLIST_POR_ACCION`:** La compuerta expone y permite únicamente las herramientas explícitamente autorizadas para el rol del remitente, registrando el conjunto expuesto en la traza.
- **`INV_CACHE_SIN_PRECIOS`:** `servida_de_cache(r) ⇒ ¬contiene(r, precio ∨ disponibilidad)`. Se rechaza almacenar o servir respuestas o consultas que incluyan precios, tarifas, cotizaciones, costos o cupos, canalizándolas siempre a través del modelo principal.

## Tests (árbitro)
`tests/agente/test_prompts.py`, `tests/agente/test_bucle_herramientas.py`, `tests/agente/test_degradacion.py`, `tests/agente/test_memoria.py`, `tests/agente/test_enrutador.py`, `tests/agente/test_allowlist_herramientas.py`, `tests/agente/test_planificador.py`, `tests/agente/test_enrutamiento_modelos.py`, `tests/agente/test_pii_salidas_herramientas.py`, `tests/agente/test_sin_doble_seguridad_en_servicios.py` (T-407; el doble `DobleSeguridadNulo` vive en `tests/agente/dobles.py`). Suite de evaluación: `evals/enrutador.jsonl` (20/20 aciertos en CI).

`¤agente-enrutador/`

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
