# ¤canal-whatsapp
# ¤¤integration-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Manejo de envíos, reintentos con backoff exponencial y estados para Meta Cloud API (RF-GW-02)."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Callable, Mapping

from features.canal_whatsapp.persistencia_internal import RepositorioCanal
from features.canal_whatsapp.plantillas_internal import armar_payload_plantilla, validar_plantilla
from features.canal_whatsapp.tipos import (
    ApiMetaNoDisponible, Boton, Canal, ErrorCanalWhatsapp, FueraDeVentana,
    MensajeSaliente, OpcionLista, Plantilla, ResultadoEnvio,
)


# ¤canal-whatsapp
def armar_payload_texto(mensaje: MensajeSaliente) -> dict[str, Any]:
    """Genera payload para mensaje de texto simple."""
    payload: dict[str, Any] = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": mensaje.destinatario,
        "type": "text",
        "text": {"preview_url": False, "body": mensaje.texto},
    }
    if mensaje.en_respuesta_a:
        payload["context"] = {"message_id": mensaje.en_respuesta_a}
    return payload


# ¤canal-whatsapp
def armar_payload_botones(mensaje: MensajeSaliente) -> dict[str, Any]:
    """Genera payload para mensaje interactivo de botones rápidos (máx. 3)."""
    if len(mensaje.botones) > 3:
        raise ErrorCanalWhatsapp(
            "BOTONES_EXCEDIDOS",
            "Un mensaje no puede tener más de 3 botones de respuesta rápida",
            f"recibidos={len(mensaje.botones)}",
        )
    for b in mensaje.botones:
        if len(b.titulo) > 20:
            raise ErrorCanalWhatsapp(
                "TITULO_BOTON_LARGO",
                f"El título del botón '{b.titulo}' excede el límite de 20 caracteres",
                f"longitud={len(b.titulo)}",
            )

    buttons_meta = [
        {
            "type": "reply",
            "reply": {"id": b.id, "title": b.titulo},
        }
        for b in mensaje.botones
    ]

    payload: dict[str, Any] = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": mensaje.destinatario,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {"text": mensaje.texto},
            "action": {"buttons": buttons_meta},
        },
    }
    if mensaje.en_respuesta_a:
        payload["context"] = {"message_id": mensaje.en_respuesta_a}
    return payload


# ¤canal-whatsapp
def armar_payload_lista(mensaje: MensajeSaliente) -> dict[str, Any]:
    """Genera payload para mensaje interactivo de lista (máx. 10 opciones)."""
    if len(mensaje.lista) > 10:
        raise ErrorCanalWhatsapp(
            "OPCIONES_EXCEDIDAS",
            "Una lista no puede tener más de 10 opciones",
            f"recibidas={len(mensaje.lista)}",
        )

    rows_meta: list[dict[str, Any]] = []
    for opt in mensaje.lista:
        row: dict[str, Any] = {"id": opt.id, "title": opt.titulo}
        if opt.descripcion:
            row["description"] = opt.descripcion
        rows_meta.append(row)

    payload: dict[str, Any] = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": mensaje.destinatario,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {"text": mensaje.texto},
            "action": {
                "button": "Ver opciones",
                "sections": [{"title": "Opciones disponibles", "rows": rows_meta}],
            },
        },
    }
    if mensaje.en_respuesta_a:
        payload["context"] = {"message_id": mensaje.en_respuesta_a}
    return payload


# ¤canal-whatsapp
class GestorEnvio:
    """Ejecutor de envíos a Meta con backoff exponencial y persistencia de estados."""

    def __init__(
        self,
        config: Mapping[str, Any],
        repositorio: RepositorioCanal,
        cliente_meta: Any,
        observabilidad: Any = None,
        sleep_fn: Callable[[float], None] | None = None,
    ) -> None:
        self.config = config
        self.repositorio = repositorio
        self.cliente_meta = cliente_meta
        self.observabilidad = observabilidad
        self._sleep = sleep_fn or time.sleep

        reintentos_cfg = config.get("reintentos", {})
        self.max_reintentos = int(reintentos_cfg.get("max", 3))
        self.backoff_s = list(reintentos_cfg.get("backoff_s", [1, 4, 10]))

    def enviar_mensaje(
        self,
        mensaje: MensajeSaliente,
        *,
        en_ventana: bool,
        canal: Canal = Canal.HUESPEDES,
    ) -> ResultadoEnvio:
        """INV_VENTANA_24H: Fuera de ventana se rechaza antes de llamar a Meta."""
        if not en_ventana:
            raise FueraDeVentana(mensaje.destinatario)

        if mensaje.botones:
            payload = armar_payload_botones(mensaje)
            tipo_meta = "boton"
        elif mensaje.lista:
            payload = armar_payload_lista(mensaje)
            tipo_meta = "texto"
        elif mensaje.medio_ref:
            tipo_meta = "medio"
            payload = {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": mensaje.destinatario,
                "type": "document" if mensaje.medio_ref.endswith(".pdf") else "image",
                "document" if mensaje.medio_ref.endswith(".pdf") else "image": {"link": mensaje.medio_ref},
            }
        else:
            payload = armar_payload_texto(mensaje)
            tipo_meta = "texto"

        mensaje_id = self._ejecutar_con_reintentos(payload)
        self.repositorio.guardar_mensaje_meta(
            mensaje_id=mensaje_id,
            direccion="out",
            remitente_token=mensaje.destinatario,
            canal=canal,
            tipo=tipo_meta,
            estado="sent",
        )
        return ResultadoEnvio(mensaje_id=mensaje_id, estado="sent")

    def enviar_plantilla(
        self,
        destinatario: str,
        plantilla: Plantilla,
        *,
        canal: Canal = Canal.HUESPEDES,
    ) -> ResultadoEnvio:
        """RF-GW-04: Valida plantilla antes de enviar y ejecuta envío."""
        definicion = self.repositorio.obtener_plantilla(plantilla.nombre)
        validar_plantilla(plantilla, definicion)

        payload = armar_payload_plantilla(destinatario, plantilla)
        mensaje_id = self._ejecutar_con_reintentos(payload)
        self.repositorio.guardar_mensaje_meta(
            mensaje_id=mensaje_id,
            direccion="out",
            remitente_token=destinatario,
            canal=canal,
            tipo="plantilla",
            estado="sent",
            plantilla=plantilla.nombre,
        )
        return ResultadoEnvio(mensaje_id=mensaje_id, estado="sent")

    def _ejecutar_con_reintentos(self, payload: dict[str, Any]) -> str:
        """RF-GW-02 (b): reintenta con espera solo lo que Meta no recibió (T-440 R1, R2, R5, R8).

        Sin cliente no hay envío ni espera. Una respuesta sin ``messages[0].id`` cuenta como intento fallido.
        ``ENVIO_META_FALLIDO`` lleva solo la clase del error y las llamadas hechas: nunca el número ni el texto del error.
        """
        enviar = getattr(self.cliente_meta, "enviar", None) or getattr(self.cliente_meta, "post", None)
        error_clase = "SinCliente"
        intentos = 0
        reintentable: bool | None = None
        if enviar is not None:
            for intento in range(self.max_reintentos + 1):
                intentos += 1
                try:
                    respuesta = enviar(payload)
                except Exception as exc:  # noqa: BLE001 - se registra solo la clase (R5)
                    error_clase = type(exc).__name__
                    reintentable = getattr(exc, "reintentable", None)
                    if reintentable is False:
                        break  # R8: Meta pudo haberlo recibido; repetirlo podría duplicar el mensaje
                else:
                    mensajes = respuesta.get("messages") if isinstance(respuesta, dict) else None
                    primero = mensajes[0] if isinstance(mensajes, list) and mensajes else None
                    mensaje_id = primero.get("id") if isinstance(primero, dict) else None
                    if isinstance(mensaje_id, str) and mensaje_id:
                        return mensaje_id
                    error_clase, reintentable = "RespuestaSinIdentificador", None  # R2
                if intento < self.max_reintentos:
                    self._sleep(self.backoff_s[intento] if intento < len(self.backoff_s) else 10)

        campos: dict[str, Any] = {"error_clase": error_clase, "intentos": intentos}
        if reintentable is False:
            campos["reintentable"] = False
        if self.observabilidad and hasattr(self.observabilidad, "log"):
            self.observabilidad.log("ERROR", "ENVIO_META_FALLIDO", **campos)
        raise ApiMetaNoDisponible(f"{error_clase} tras {intentos} intentos")
