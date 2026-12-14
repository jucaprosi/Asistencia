# ADR-0030 — Índice de decisiones con estado y evidencia, y decisiones menores en el mismo índice
`¤adr-glamping`

| Campo | Valor |
| :--- | :--- |
| Estado | **Aceptado** (2026-12-13) |
| Fecha | 2026-12-13 |
| Decisores | Propietario (aceptado el 2026-12-13; lo comunicó el Tech Lead Asistencia [f10d3a]); redacción del Arquitecto ADPA Asistencia [9fe523] a pedido del CTO Asistencia [b25725] |
| Fuente | Dictamen del CTO del 2026-12-13, punto 3 (`briefs/2026-12-13_CTO_dictamen_metodologia_Evydentia.md`); brief del TL `2026-12-13_CTO_metodologia_desde_Evydentia.md`, propuesta 3 |
| Bloquea | — (aceptado: ya se puede abrir la ficha del árbitro `tests/test_decisiones.py` y hacer la carga inicial de las D-NNN) |

## Contexto

El índice de `docs/adr/README.md` tiene hoy cinco columnas: ADR, Título, Estado, Rastro y Bloquea. Medido sobre `origin/main 951e9c3`:

- **El estado es texto libre.** Conviven «Aceptado», «**Aceptado** (2026-11-04)», «Aceptado en lo funcional, con puntos abiertos», «Aceptado (reevaluable)» y «**Propuesto** `[DECISIÓN PENDIENTE]`». Ninguna prueba lee la columna, así que nadie detecta que un ADR diga «Aceptado» en su cabecera y «Propuesto» en el índice, o al revés.
- **No hay evidencia.** Una decisión aceptada no dice dónde se cumple: ni el sha que la implementó ni el archivo que la hace valer.
- **Las decisiones menores están repartidas.** Las decisiones de producto y de método que no merecen un ADR (por ejemplo, el marcador neutro `[DATO_BORRADO]` de T-562, la frase de error del ARM de T-507 o los plazos que fijó el CTO en sus compuertas) viven en las especificaciones de `docs/spec/tareas/`, en los partes de relevo y en las memorias de cada rol. Para encontrarlas hay que saber dónde buscar, y las memorias no están en el repositorio.
- **Evydentia** lleva un `docs/DECISIONES.md` con número, tema, decisión, estado y evidencia, pero sin árbitro. Lo útil es la evidencia y que una máquina la compruebe, no un archivo más.

El CTO descartó crear `docs/DECISIONES.md`: duplicaría este índice y la sección 5 de `docs/PROJECT_CONTEXT.md`, y sería un tercer sitio que se desincroniza.

## Opciones consideradas

1. **Ampliar el índice que ya existe (recomendada).** Dos columnas nuevas en la tabla de ADR y una segunda tabla, «Decisiones menores», en el mismo `docs/adr/README.md`. Un solo sitio y un solo árbitro.
2. **`docs/DECISIONES.md` aparte, como Evydentia.** Descartada por el CTO: duplica el índice y abre otro punto de desincronización.
3. **No cambiar nada.** Las decisiones menores siguen fuera del repositorio y el estado del índice sigue sin comprobarse.

## Decisión

### 1. Tabla de ADR: estado normalizado y evidencia

La tabla pasa a tener estas columnas, en este orden:

| ADR | Título | Estado | Fecha | Evidencia | Rastro | Bloquea |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |

- **Estado:** un valor de una lista cerrada: `Propuesto`, `Aceptado`, `Aceptado en parte`, `Reemplazado por ADR-NNNN` o `Rechazado`. Los matices de hoy («en lo funcional», «reevaluable», «pendientes legales») pasan a la columna Bloquea o al propio ADR, que es donde se explican.
- **Fecha:** `AAAA-MM-DD` del último cambio de estado; vacía (`—`) en un Propuesto.
- **Evidencia:** dónde se cumple la decisión. Un sha de 7 a 40 caracteres hexadecimales que esté en la historia de `main`, una ruta de archivo del repositorio, o ambos separados por ` · `. Un `Propuesto` o un `Rechazado` lleva `—`.

### 2. Tabla nueva: decisiones menores

Debajo del índice de ADR, una tabla para las decisiones que no merecen un ADR pero que hay que poder encontrar:

| D | Decisión | Estado | Fecha | Quién | Evidencia | Sustituye a |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| D-001 | <decisión en una frase> | Vigente | 2026-11-25 | CTO | `docs/spec/tareas/T-562.md` | — |

- **D:** `D-NNN`, correlativo y sin reutilizar.
- **Estado:** `Vigente` o `Sustituida por D-NNN` (o por `ADR-NNNN`, si la decisión creció).
- **Quién:** el rol que decidió (propietario, CTO, Arquitecto). Las de negocio y las legales siguen siendo del propietario.
- **Evidencia:** igual que en la tabla de ADR. Una decisión vigente siempre tiene evidencia: si todavía no se implementó, apunta a la especificación que la fija.
- **Qué entra:** una decisión que cambia conducta, contrato o método y que hoy solo está en una spec, un parte o una memoria. Lo que ya está en un ADR no se repite.
- **Carga inicial:** la hace el Arquitecto en un commit de gobernanza, a partir de las especificaciones de `docs/spec/tareas/` y de los partes en `compartido\asistencia`. Las memorias de rol solo cuentan si la decisión se puede citar en un documento del repositorio o de la carpeta compartida.

### 3. Árbitro: `tests/test_decisiones.py`

Con este ADR aceptado se abre una ficha de gobernanza, con id numérico `T-<n>`, para QA. La prueba lee las dos tablas de `docs/adr/README.md` y falla si:

- **V1.** Una fila de ADR no tiene su archivo `docs/adr/ADR-NNNN-*.md`, o un archivo `ADR-NNNN-*.md` no tiene fila.
- **V2.** El estado de la fila no está en la lista cerrada, o no coincide con el campo «Estado» de la cabecera del ADR (sin contar negritas ni la marca `[DECISIÓN PENDIENTE]`).
- **V3.** Un `Aceptado`, `Aceptado en parte` o `Vigente` no tiene evidencia, o la evidencia no resuelve: el sha no está en la historia (`git cat-file -e <sha>^{commit}`) o la ruta no existe.
- **V4.** Un `Reemplazado por` o un `Sustituida por` apunta a un ADR o a una D que no existe, o a sí mismo.
- **V5.** Un `D-NNN` se repite.

Cada regla trae su mutante muerto (R5). La ficha migra la tabla actual a las columnas nuevas en el mismo commit que el rojo pasa a verde; mientras tanto, el índice actual sigue vigente.

## Consecuencias

- **Positivas:** un solo sitio para buscar decisiones; el estado de un ADR deja de poder contradecir a su cabecera; cada decisión aceptada dice dónde se cumple.
- **Coste:** cada cambio de estado de un ADR toca también el índice, y cada decisión menor nueva añade una fila. Lo hace el commit de gobernanza que ya edita el índice (R3 del dictamen de ortogonalidad).
- **Riesgo:** que la tabla de decisiones menores crezca con cosas triviales. El criterio «qué entra» lo acota y lo aplica el Arquitecto.
- **Sin efecto en las salas:** no toca código de `features/` ni `app_core/`.

## Criterios de verificación (árbitro)

- `tests/test_decisiones.py` en verde sobre el `docs/adr/README.md` migrado, con un mutante muerto por cada regla V1–V5.
- Hasta que se acepte este ADR, ninguna ficha reclama `tests/test_decisiones.py` ni cambia las columnas del índice.

`¤adr-glamping/`

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
