# Módulo `inferencia` — Gemini en Vertex AI
`¤inferencia`

## Transcripción de audio (T-425)

```python
@dataclass(frozen=True)
class Transcripcion:
    texto: str
    uso: UsoTokens
    costo_usd: Decimal
    modelo: str

class InferenciaService:
    def transcribir(self, audio: bytes, mime: str, plazo_s: float,
                    perfil: Literal["principal", "economico"] = "economico") -> Transcripcion: ...   # RF-GW-05
```

Convierte un audio en texto con el mismo Gemini de Vertex que usa `generar` (ADR-0021). Los bytes los entrega `canal_whatsapp` (T-426) y el texto lo usa el pasillo (T-427).

- **Entrada antes de gastar (R1).** El tipo MIME se corta en `;`, se recorta y se pasa a minúsculas; si no está en `audio.mimes_permitidos`, lanza `InferenciaNoDisponible("audio_formato_no_permitido")`. Un audio vacío o de más de `audio.max_bytes` lanza `InferenciaNoDisponible("audio_tamano_invalido")`. Ninguno de los dos reserva cuota ni llama al proveedor.
- **Lo mismo que `generar` (R2).** Falla cerrada (`_motivo_no_disponible`), perfil contra la lista blanca (`economico` por defecto), `plazo_s <= 0` da `TiempoAgotado`, y la reserva y el reintento salen de la misma función privada, `_llamar_con_reintento`: reserva `ceil(len(audio) / audio.bytes_por_token_estimado)` tokens de entrada más `max_output_tokens`, un único reintento ante 5xx o 429 con la espera de la Enmienda 2, y conciliación con el uso real. Si el proveedor falla, la reserva se conserva y no se concilia.
- **Solo una transcripción (R3).** `audio.instruccion` va como instrucción de sistema; el contenido es un único mensaje `user` con una sola parte `inline_data` (`mime_type` sin parámetros y los bytes). Sin herramientas ni historial.
- **Resultado (R4).** `texto` es el texto recortado. Vacío, o con un `finish_reason` fuera de `STOP`, `FINISH_REASON_UNSPECIFIED` o vacío, lanza `RespuestaNoUtilizable`. `uso` y `costo_usd` salen de `usage_metadata` con la tabla de precios de la sala y cuentan en el tope diario compartido.
- **Se procesa y se descarta (R5).** Los bytes no quedan en ningún atributo del servicio, ni en logs, ni en los mensajes de las excepciones, ni en el registro de cuota. El borrado del medio en el canal es de T-426.
- **La excepción sale limpia (R10) y en orden (R2).** `transcribir` delega en `_transcribir`; si falla, guarda solo la clase tipada y el motivo, vacía los marcos con `traceback.clear_frames`, suelta el audio y lanza fuera del `except` una excepción nueva sin `__cause__` ni `__context__` (otra clase sale como `InferenciaNoDisponible("error_interno:<Clase>")`). Orden: falla cerrada, perfil, `plazo_s`, configuración `audio` (`configuracion_invalida` si falta una clave o su tipo no es el pedido), MIME, tamaño, cuota y proveedor.
- **Registros (R6).** Solo modelo, tokens, costo y motivo. Ni el texto transcrito ni el audio.
- **Sin identificación (R9).** `Transcripcion` tiene solo los cuatro campos de arriba; la instrucción pide el texto y nada sobre quién habla.

Configuración (`config_inferencia.yaml`, clave `audio`): `mimes_permitidos`, `max_bytes` (2 MiB), `bytes_por_token_estimado` e `instruccion`. Sin la clave `audio`, `transcribir` lanza `InferenciaNoDisponible("configuracion_invalida")`.

El tráfico real con audio sigue apagado hasta la Enmienda 4 del ADR-0021 y las condiciones de la Enmienda 5. El humo real con audio (`VERTEX_HUMO=1`) lo corre el propietario y no forma parte del CI.

Pruebas: `tests/inferencia/test_transcripcion_audio.py`.
