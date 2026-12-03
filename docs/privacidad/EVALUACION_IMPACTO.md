# Evaluación de impacto del tratamiento (archivo de buena práctica)

Elaborada por el Arquitecto del proyecto el 2026-12-02. Lectura técnica, no dictamen legal; sin firma del responsable todavía. No condiciona el tráfico real (decisión del propietario).

## Texto leído

Ley Orgánica de Protección de Datos Personales, copia de Ediciones Legales. No se consultaron el Reglamento General ni resoluciones de la autoridad.

- Art. 42: el responsable hace la evaluación cuando haya identificado probabilidad de alto riesgo o la autoridad la requiera; es obligatoria en (a) evaluación sistemática y automatizada de personas con decisiones de efecto jurídico, (b) tratamiento a gran escala de categorías especiales o de condenas e infracciones penales y (c) observación sistemática a gran escala de una zona de acceso público. Se hace antes de iniciar el tratamiento.
- Art. 40: el análisis de riesgos considera las particularidades del tratamiento y de las partes, y las categorías y el volumen de datos.

## Casos obligatorios (lectura)

Ninguno parece aplicar: el asistente no decide por sí solo nada con efecto jurídico, no busca tratar datos sensibles (si los detecta, pasa a una persona) y no observa zonas públicas. El volumen es el de un alojamiento pequeño; no se midió.

## Tratamiento

Mensajes y audios de WhatsApp para atender, cotizar y reservar. Participan Meta, Google (Vertex AI, región us, y alojamiento), el sistema de reservas y el sistema de clientes.

## Riesgos y medidas

| Riesgo | Medida prevista | Qué queda |
| :--- | :--- | :--- |
| Datos personales llegan al modelo | Marcadores antes de enviar | El detector no los reconoce todos |
| Datos sensibles o de salud | Detección y paso a una persona | Detección incompleta; el audio llega a Vertex antes de revisarse (aceptado y declarado en el aviso y la página) |
| Transferencia internacional | Addendum de tratamiento y registro previo | Ambos pendientes de archivar |
| Retención del proveedor | Caché implícita apagada | Hasta 90 días si un control marca abuso; apagado sin evidencia todavía |
| Borrado a pedido incompleto | Borrado en todas las salas | Trazas con marcadores hasta 90 días; CRM externo a mano, en un máximo de 15 días desde el pedido; del PMS externo no está verificado qué guarda |
| Respaldos expuestos | Clave nueva y falla cerrada | Procedimiento sin ejecutar |

Las medidas previstas no están todas implementadas. Revisar al sellar las fichas y ante cualquier cambio de proveedor o de finalidad.
