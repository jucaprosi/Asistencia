# Procedimiento manual de borrado a pedido del titular
`¤privacidad-datos`

Ley Orgánica de Protección de Datos Personales, art. 15: la eliminación a pedido del titular se atiende en un máximo de 15 días, es definitiva y gratuita. Este procedimiento lo sigue el administrador. Es requisito antes de producción.

## 1. Recibir

1. Anota la fecha en que llegó el pedido: el plazo de 15 días corre desde ella.
2. Comprueba que quien pide es el titular: el pedido llega desde el mismo número de WhatsApp, o la persona responde desde él.
3. Registra el pedido en la sección «Borrado de datos» del panel. Mientras esa sección no exista, anótalo en el registro de pedidos que lleva el administrador, sin copiar más datos que el número y las fechas.

## 2. Qué se hace con cada lugar

| Lugar | Qué se hace | Por qué |
| :--- | :--- | :--- |
| Fotos, documentos, audios y comprobantes del canal | Borrar | No son respaldo contable (ADR-0025) |
| Mensajes y conversación del asistente | Borrar | Su finalidad es atender la conversación |
| Metadatos y eventos de WhatsApp | Borrar | Datos técnicos de entrega |
| Reservas terminadas o canceladas | Anonimizar: quitar nombre, remitente y descripción de incidencias; quedan fechas e importes | Los importes siguen sirviendo sin la identidad |
| Reservas vigentes o futuras | Borrar de inmediato todo lo demás; conservar solo nombre y contacto hasta 30 días después del check-out y entonces borrarlos o anonimizarlos | Imprescindibles para cumplir la reserva (D1) |
| Ventas y facturas | Conservar la identidad que exige la ley tributaria durante el plazo que confirme el contador; anonimizar el resto | D2. La bóveda borra lo no usado en 730 días: el plazo legal debe caber ahí. **El plazo está sin valor**: mientras falte, la identidad no se borra y la respuesta es de atención parcial. La aplicación no emite facturas: las de contabilidad se tratan fuera de ella |
| CRM, copia local y sistema externo | Borrar los datos de contacto y las notas, y anonimizar de forma irreversible las oportunidades. En el sistema externo lo hace el administrador a mano, en un máximo de 15 días contados desde la fecha del pedido | Misma razón que en las ventas; es el plazo que se dice al titular |
| PMS externo | Pedir el borrado o la anonimización en el propio sistema | Es una copia fuera de la aplicación; no está verificado qué guarda |
| Notas y etiquetas del equipo | Borrar | Texto libre sobre la persona |
| Bóveda de datos cifrados y ficha de huésped | Borrar al final | Sin la bóveda, los códigos que queden no se pueden leer |
| Registro de consentimientos y de solicitudes | Conservar (5 años, según el inventario) | Prueba de que se cumplió |
| Registro de auditoría | Conservar (365 días, según el inventario) | No admite cambios |
| Lista de bloqueo | Conservar solo una huella con clave (HMAC con `ID_USUARIO_KEY`) del número, nunca el número | D3. La misma huella con clave vale en todas las tablas (T-493) |
| Trazas técnicas y eventos entrantes de WhatsApp | Se borran por su plazo (90 y 7 días) una vez desplegadas T-489, T-490 y T-491; hasta entonces **no se borran solos** | Plazos de la política de retención |
| Copias de seguridad | No se editan. Lo borrado desaparece cuando caduca la copia (rotación de 7 días) y nunca se restaura | D4. **La rotación todavía no está fijada en el repositorio** (T-492) |

Ningún registro contable ni tributario se modifica con este procedimiento. La solicitud con algo conservado se responde como atención parcial, indicando qué se conserva, por qué y hasta cuándo.

## Restaurar una copia

Si hay que restaurar una copia de seguridad, antes de volver a atender se repiten todos los borrados pedidos desde la fecha de la copia. El administrador lleva fuera de la base la lista de esos pedidos (número y fecha), y la borra cuando ya no queda ninguna copia anterior al borrado.

## 3. Cerrar

1. Escribe qué se borró, qué se anonimizó y qué se conservó, sin copiar los datos borrados.
2. Responde al titular dentro del plazo con ese resumen.
3. Marca la solicitud como atendida, o como atención parcial con su motivo.

Las decisiones D1 a D4 son del propietario, transcritas por el CTO G.I. el 2026-12-02. Mientras las fichas T-477 a T-483 no estén desplegadas, los lugares que el panel no alcanza los trabaja una persona con acceso a la base, con una copia de este documento como lista de verificación.

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
