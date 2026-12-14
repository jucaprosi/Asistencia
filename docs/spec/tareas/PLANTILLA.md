# Plantilla de especificación de ficha (puerta P0 y R1–R5)
`¤spec-glamping`

Esta plantilla define la forma de `docs/spec/tareas/<id>.md`, la especificación previa del playbook SDD (aceptado por el propietario el 2026-11-25). Se copia como `docs/spec/tareas/T-<n>.md`, con el id numérico exacto de la ficha, y se rellena antes de escribir código.

Orden fijo: primero **P0**, que mira lo que ya existe; después las seis secciones del playbook (Datos, API, Reglas, Interfaz, Aceptación y Trazabilidad), con la ficha y sus reglas R1–R5 en Datos. P0 va primero porque cambia la propiedad: una pieza que ya existe se reutiliza o se extiende, y un archivo que no hace falta no entra en `crea`.

## Cuándo es obligatoria P0

| Tipo de ficha | P0 |
| :--- | :--- |
| Unidad nueva (capacidad, sala o compuerta que no existía) | Obligatoria y completa. |
| Ficha que crea al menos un archivo en una sala (`crea` no vacío bajo `features/` o `tests/<sala>/`) | Obligatoria y completa. |
| Arreglo de una ficha (rojo que no pasa, fallo de CI, hallazgo de QA) | Exenta. |
| Enmienda de una especificación existente | Exenta. |

**Precedencia:** si una ficha de arreglo o de enmienda crea archivos en una sala, P0 es obligatoria. La exención solo cubre la que no crea archivos.

Una ficha exenta no omite el título: lo escribe con una línea que dice por qué, para que la exención se lea y se pueda comprobar.

```markdown
## P0

Exenta: arreglo de T-<n> (hallazgo <id> de QA).
```

Origen: dictamen del CTO del 2026-12-13 (`briefs/2026-12-13_CTO_dictamen_metodologia_Evydentia.md`, punto 4), sobre la puerta de implementación de Evydentia. Las tandas por capa no se copian: las cubre la ola ortogonal de `TASKS.md`. Entra en vigor cuando QA dé su visto bueno a esta plantilla.

## Plantilla

````markdown
# T-<n>: <título breve con el efecto observable>

> Borrador del Arquitecto ADPA, AAAA-MM-DD. Destino: `docs/spec/tareas/T-<n>.md`, por un PR de especificación antes del código.

## P0

Medido sobre `origin/main <sha>`.

### P0.1 Requisitos

Un requisito por fila. Cada uno sale de un documento o de una decisión que se pueda citar, y lleva el rastro `¤` que lo agrupa en `governance/artefactos/VPA_MAP.md` y en `scripts/generar_trazabilidad.py`.

| RQ | Requisito | Origen (archivo:línea o ADR) | Rastro |
| :--- | :--- | :--- | :--- |
| RQ-01 | <qué debe cumplirse, en una frase verificable> | `docs/PRD.md:<línea>` (RF-XXX-NN) | `¤<rastro>` |
| RQ-02 | | `docs/modulos/<sala>.md:<línea>` | `¤<rastro>` |

### P0.2 Inventario

Lo que ya existe y toca algún RQ: código, pruebas, configuración y documentos. Cada fila cita `archivo:línea` sobre el sha medido. Primero se busca por rastro y después por nombre, siempre contra ese sha: `git grep -n "¤<rastro>" <sha> -- <rutas>` (con un sha no sirve `--untracked`, que busca en el árbol de trabajo).

| Pieza | Dónde (archivo:línea) | Qué hace hoy | RQ |
| :--- | :--- | :--- | :--- |
| `<función o clase>` | `features/<sala>/<archivo>.py:<línea>` | | RQ-01 |

### P0.3 Matriz REUSE / EXTEND / CREATE

Cada RQ recibe una acción y cada pieza del inventario una clasificación.

- **Acción:** REUSE (se usa tal cual), EXTEND (se amplía sin cambiar lo que ya hace) o CREATE (no existe).
- **Clasificación de lo existente:** ACORDE (cumple el RQ), AJUSTE (lo cumple con un cambio acotado), CONTRADICE (hace lo contrario de lo que pide el RQ) o SOBRA (no lo pide ningún RQ y estorba).
- **CREATE exige la búsqueda sobre el sha medido:** la fila copia el comando y su resultado. Para buscar, `git grep -n "<patrón>" <sha> -- <rutas>`; para demostrar que un archivo no existe, `git ls-tree <sha> -- <ruta>` con salida vacía. Si sale algo, se dice por qué no sirve. Sin búsqueda no hay CREATE.

| RQ | Acción | Pieza | Clasificación | Prueba de la búsqueda o motivo |
| :--- | :--- | :--- | :--- | :--- |
| RQ-01 | REUSE | `features/<sala>/<archivo>.py:<línea>` | ACORDE | |
| RQ-02 | EXTEND | `features/<sala>/<archivo>.py:<línea>` | AJUSTE | <el cambio acotado> |
| RQ-03 | CREATE | `features/<sala>/<nuevo>.py` | — | `git grep -n "¤<rastro>" <sha> -- features` → vacío; `git ls-tree <sha> -- features/<sala>/<nuevo>.py` → vacío |

Una pieza CONTRADICE o SOBRA no se borra ni se reescribe en silencio: pasa a P0.4 o a P0.5.

### P0.4 Choques con decisiones

Cada RQ o pieza que choca con un ADR aceptado o con una norma ENFORCE de `CLAUDE.md`. Un choque con una decisión aceptada no se resuelve en la ficha: el RQ se ajusta a la decisión o se propone un ADR y la ficha espera.

| Choque | Decisión | Cómo se resuelve |
| :--- | :--- | :--- |
| RQ-02 pide <x> | ADR-NNNN (Aceptado) o ENFORCE <nombre> | Cerrado por ADR-NNNN: el RQ se ajusta a <y>. |

Si no hay ninguno: «Sin choques: revisados ADR-NNNN, ADR-MMMM y los ENFORCE de confinamiento, escritura e interfaz purificada.»

### P0.5 Preguntas abiertas

Cada pregunta trae su recomendación y se dirige al CTO, no al propietario. Una decisión de negocio que el CTO no pueda tomar la eleva él, y una `[DECISIÓN PENDIENTE]` del PRD se propone como ADR.

**Bloqueo:** no se escribe el rojo mientras siga sin respuesta del CTO una pregunta que cambie Reglas o Aceptación. Las que no las cambian no bloquean. La respuesta se anota en esta misma sección.

| Pregunta | Opciones | Recomendación | Para |
| :--- | :--- | :--- | :--- |
| ¿<duda>? | A: <…> · B: <…> | A, porque <motivo medido> | CTO |

Si no hay ninguna: «Sin preguntas abiertas.»

## Datos

Medido sobre `origin/main <sha>`:

- <hechos medidos, con archivo:línea; lo no medido se marca como supuesto>

**Ficha T-<n>**, con las reglas de ortogonalidad (dictamen del 2026-11-25):
- `sala`, `rol`, `ola`, `depende_de`, `consume`.
- **R1.** `propiedad`: archivos exactos, sin `*` ni `**` y sin terminar en `/`; `crea`: los que no existen todavía. Cada archivo de `crea` tiene su fila CREATE en P0.3, y cada fila CREATE que nombra un archivo nuevo está en `crea`. Una pieza nueva dentro de un archivo existente (una función, una clase) va en `propiedad`, no en `crea`.
- **R2.** `limites`: cada archivo ajeno que el cambio rompe, con su límite escrito («solo la constante X»).
- **R3.** La ficha no reclama `TASKS.md`, `docs/adr/README.md` ni `VPA_MAP.md`: esos cambios van en el commit de gobernanza.
- **R4.** `depende_de` apunta solo a olas estrictamente menores.
- **R5.** Cada regla trae su mutante muerto, que llama a la función real (ver Aceptación).

## API

<firmas nuevas o ampliadas; las de las compuertas existentes no cambian>

## Reglas

<reglas numeradas con ejemplos válidos e inválidos; cada una cita el RQ que cumple>

## Interfaz

<texto de cara a huésped, vendedor o equipo, o «No aplica.» con el motivo>

## Aceptación

| Caso | Dado/entonces | Prueba | Mutación |
| :--- | :--- | :--- | :--- |
| A1 | dado <x>, entonces <y> (RQ-01) | tests/<sala>/test_<n>.py::test_<caso> | m1: <cambio concreto que pone la prueba en rojo> |

## Trazabilidad

`¤<rastro>`: RQ-01 → A1; RQ-02 → A2.
````

## Cómo se revisa

- **Arquitecto:** escribe P0 y las seis secciones.
- **Tech Lead:** comprueba que `crea` coincide con las filas CREATE y que cada CREATE trae su búsqueda.
- **CTO:** contesta P0.5 y contrasta el inventario con el árbol por muestreo.
- **QA:** revisa esta plantilla antes de que entre en vigor. Hasta que exista un árbitro de forma (`scripts/verificar_especificaciones.py`, ficha G-2), la revisión es manual.
- **Compatibilidad con G-2:** `## P0` es un título de nivel 2 adicional; su regla E2 admite títulos extra y solo exige el orden de las seis secciones.

`¤spec-glamping/`

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
