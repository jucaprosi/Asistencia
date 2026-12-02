# ADR-0025 — Almacén persistente de medios

`¤canal-whatsapp`

| Campo | Valor |
| :--- | :--- |
| Estado | **Aceptado** |
| Fecha | 2026-12-02 |
| Decisores | Propietario |
| Fuente | Auditoría del CTO, hueco B3 |
| Desbloquea | T-446 |

## Aprobación

Palabras del propietario, transcritas por el CTO G.I. [2f03a9] el 2026-12-02: «Apruebo los plazos, pídele al Arquitecto que actualice ADR-0025». Según la misma transcripción, el propietario indicó que no hace falta dictamen de abogado y que se aplica lo que dice la LOPDP.

## Contexto

Los bytes de los medios entrantes se guardan en un diccionario del proceso (`features/canal_whatsapp/medios_internal.py`): se pierden en cada reinicio y no se comparten entre instancias de Cloud Run. El PRD (RF-GW-05, RNF-15) pide almacenamiento de objetos.

## Base legal

Ley Orgánica de Protección de Datos Personales; texto verificado por el CTO en una copia publicada por la ESPE (ediciones legales).

- **Art. 10 i), conservación:** los datos se conservan un tiempo no mayor al necesario para la finalidad, y el responsable establece plazos de supresión o de revisión periódica. La ley no fija un plazo numérico general.
- **Art. 12:** se informa al titular del tiempo de conservación.
- **Art. 15:** eliminación a pedido del titular en un plazo de 15 días, definitiva y gratuita.

## Opciones consideradas

1. Cloud Storage con regla de ciclo de vida.
2. PostgreSQL (`bytea`).
3. No persistir los medios.

## Decisión

**Opción 1: Cloud Storage con regla de ciclo de vida**, con estos plazos:

| Medio | Plazo |
| :--- | :--- |
| Audios | Se borran al transcribirse, con un máximo de 24 horas por si hay que reintentar |
| Fotos y documentos en general | 30 días después del check-out, o 30 días después del último mensaje si no hubo reserva |
| Comprobantes de pago | 30 días después del check-out |
| Cualquiera, a pedido del titular | Borrado inmediato por función, con el máximo legal de 15 días |

**Supuesto escrito:** los comprobantes de pago que llegan por el canal no son respaldo contable; el registro oficial está en el PMS y en la contabilidad. Si ese supuesto deja de ser cierto, este plazo se revisa con un ADR nuevo.

## Consecuencias

- T-446 se desbloquea. Debe probar que el medio sobrevive a una instancia nueva, que vence con cada plazo y que se borra a pedido.
- La retención programada (`purgar_retencion`, T-443) cubre `canal.medios`: T-446 entrega la operación en la sala y T-469 la conecta desde el pasillo.
- La regla de ciclo de vida del almacén es la red de seguridad de los audios (1 día). Los demás plazos dependen de una fecha que solo conoce la aplicación y los aplica la purga.
- Los plazos van al aviso de privacidad (art. 12) y al registro de actividades de tratamiento. Es trabajo pendiente: este ADR no modifica esos textos.
- Hoy no existe un enlace entre el remitente de WhatsApp y su reserva. Hasta que exista, la purga programada aplica el plazo de los audios y el borrado a pedido; los plazos de 30 días de fotos, documentos y comprobantes no se aplican en producción.
- No se añade una dependencia: la sala usa la API de Cloud Storage con las credenciales de la cuenta de servicio.

## Criterios de verificación (árbitro)

`tests/canal_whatsapp/test_almacen_medios.py` (T-446): el medio sobrevive a una instancia nueva, vence con cada plazo y se borra a pedido. `tests/app_core/test_purga_medios.py` (T-469): la tarea programada alcanza el almacén y la regla de ciclo de vida está declarada.

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
