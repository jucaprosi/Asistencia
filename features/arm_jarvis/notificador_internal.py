# ¤arm-jarvis
# ¤¤backend-developer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Notificaciones privadas a vendedores vía WhatsApp (RF-ARM-06)."""
from __future__ import annotations

import logging
from typing import Any, Callable, Mapping

from features.arm_jarvis.tipos import Vendedor, Venta

__all__ = ["NotificadorVendedor"]

_registro = logging.getLogger("features.arm_jarvis.notificador")

# T-543 R1: solo estos estados del canal cuentan como enviado; se leen por atributo, sin importar canal_whatsapp.
_ESTADOS_CONFIRMADOS = frozenset({"sent", "delivered", "read"})


# ¤arm-jarvis
def _codigo_de_resultado(resultado: Any) -> str | None:
    """T-543 R1/R2: None si el canal confirmó el envío; si no, el código cerrado del fallo."""
    if resultado is None:
        return "sin_resultado"
    estado = getattr(resultado, "estado", None)
    if estado in _ESTADOS_CONFIRMADOS:
        return None
    if estado == "failed":
        return "estado_failed"
    return "estado_desconocido"


# ¤arm-jarvis
class NotificadorVendedor:
    """Envía notificaciones privadas a los vendedores al validar o rechazar ventas."""

    def __init__(self, canal_whatsapp: Any, config: Mapping[str, Any] | None = None) -> None:
        self._canal = canal_whatsapp
        self._config = config or {}
        self.notificaciones_fallidas: list[dict[str, Any]] = []

    # ¤arm-jarvis
    def notificar_validacion(
        self,
        venta: Venta,
        vendedor: Vendedor,
        fuera_de_ventana_24h: bool = False,
    ) -> bool:
        """Envía notificación privada al vendedor con la comisión fijada; True solo si el canal lo confirma."""
        comision_txt = f"{venta.comision_fijada:.2f} USD" if venta.comision_fijada else "0.00 USD"
        telefono = vendedor.telefono_token

        envio: Callable[[], Any] | None = None
        if fuera_de_ventana_24h and hasattr(self._canal, "enviar_plantilla"):
            def envio() -> Any:
                return self._canal.enviar_plantilla(
                    destinatario=telefono,
                    plantilla="comision_validada",
                    parametros=(vendedor.nombre, venta.ticket, comision_txt),
                )
        elif hasattr(self._canal, "enviar"):
            texto = (
                f"¡Tu venta fue validada con éxito!\n"
                f"Ticket: {venta.ticket}\n"
                f"Producto: {venta.extraida.producto}\n"
                f"Comisión: {comision_txt}"
            )

            def envio() -> Any:
                # T-546 R2: el nombre acompaña al texto para que el pasillo lo use si lo convierte en plantilla.
                return self._canal.enviar(destinatario=telefono, texto=texto, nombre=vendedor.nombre)

        return self._enviar(envio, venta, vendedor, {"tipo": "validacion"})

    # ¤arm-jarvis
    def notificar_rechazo(
        self,
        venta: Venta,
        vendedor: Vendedor,
        motivo: str,
        fuera_de_ventana_24h: bool = False,
    ) -> bool:
        """Envía notificación privada al vendedor con el motivo de rechazo; True solo si el canal lo confirma."""
        telefono = vendedor.telefono_token

        envio: Callable[[], Any] | None = None
        if fuera_de_ventana_24h and hasattr(self._canal, "enviar_plantilla"):
            def envio() -> Any:
                return self._canal.enviar_plantilla(
                    destinatario=telefono,
                    plantilla="venta_rechazada",
                    parametros=(vendedor.nombre, venta.ticket, motivo),
                )
        elif hasattr(self._canal, "enviar"):
            texto = (
                f"Tu venta {venta.ticket} no pudo ser validada.\n"
                f"Motivo: {motivo}"
            )

            def envio() -> Any:
                # T-546 R2: el nombre acompaña al texto para que el pasillo lo use si lo convierte en plantilla.
                return self._canal.enviar(destinatario=telefono, texto=texto, nombre=vendedor.nombre)

        return self._enviar(envio, venta, vendedor, {"tipo": "rechazo", "motivo": motivo})

    # ¤arm-jarvis
    def _enviar(
        self,
        envio: Callable[[], Any] | None,
        venta: Venta,
        vendedor: Vendedor,
        datos: Mapping[str, Any],
    ) -> bool:
        """T-543 R1-R4: llama al canal y registra el fallo con un código cerrado, sin el texto del error."""
        error_clase: str | None = None
        if envio is None:
            codigo: str | None = "canal_sin_envio"
        else:
            try:
                codigo = _codigo_de_resultado(envio())
            except Exception as exc:
                codigo = "excepcion"
                error_clase = type(exc).__name__
        if codigo is None:
            return True

        entrada: dict[str, Any] = {"venta_id": venta.venta_id, "vendedor_id": vendedor.vendedor_id, **datos}
        entrada["error"] = codigo
        if error_clase is not None:
            entrada["error_clase"] = error_clase
        self.notificaciones_fallidas.append(entrada)
        # R6: evento propio de la sala, con exactamente seis claves y sin destinatario, motivo ni texto.
        _registro.warning(
            "NOTIFICACION_FALLIDA",
            extra={
                "evento": "NOTIFICACION_FALLIDA",
                "venta_id": venta.venta_id,
                "tipo": entrada["tipo"],
                "ticket": venta.ticket,
                "error": codigo,
                "error_clase": error_clase,
            },
        )
        return False
