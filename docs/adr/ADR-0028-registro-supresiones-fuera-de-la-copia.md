# ADR-0028 — Registro de supresiones fuera de la copia de seguridad
`¤seguridad-canal` `¤infra-hibrida`

| Campo | Valor |
| :--- | :--- |
| Estado | **Aceptado** (opción 2, diario en Cloud Storage) |
| Fecha | 2026-12-06 (propuesto); 2026-12-07 (aceptado) |
| Decisores | Propietario (aceptó la opción 2 el 2026-12-07, comunicado por el CTO Glamping [b9533f]); redacción del Arquitecto G.I [8d5159] |
| Fuente | LOPDP (derecho de supresión y deber de seguridad, aplicada directamente, sin dictamen); ADR-0025; ADR-0027; T-492 R3 |
| Bloquea | El procedimiento de restauración de T-492 R3 y el uso de cualquier copia restaurada con datos reales |

## Contexto

T-492 R3 dice que, tras restaurar una copia, se vuelven a aplicar los borrados hechos después de la fecha de la copia antes de atender. Medido sobre `origin/main 24611b0`:

- **La supresión a pedido es un `DELETE` dentro de la base respaldada.** `SeguridadService.ejecutar_criptoborrado` borra las filas de `seguridad.boveda_tokens` del titular (`titulares_internal.py:135`). La copia (`backup.sh`, `pg_dump`) y la recuperación a un punto de Cloud SQL contienen esas filas: una restauración las devuelve.
- **La lista de lo que hay que volver a borrar también vuelve atrás.** `seguridad.solicitudes_titular` y `seguridad.audit_log` viven en la misma base. Después de restaurar, no queda constancia de las supresiones atendidas entre la fecha de la copia y la restauración. Un dato que el titular pidió borrar reaparece y nadie lo sabe.
- **Las purgas por plazo no necesitan registro.** Las purgas de ADR-0025 y ADR-0027 (T-518 a T-522) se deciden por fecha: volver a correrlas con la fecha de hoy, antes de atender, borra lo mismo otra vez.
- Las copias y los registros de transacciones duran 7 días (T-492). Una supresión solo hace falta recordarla mientras exista una copia anterior a ella.

## Opciones consideradas

1. **Registro aparte en Cloud Logging**: un evento `SUPRESION_TITULAR` con `titular_hash`, la fecha y el alcance, en un depósito de registros propio con retención fijada.
   - A favor: no hay que crear almacenamiento nuevo, y el registro ya es de solo escritura.
   - En contra: el depósito por defecto guarda 30 días y hay que crear uno dedicado. Releerlo durante una restauración exige la API de consultas de Logging y permisos de lectura de registros, y la sala `seguridad` pasaría a depender de un formato de registro para una regla de negocio.
2. **Diario de supresiones en Cloud Storage** (recomendada): un objeto por supresión, inmutable, en un bucket aparte de la base y de las copias, con retención bloqueada.
   - Cada objeto lleva solo `titular_hash` (seudónimo con clave, T-462 y T-493), la fecha UTC, el alcance (las salas borradas) y el identificador seudónimo de la solicitud. Nunca un dato en claro.
   - A favor: la restauración de la base no lo toca; se lee con una lista por prefijo de fecha; usa la misma API y la misma cuenta de servicio que el almacén de medios de ADR-0025, sin dependencia nueva; la regla de ciclo de vida lo borra solo.
   - En contra: un bucket más que crear (brief a Antigravity).
3. **Clave por titular fuera de la base** (criptoborrado real con una clave por titular en Cloud KMS o Secret Manager): borrar la clave deja ilegible la bóveda del titular también dentro de las copias.
   - A favor: es lo más fuerte.
   - En contra: cambia el cifrado de la bóveda (hoy usa una clave de proceso), cuesta una clave por titular y es una migración de datos. Se descarta como primer paso; se puede retomar en un ADR propio.
4. **Dejarlo en la base** (`solicitudes_titular` y `audit_log`): descartada, porque vuelve atrás con la restauración, que es justo el problema.

## Decisión

**Opción 2**, aceptada por el propietario el 2026-12-07.
- Cada supresión a pedido que atienda la sala `seguridad` escribe su entrada en el diario **antes** de confirmar el borrado al titular. Si el diario no se puede escribir, la supresión no se da por atendida (falla cerrada).
- El procedimiento de restauración, antes de atender:
  1. lee el diario desde la fecha de la copia;
  2. vuelve a aplicar cada supresión;
  3. corre las purgas por plazo con la fecha de hoy;
  4. registra el resultado.
- El diario guarda cada entrada **30 días**, más que la copia más antigua (7 días) con margen. Después la borra la regla de ciclo de vida. Conservar el seudónimo durante ese tiempo es necesario para cumplir la supresión.
- **Límite conocido:** si la clave de `titular_hash` rota (T-493), el diario anterior a la rotación tiene que recalcularse con el mismo procedimiento que la bóveda.

## Consecuencias

- **Fichas que lo implementan:** T-541 (`seguridad`) y T-542 (`infraestructura`), dadas de alta el 2026-12-07:
  - una de `seguridad`: el diario en `ejecutar_criptoborrado`, con su propio adaptador de Cloud Storage dentro de la sala (DPD sobre DRY: no usa el de `canal_whatsapp`), y `reaplicar_supresiones(desde)` en la compuerta;
  - una de `infraestructura`: el bucket con retención bloqueada en los manifiestos, y en `infra/backups/README.md` el procedimiento de restauración de cuatro pasos. Se coordina con T-492 R3 y T-500.

  Los recursos en la nube los crea Antigravity por brief del CTO.
- **T-492 R3 depende de esta decisión y de T-541 y T-542.** Hasta que las dos estén selladas, R3 queda como regla sin forma automática de cumplirla: **ninguna copia restaurada se usa con datos reales.**
- Sin dependencia nueva. **Precisión del 2026-12-07:** el «almacén de medios de ADR-0025» que cita la opción 2 no tiene hoy cliente real de Cloud Storage (`medios_internal.py` solo arma referencias); T-541 habla con la API JSON de Cloud Storage con `httpx`, que ya es dependencia, y toma la credencial del servidor de metadatos de Cloud Run. No hace falta abogado: se aplica la LOPDP directamente.
