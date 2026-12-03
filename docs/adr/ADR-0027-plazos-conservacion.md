# ADR-0027 — Plazos de conservación de mensajes, datos de contacto y reservas
`¤seguridad-canal`

| Campo | Valor |
| :--- | :--- |
| Estado | **Aceptado** (2026-12-03): opción 1 |
| Fecha | 2026-12-03 |
| Decisores | Propietario (decisiones transcritas por el CTO G.I.); redacción del Arquitecto ADPA G.I. |
| Fuente | LOPDP arts. 10 i y 12; ADR-0025 |
| Bloquea | Publicar la página de privacidad (T-495) hasta desplegar las fichas de purga |

## Contexto
El punto 9 del aviso no decía el plazo de los mensajes de texto, los datos de contacto ni los de la reserva. Medido sobre `origin/main e85bcf8`: `retencion_internal.py` declara `conversaciones: 365` pero `purgar` no borra conversaciones ni mensajes; la bóveda se purga a los 730 días sin actividad; las reservas no tienen purga.

## Opciones consideradas
1. Plazo fijo de 12 meses (elegida).
2. Informar una revisión periódica con responsable.
3. No decir nada: el aviso queda incompleto frente al art. 12.

## Decisión
Todo dato que la ley tributaria obligue a conservar sigue el plazo de esa ley. El resto (mensajes de texto, datos de contacto y datos de la reserva, incluida la bóveda, que baja de 730 a 365 días) se borra 365 días después de la salida cuando la reserva se hizo por este chat y, en los demás casos, 365 días después del último mensaje.

Frases aprobadas para el punto 9, literales:

> «Mensajes, datos de contacto y datos de tu reserva que la ley tributaria no exija conservar: 12 meses después de tu salida si reservaste por este chat; en los demás casos, 12 meses después de tu último mensaje.»

> «Los datos que exige la ley tributaria, como los de facturación, el plazo que ella fije, aunque sea mayor.»

## Consecuencias
- Fichas de purga: T-518 a T-522.
- Antes de implementarlas, el contador confirma qué campos exige conservar la ley tributaria y por cuánto tiempo. No está verificado.
- La página de privacidad no se publica hasta que las fichas de purga estén desplegadas.
- `dominio.yaml` (`boveda_sin_actividad`) cambia de 730 a 365 junto con T-518, no antes: hoy declara lo que el código hace.

## Criterios de verificación (árbitro)
Las pruebas que nombran T-518 a T-522.

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
