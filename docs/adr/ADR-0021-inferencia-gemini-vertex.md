# ADR-0021 — Inferencia Gemini en Vertex AI con ADC, región us, sala inferencia y falla cerrada
`¤inferencia` `¤agente-enrutador`

| Campo | Valor |
| :--- | :--- |
| Estado | **Aceptado** (decisiones del propietario, 2026-11-23). Opción 1 elegida por el propietario (2026-11-24) con base en el dictamen ADPA del Arquitecto. El tráfico real con huéspedes queda bloqueado por ADR-0012 |
| Fecha | 2026-11-23 |
| Decisores | Propietario del proyecto, CTO |
| Revisores | Tech Lead G.I., Arquitecto ADPA G.I., QA G.I., UX/UI G.I.; asesoría externa de CTO Evydentia (plataforma LOPDP 360) |
| Sustituye parcialmente | [ADR-0019](ADR-0019-despliegue-google-cloud-y-gemini.md): el respaldo a Claude, la ubicación del conector y la extracción multimodal de comprobantes (el modelo ya no recibe imágenes de comprobantes) |
| Depende de | [ADR-0012](ADR-0012-residencia-datos.md) (residencia y transferencia internacional) |

## Contexto
El agente aún no llama a un modelo real: `ClienteModelo` responde con un texto simulado cuando no tiene conector (falla abierta). La configuración tiene valores de respaldo (`us-central1`, `claude-opus-5-5`, API keys anidadas), y en `us-central1` no está disponible `gemini-3.8-flash`. La revisión del equipo encontró además siete bloqueantes en el código actual:
1. respuesta simulada sin conector;
2. valores por defecto vivos y nombres de variables incoherentes;
3. el timeout no corta la llamada;
4. el turno del modelo pierde las `function_call` y la `thought_signature`;
5. los resultados de herramientas usan un rol `tool` que Gemini no acepta;
6. el modelo enrutado no llega al proveedor;
7. el respaldo a Claude contradice esta decisión.

## Opciones consideradas
1. **Sala nueva `features/inferencia/`, consumida por `agente` y por el ARM (elegida): unificación por compuerta canónica (ADPA §5 fase 2, §3).**
   - ADPA §5 no prohíbe unificar entre salas: prohíbe compartir código sin pasar por una compuerta. Unificar Vertex detrás de `inferencia_service.py` es el mecanismo que prescribe la fase de sellado.
   - `inferencia` es una sala de dominio con identidad propia (modelo, región, transferencia LOPDP), igual que `seguridad` es dueña de la tokenización (§2.4).
   - La contención de fallos se conserva (§1): una caída se contiene con la falla cerrada y con la cortesía y el handoff en `agente`.
   - El ARM consume solo texto: los comprobantes en imagen no van al modelo (Decisión 12). La extracción de ventas en texto también necesita la lista blanca y la región.
2. **Cliente Vertex duplicado en `agente` y en `arm_jarvis`, cada uno con su lista blanca. Descartada:** dos listas blancas, dos mapas de región y dos avisos LOPDP que pueden divergir sin que nada lo detecte, con un riesgo legal en esa divergencia.
3. Un archivo `vertex_internal.py` dentro de `agente`. Deja deuda cuando el ARM necesite el modelo.
4. AI Studio con API key. Descartada: agrega un secreto y no permite fijar la región.

ADR-0021 se justifica por ADPA §7.1 (sala nueva); no invoca §7.4.

## Decisión
1. **Sala `inferencia` y frontera con `agente`.**
   - `inferencia_service.py` es dueña de: `MODELOS_PERMITIDOS` y el mapa región→ubicación; la tabla de precios y el costo por `usage_metadata`; el tope diario compartido por `agente` y ARM; la traducción al formato de Gemini; el timeout por llamada; la falla cerrada; `estado()` (disponible, motivo neutro, región y ubicación) e `inyectar_cliente_de_prueba()`. Su configuración vive en `config_inferencia.yaml`; ningún modelo ni precio queda en `config_agente.yaml` ni en `cliente_modelo_internal.py`.
   - La compuerta devuelve tipos propios, definidos en `features/inferencia/tipos.py`: texto, llamadas a herramientas, uso y un `contexto_turno` opaco y serializable (dict o bytes) que `agente` guarda y devuelve sin inspeccionarlo. Ningún tipo de `google-genai` sale de la sala (ADPA §3); `import google.genai` solo aparece en `features/inferencia/`.
   - `agente` se queda con el presupuesto del turno (pasa el plazo restante a la compuerta), el bucle neutro (`LlamadaHerramienta`, `ResultadoHerramienta`), la memoria y la decisión de cortesía o handoff. `ClienteModelo` queda como adaptador del turno; su `ThreadPoolExecutor`, que no corta la llamada, desaparece.
   - `app_core/contenedor.py` construye `InferenciaService` y lo inyecta en `AgenteService` y en el servicio del ARM, como hoy inyecta `seguridad` (ADPA §3). Ni `agente` ni `arm_jarvis` instancian ni configuran `inferencia`.
   - Los prompts y esquemas de extracción del ARM siguen siendo del ARM: `inferencia` solo transporta.
   - `inferencia` no persiste nada: trazas y costo van por la compuerta de `observabilidad`, y la cuota diaria se lee desde allí. Entra en `SCHEMAS_POR_SALA` sin schema (ADR-0023); tablas propias requerirían ADR (§7.3).
2. **Proveedor único: Gemini en Vertex AI. Se elimina Claude.** No hay respaldo automático a otro proveedor en tiempo de ejecución. Cambiar de proveedor es un cambio explícito de configuración y despliegue.
3. **Autenticación ADC** con la cuenta de servicio de Cloud Run (`roles/aiplatform.user`) y `google-genai==2.34.0` en modo `vertexai=True`, con import perezoso; la versión se confirma en PyPI y queda fijada en `pyproject.toml` con su hash en el lock. Sin API key. `GOOGLE_API_KEY` y `GEMINI_API_KEY` no deben existir en el entorno, y se comprueba al arrancar.
4. **Configuración sin valores por defecto:** `GOOGLE_CLOUD_PROJECT` y `VERTEX_LOCATION=us`. Si falta alguna, la región no está en el mapa o el modelo no está en la lista blanca, no se genera respuesta. Cloud Run, Cloud SQL y Artifact Registry siguen en `us-central1`; solo Vertex va a `us`.
5. **Modelos:** `gemini-3.8-flash` (principal) y `gemini-3.5-flash-lite` (económico). Ambos quedan fijados: la prueba de humo real del 2026-11-24 (Antigravity, endpoint `aiplatform.us.rep.googleapis.com`, `locations/us`) devolvió HTTP 200 con `modelVersion` `gemini-3.8-flash` y `gemini-3.5-flash-lite`. En la misma prueba, `gemini-2.0-flash` y `gemini-1.5-flash` devolvieron 404 y no se usan. El propietario confirma que todo el procesamiento queda dentro de EE. UU. (multirregión `us`, nunca `global`), base para la configuración LOPDP.
6. **Tiempo:** presupuesto único de 45 s por turno (reemplaza los 30 s de RF-AG-05(a) y de `config_agente.yaml`, que se actualizan en el mismo cambio que la implementación), que incluye las iteraciones de herramientas, un reintento ante 5xx o 429 con backoff y jitter, y `HttpOptions.timeout` en milisegundos. 400, 403 y 404 no se reintentan.
7. **Bucle de herramientas** (la traducción es de `inferencia`; `agente` solo ve tipos neutros):
   - el `contexto_turno` opaco, que conserva `function_call` y `thought_signature`, se reinyecta intacto;
   - las `function_response` de una misma iteración van en un único turno `user`, en orden y con su id;
   - `parameters_json_schema`;
   - AFC desactivado;
   - `system_instruction`.
8. **Respuestas no utilizables** (bloqueo de safety, `MAX_TOKENS`, `MALFORMED_FUNCTION_CALL`, respuesta vacía): no se entrega texto parcial. El huésped recibe la cortesía. El bloqueo por safety solo deja traza y métrica, sin alerta.
9. **Costo:** `usage_metadata` (prompt, candidates y thoughts como salida), calculado en `inferencia`. El tope diario, único para `agente` y ARM, se aplica en `inferencia` antes de llamar y cuenta también el reintento.
10. **Si el modelo no está disponible:**
    - el huésped recibe una sola vez por conversación: «Gracias por escribirnos. Una persona de nuestro equipo va a continuar tu atención por este mismo chat en breve.»;
    - la conversación entra a la bandeja de handoff de su zona;
    - se emite una alerta deduplicada al administrador (`observabilidad.emitir_alerta`, con su plantilla de Meta; su aprobación externa tarda días y es requisito del paso 5 del Orden).
11. **PII:** sigue siendo dueña la sala `seguridad` (`tokenizar`/`rehidratar`), también para las salidas de herramientas. La sala `inferencia` solo hace una verificación defensiva, con el verificador de `seguridad` que `app_core` construye una vez y le inyecta.
12. **Transferencia internacional.** El propietario acepta el criterio de CTO Evydentia (plataforma LOPDP 360), documentado en ADR-0012: informar no basta. Se aplican cuatro medidas:
    - Aviso fijo antes de que el primer mensaje llegue al modelo, una vez por huésped. Dueña: la sala `seguridad` (`obtener_aviso_privacidad(pais, region)`, con texto, versión y hash). `app_core` obtiene país y región de `inferencia.estado()` y los pasa a `seguridad`, que no conoce a `inferencia` (ADPA §3; una prueba de estructura confirma que `seguridad` no importa `inferencia`). Indica responsable, finalidad, base, destinatario (Google como encargado), país y región leídos de `inferencia.estado()`, plazo, derechos y la alternativa humana. No califica la transferencia («adecuada», «conforme»).
    - Registro por conversación con versión y hash del aviso, fecha, canal y respuesta del huésped, en el schema `seguridad`, junto a `tiene_consentimiento` y `revocar_consentimiento`.
    - Base contractual (art. 7) y garantía del art. 57: contrato de encargo y Cloud Data Processing Addendum archivados.
    - Si el huésped rechaza o escribe «persona», todo su caso pasa a atención humana.

    Los comprobantes de pago en imagen no se envían al modelo. El tráfico real espera los pendientes legales de ADR-0012.

## Consecuencias
- Se retiran `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `clave_api` y los valores por defecto de `config_agente.yaml`, `.env.example`, `cloudrun.yaml` y `playwright.config.ts`.
- `cloudbuild.yaml` despliega con:
  - `--service-account=sa-cloud-run@…`;
  - `--update-env-vars` (nunca `--set-env-vars`);
  - `--no-cpu-throttling`;
  - `--execution-environment=gen2`.

  `aiplatform.googleapis.com` se habilita en la configuración inicial del proyecto.
- El panel muestra `estado_asistente {disponible, motivo, desde, derivadas}` en `/inicio` y `/admin/salud` (a cargo de UX/UI).
- Invariantes nuevos: `INV_MODELO_FALLA_CERRADA` e `INV_MODELO_EN_LISTA_BLANCA`. El árbitro de este último exige además que `google.genai` solo aparezca en `features/inferencia/` y que no queden `claude-*` ni `anthropic` en configuración ni código. Se amplía `INV_PII_FUERA_DEL_MODELO`.
- PRD:
  - RF-AG-05 pasa a hablar de «caída del modelo»;
  - se quita Claude de la tabla de proveedores;
  - nuevos RF-INF-01 a RF-INF-03;
  - fila de la sala en el catálogo.

## Árbitro
- Bloqueantes 1 a 7: cada uno con su prueba en rojo, en un commit anterior al del arreglo.
  - 1, 2 y 7 se prueban contra `agente` tal como está hoy (el 7 con la prueba de `INV_MODELO_EN_LISTA_BLANCA`).
  - 3 a 6 se escriben como contratos de la compuerta `inferencia` (con `inyectar_cliente_de_prueba`) sobre un esqueleto de `inferencia_service.py` que lanza `NotImplementedError`: fallan por aserción, no por `ImportError`, y sobreviven al arreglo sin reescribirse.
- El commit que crea `features/inferencia/` la agrega a `SCHEMAS_POR_SALA` y lleva `COBERTURA_BASE.json` y `test_cobertura_arnes` a 15 salas.
- `tests/inferencia/`: contratos de QA (a–i, fc, s, t, r, c, w, e) y el contrato del doble frente al conector real.
- Arnés en Exit 0 con veredicto APROBADO, y el piso de cobertura de `agente` no baja; `inferencia` ≥ 90 %.
- Humo real fuera del CI (`VERTEX_HUMO=1`), que corre el propietario con ADC. Por cada modelo debe dar:
  - texto con `finish_reason` STOP y tokens mayores que cero;
  - una ida y vuelta con una herramienta de solo lectura.

  La evidencia queda en `governance/artefactos/data/humo_vertex.json`, sin prompts ni respuestas.

## Orden
1. Este ADR.
2. Pruebas en rojo de los bloqueantes.
3. Corrección de los bloqueantes.
4. Sala `inferencia` y conector.
5. Migración de variables e infraestructura, y plantilla de alerta aprobada por Meta.
6. Humo real.
7. Tráfico real, solo después de aceptar ADR-0012.

## Enmienda 1 (2026-11-25): día de la cuota
Decisión del propietario: el día del tope diario es el de Google Cloud, cuyas cuotas diarias se reinician a medianoche, hora del Pacífico (`America/Los_Angeles`, con su horario de verano). En Ecuador el día cambia a las 03:00 desde el primer domingo de noviembre hasta el segundo domingo de marzo (PST, UTC−8), y a las 02:00 el resto del año (PDT, UTC−7). Los días del cambio de hora duran 23 y 25 horas; el tope es por día y no cambia.

- `dia_de_cuota()` en `features/observabilidad/cuota_internal.py` calcula el día. La alerta `costo_diario_excedido` usa el mismo día.
- Sustituye al día UTC del paso 4. El comentario de `202611250145_observabilidad_cuota_inferencia.sql` todavía dice «día UTC». No se corrige, porque una migración fusionada no se edita (ADR-0023); el formato de la columna `dia` no cambia.
- La base de zonas horarias es `tzdata`, en `dependencies` y en `requirements.lock` con hash, para Windows y para la imagen. Así no depende de que la imagen base traiga `zoneinfo`: si faltara, la app no arrancaría (r5).
- Árbitro: `tests/observabilidad/test_dia_cuota_pacifico.py`.

## Enmienda 2 (2026-11-25): espera del reintento
Propuesta del Arquitecto ADPA (decisión A4), aceptada por el propietario el 2026-11-25. Ajusta la Decisión 6: el reintento único ante 5xx o 429 se mantiene y el presupuesto de 45 s por turno no cambia. Cambia cuánto se espera antes de reintentar.

- **Base:** `espera_reintento_s` pasa de 0,2 s a 1,0 s, con jitter de 0,5× a 1,5× (de 0,5 s a 1,5 s). En Vertex, el 429 `RESOURCE_EXHAUSTED` suele ser transitorio (cuota compartida dinámica), y 0,2 s es demasiado poco para que la cuota se recupere.
- **`Retry-After`:** si el error del proveedor trae la cabecera `Retry-After` en segundos (entero o decimal, mayor o igual a 0), la espera es el mayor valor entre `Retry-After` y la base con jitter. Si la cabecera viene con fecha HTTP o es ilegible, se ignora y se usa la base.
- **Tope:** si la espera calculada supera `espera_maxima_s` (5,0 s), no se reintenta y se falla cerrado. Un huésped no espera más de 5 s por un reintento.
- **Solo si cabe:** se reintenta solo si, después de esperar, al turno le queda al menos `espera_reintento_s` para la segunda llamada. Si no, se falla cerrado sin esperar.
- **Falla cerrada:** `InferenciaNoDisponible("proveedor_no_disponible:<tipo>")`, la misma de hoy. La reserva de cuota de la primera llamada se conserva (Decisión 9).
- Los valores viven en `features/inferencia/config_inferencia.yaml`. 400, 403 y 404 siguen sin reintentarse.
- Árbitro: `tests/inferencia/test_reintento_429.py` (T-409).

## Enmienda 3 (2026-11-25): aviso del primer mensaje y derivación a una persona
Decisión del propietario del 2026-11-25, con la validación de CTO Evydentia. Concreta la Decisión 12 y la Decisión 10.

**Aviso del primer mensaje.** Lo envía el sistema antes de que el primer mensaje del huésped llegue al modelo, una vez por huésped. Este es el texto aprobado, en su variante informativa:

> Hola, gracias por escribirnos. Soy Andrés, el asistente virtual de Glamping Imbabura. Te respondo al momento sobre disponibilidad, precios, cómo llegar y tu reserva. Para hacerlo, tus mensajes se procesan con un servicio de inteligencia artificial en servidores ubicados en {{1}}. Quién es responsable de tus datos, cómo los cuidamos y cómo ejercer tus derechos: {{2}}. ¿En qué te puedo ayudar hoy? Si en algún momento prefieres a una persona de nuestro equipo, escribe PERSONA.

- **`{{1}}` es el país.** `app_core` lo lee de `inferencia.estado().pais`, que sale de `UBICACION_POR_REGION`. Si no hay país, no se envía el aviso, ningún mensaje llega al modelo y el caso pasa a una persona (falla cerrada).
- **`{{2}}` es el enlace de privacidad.** Viene de la configuración de `seguridad` y empieza por `https://`. Si falta o no empieza así, también se falla cerrado.
- **El dueño es la sala `seguridad`**, que da el texto, la versión y el hash. `seguridad` no importa `inferencia`: el país se lo pasa `app_core`. El texto reemplaza al aviso provisional, que citaba una ruta interna del repositorio.
- **Es un mensaje de sesión, no una plantilla de Meta.** El huésped escribe primero, así que el aviso sale dentro de la ventana de 24 h. Si algún día hiciera falta enviarlo fuera de la ventana, se necesitaría una plantilla aprobada.
- **Lo que delega en `{{2}}`.** El cuerpo no nombra al destinatario (Google, como encargado), ni el plazo, ni la base, ni los derechos en detalle. La página del enlace tiene que traer todo el contenido mínimo de la Decisión 12. Ni el aviso ni la página califican la transferencia como «adecuada», «conforme» ni «garantiza».
- **Interfaz purificada.** Ni el texto ni las variables ya sustituidas, salvo `{{2}}`, contienen nombres de proveedor ni marcadores internos.

**Derivación a una persona.**
- **Palabras clave:** PERSONA, persona, humano y agente, sin distinguir mayúsculas, tildes ni espacios. Cuentan solo si son **el mensaje completo** después de normalizarlo. Así «¿cuánto cuesta por persona?» no deriva. El caso pasa a una persona sin llamar al modelo.
- **Malentendidos y frustración:** si Andrés no entiende dos veces seguidas, o detecta frustración, ofrece él la salida: «¿Prefieres que te atienda una persona? Escribe PERSONA». Es una regla del prompt de cada propiedad, y su árbitro son evaluaciones, no pruebas unitarias.
- **Sin manipulación:** no se piden confirmaciones antes de derivar, no se exagera la espera de una persona y la salida no se manda a un menú ni al enlace.

**[DECISIÓN PENDIENTE]**
1. **Consentimiento.** Si hace falta consentimiento expreso lo decide el abogado del propietario. El texto de la variante con consentimiento está en `briefs\2026-11-25_textos_ux_vertex_lopdp.md`, junto con sus reglas: nada llega al modelo hasta que el huésped responda SÍ, cualquier otra respuesta repite la pregunta una vez y después deriva, y quien no acepta sigue atendido por una persona. No se implementa hasta que el abogado decida.
2. **Nombre jurídico del responsable,** para la página de `{{2}}`.
3. **Reglas de bots de Meta:** hay que verificarlas en su documentación antes de publicar.

**El tráfico real sigue bloqueado por el ADR-0012** mientras estos tres puntos y los pendientes legales del ADR-0012 sigan abiertos.

- **Fichas:**
  - T-422, `seguridad`: el aviso, con texto, versión y hash;
  - T-421, `agente`: las palabras clave y la regla del prompt;
  - T-509, pasillo: el lazo del huésped, que envía el aviso y la respuesta.
- Árbitro: `tests/seguridad/test_aviso_primer_mensaje.py`, `tests/agente/test_derivacion_persona.py` y `tests/app_core/test_lazo_huesped.py`.

## Enmienda 4 (Aceptada, 2026-11-25): el audio del huésped se transcribe con Gemini en Vertex

**Contexto.** La Decisión 12 dice que los datos que no son texto (los comprobantes de pago en imagen) no se envían al modelo, y `INV_PII_FUERA_DEL_MODELO` exige que la PII salga tokenizada. El propietario decidió el 2026-11-25 que los audios del huésped se transcriben a texto y se atienden como un mensaje normal, con el mismo Gemini de Vertex.

**Decisión.**
1. **Excepción acotada.** El audio del huésped es el único dato no textual que puede enviarse a Vertex, por el método `InferenciaService.transcribir` y solo para obtener su transcripción. Las imágenes, ubicaciones y documentos siguen sin enviarse.
2. **Excepción a `INV_PII_FUERA_DEL_MODELO`.** El audio no se puede tokenizar antes de enviarlo. La transcripción sí se tokeniza (compuerta `seguridad`) antes de llegar al agente; el agente nunca ve el texto sin tokenizar.
3. **Se procesa y se descarta.** Ni la sala `inferencia` ni el canal conservan el audio después de la transcripción: la sala no lo guarda en ningún atributo, log, traza ni excepción, y el canal elimina el medio al terminar (T-426).
4. **Límites.** Solo los tipos MIME de `audio.mimes_permitidos` y hasta `audio.max_bytes` (2 MiB al inicio). Un audio fuera de esos límites no se envía; el huésped recibe el texto que le pide que cuente un poco más de lo que necesita (T-509, R9).
5. **Región y tope.** Misma región `us` y mismo tope diario compartido (Decisión 9). Un fallo de la transcripción se trata como un fallo del modelo: el huésped recibe esa misma petición.
6. **Tráfico real bloqueado.** Aceptar la enmienda autoriza construir y sellar el código, no el tráfico real con audio. Este queda apagado (`AUDIO_TRANSCRIPCION=0`) mientras la [DECISIÓN PENDIENTE] siguiente siga abierta.
7. **Sin límite de audios seguidos.** Con el audio encendido, cada audio se atiende como un mensaje normal, sin límite de audios seguidos (aclaración del propietario del 2026-11-25).
8. **Los bytes no llegan al agente.** El agente recibe solo el texto transcrito y tokenizado, porque la voz no se puede tokenizar.

**[DECISIÓN PENDIENTE] para el abogado del propietario.** ¿El aviso informativo del primer mensaje basta para que el huésped sepa que su voz se procesa con un servicio de IA en {{1}}, o la voz exige un consentimiento aparte? Mientras no responda, el tráfico real con audio sigue bloqueado, igual que el del ADR-0012 y la Enmienda 3.

**Consecuencias.** T-425 (`inferencia`), T-426 (`canal_whatsapp`, entrega y elimina los bytes) y T-427 (pasillo, el lazo transcribe y tokeniza). El aviso (T-422) debe mencionar la voz cuando el abogado responda.

## Enmienda 5 (Aceptada, 2026-12-02): la voz se rige por la LOPDP, sin dictamen previo

Decisión del propietario, en palabras transcritas por el CTO G.I. [2f03a9] el 2026-12-02: «Sí, aplicar la LOPDP», sin dictamen de abogado. Cierra la [DECISIÓN PENDIENTE] de la Enmienda 4 y levanta su punto 6 cuando se cumplan estas condiciones:

1. El aviso de privacidad informa que el audio se transcribe (T-476, con texto aprobado por el propietario).
2. El audio se borra en un máximo de 24 horas (T-426, T-446 y T-443).
3. La voz nunca se usa para identificar a nadie: no hay tratamiento biométrico (T-425 y T-427).

`AUDIO_TRANSCRIPCION` sigue en `0` hasta que T-425, T-426, T-427, T-443, T-446, T-469 y T-476 estén selladas y desplegadas. Esta enmienda resuelve solo la voz: no cambia los pendientes del ADR-0012.

## Enmienda 6 (Aceptada, 2026-12-02): Vertex en la región `us` también para embeddings

Decisión del propietario, en palabras transcritas por el CTO G.I. [2f03a9] el 2026-12-02: «google vertex aprobado». Autoriza enviar a Vertex, en la región `us`, el corpus del negocio y la consulta ya tokenizada para convertirlos en vectores (ADR-0024). Rigen las mismas reglas de la sala `inferencia`: ADC, lista blanca, tope diario y falla cerrada. No cambia los pendientes del ADR-0012.

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
