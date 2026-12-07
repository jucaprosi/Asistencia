# ADR-0029 — Extracción de ventas del ARM con inferencia: perfil y qué hacer sin inferencia configurada
`¤arm-jarvis` `¤inferencia`

| Campo | Valor |
| :--- | :--- |
| Estado | **Propuesto** `[DECISIÓN PENDIENTE]` |
| Fecha | 2026-12-07 |
| Decisores | Propietario (pendiente); redacción del Arquitecto G.I [8d5159] a pedido del CTO Glamping [b9533f] |
| Fuente | T-507 (decisiones abiertas A y B); ADR-0021; T-430; `features/inferencia/config_inferencia.yaml` |
| Bloquea | Nada de la tanda K: T-507 implementa la recomendación de forma provisional y cambiarla es barato (ver «Si se elige la otra») |

## Contexto

Con T-507, el ARM «Jarvis» deja de leer las ventas que mandan los vendedores por WhatsApp con reglas fijas y pasa a leerlas con el modelo, a través de la sala `inferencia` (ADR-0021). Dos cosas quedan para el propietario:

- **A.** Qué modelo usa esa lectura: el `principal` (más capaz y más caro) o el `economico`.
- **B.** Qué hace el ARM cuando la inferencia **no está configurada** (sin proyecto de Google Cloud o sin tope diario): leer con las reglas de antes, o no registrar nada y avisar.

Lo que no se decide aquí, porque ya está fijado en T-507: si la inferencia **falla** estando configurada (cuota agotada, proveedor caído, respuesta mal formada), el ARM falla cerrado. No inventa ventas, no vuelve a las reglas y le contesta al vendedor «No pude procesar tu mensaje en este momento. Vuelve a enviarlo en unos minutos.».

Datos medidos en el repositorio:

- Precios por millón de tokens (`config_inferencia.yaml`, tarifa desde 2027-01-01): `principal` 1,50 USD de entrada y 7,50 de salida; `economico` 0,30 y 2,50.
- **Estimación** para un mensaje de venta típico, con unos 800 tokens de entrada (instrucción, esquema y mensaje) y 150 de salida. Es una cifra **a medir**, no medida:
  - `principal`: unos 0,0023 USD por mensaje, unos **2,30 USD por cada 1.000 mensajes**;
  - `economico`: unos 0,0006 USD por mensaje, unos **0,60 USD por cada 1.000 mensajes**.
- No hay medición de precisión de ninguno de los dos perfiles con ventas reales. Existe el conjunto de evaluación `evals/ventas.jsonl` (65 casos) para medirla.
- T-430 hace que **producción no arranque sin la inferencia bien configurada**. La pregunta B solo afecta, por tanto, a desarrollo, pruebas y beta, o a un fallo de configuración que T-430 ya detiene al arrancar.

## Opciones consideradas

### A. Perfil de la extracción

1. **`economico`** (recomendada).
   - Negocio: cuesta unas cuatro veces menos por mensaje.
   - Riesgo: puede leer peor los mensajes difíciles (varias ventas en uno, montos escritos en palabras, productos con nombres parecidos). El daño está acotado, porque T-507 solo acepta productos del catálogo (R6) y montos válidos (R7). Si el modelo duda, el ARM pregunta al vendedor; no registra una venta inventada.
2. **`principal`**.
   - Negocio: lee mejor los casos difíciles.
   - Coste: unas cuatro veces más por mensaje, y consume antes el tope diario de gasto de la inferencia, que comparten el agente de huéspedes y el ARM.

### B. Inferencia no configurada

1. **Leer con las reglas de antes** (recomendada; es la recomendación del CTO).
   - Negocio: las ventas se siguen registrando. Las reglas pueden fallar en casos raros: entienden peor los mensajes poco habituales y entonces preguntan al vendedor lo que falta.
   - Riesgo: en producción no ocurre, porque T-430 impide arrancar sin la inferencia configurada. Solo cambia cómo se comportan desarrollo, pruebas y beta.
2. **No registrar nada y avisar**: el vendedor recibe el mismo aviso de falla y debe reenviar el mensaje.
   - Negocio: nunca se registra una venta leída por reglas.
   - Coste: en desarrollo, pruebas y beta, sin Google Cloud, el ARM no registra ninguna venta.
   - Código: 17 pruebas existentes construyen el sistema sin Google Cloud y esperan una venta por reglas (2 en `tests/app_core/test_vendedores_app.py` y 15 en `tests/integracion/test_fase6.py`), así que habría que reescribirlas.

## Decisión

Pendiente del propietario. Propuesta:

- **A: `economico`**, con la condición de medir la precisión con `evals/ventas.jsonl` antes del tráfico real. Si un perfil falla claramente más que el otro, se cambia.
- **B: leer con las reglas** (opción 1).

T-507 ya implementa las dos recomendaciones de forma provisional.

## Consecuencias

### Si se elige la otra

- **A, `principal`:** se cambia una línea de configuración, `extraccion.perfil` en `features/arm_jarvis/config_arm_jarvis.yaml`. Ninguna prueba fija el valor. Conviene revisar el tope diario de gasto, porque cada mensaje reserva más.
- **B, no registrar y avisar:** una ficha nueva del ARM y del pasillo.
  - Cambia R13 de T-507: con la inferencia no disponible también se falla cerrado.
  - Se reescribe A15 de T-507.
  - Se adaptan las 17 pruebas citadas para construir con un doble de inferencia disponible.
  - Cabe en una ficha de una tanda; no cambia nada en producción.

### Con la propuesta

Ningún cambio de código. Queda pendiente la medición de precisión de A antes del tráfico real.

## Criterios de verificación (árbitro)

- **A.** La prueba de T-507 lee el perfil de la configuración, y `config_arm_jarvis.yaml` lleva el valor decidido. Antes del tráfico real se adjunta un informe de `evals/ventas.jsonl` con el perfil elegido.
- **B.** A15 de T-507 (`test_r13_inferencia_no_disponible_por_configuracion_usa_las_reglas`) fija la opción 1. Si se elige la 2, la ficha nueva la sustituye por una prueba de falla cerrada.
- En los dos casos, la línea `[DECISIÓN PENDIENTE]` de T-507 pasa a citar este ADR con su estado.

`¤adr-glamping/`

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
