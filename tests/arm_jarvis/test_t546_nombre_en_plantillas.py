# ¤arm-jarvis
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-546: el ARM pasa el nombre del vendedor a sus plantillas y a ``enviar``, y no lo registra.

Las ventas se crean por el camino real (``procesar`` y ``validar``/``rechazar``). Fuera de la ventana se llama al
notificador del servicio con ``fuera_de_ventana_24h=True``, porque el servicio no lo pasa (lo decide el pasillo).
"""
from __future__ import annotations

import logging
from typing import Any

import pytest

from features.arm_jarvis.arm_jarvis_service import ArmJarvisService
from features.arm_jarvis.dobles_internal import DobleCanalWhatsApp

NOMBRE = "Diana Quishpe"
MOTIVO = "Cliente no realizó el depósito bancario"


class _Actor:
    def __init__(self) -> None:
        self.sujeto_id = "lider_t546"
        self.rol = "lider"


def _venta(servicio: ArmJarvisService, telefono: str, mensaje_id: str) -> tuple[Any, Any]:
    vendedor = servicio.registrar_vendedor(telefono_token=telefono, nombre=NOMBRE)

    class _Mensaje:
        remitente = telefono
        texto = "vendí Domo Lago 300 a cliente Juan"

    _Mensaje.mensaje_id = mensaje_id
    servicio.procesar(_Mensaje())
    ventas = servicio.listar(vendedor_id=vendedor.vendedor_id)
    assert len(ventas) == 1
    return ventas[0], vendedor


def _validada(canal: Any, telefono: str = "tel_t546_v") -> tuple[ArmJarvisService, Any, Any]:
    servicio = ArmJarvisService(canal=canal)
    venta, vendedor = _venta(servicio, telefono, f"msg_{telefono}")
    servicio.validar(venta.venta_id, _Actor())
    return servicio, servicio.listar(vendedor_id=vendedor.vendedor_id)[0], vendedor


def _rechazada(canal: Any, telefono: str = "tel_t546_r") -> tuple[ArmJarvisService, Any, Any]:
    servicio = ArmJarvisService(canal=canal)
    venta, vendedor = _venta(servicio, telefono, f"msg_{telefono}")
    servicio.rechazar(venta.venta_id, _Actor(), MOTIVO)
    return servicio, servicio.listar(vendedor_id=vendedor.vendedor_id)[0], vendedor


def test_r1_plantilla_con_nombre() -> None:
    canal = DobleCanalWhatsApp()
    servicio, venta, vendedor = _validada(canal)
    assert servicio._notificador.notificar_validacion(venta, vendedor, fuera_de_ventana_24h=True) is True
    validacion = canal.plantillas_enviadas[-1]
    assert validacion["plantilla"] == "comision_validada"
    assert len(validacion["parametros"]) == 3, validacion["parametros"]
    assert validacion["parametros"][0] == NOMBRE
    assert validacion["parametros"][1] == venta.ticket

    canal_r = DobleCanalWhatsApp()
    servicio_r, venta_r, vendedor_r = _rechazada(canal_r)
    assert servicio_r._notificador.notificar_rechazo(venta_r, vendedor_r, MOTIVO, fuera_de_ventana_24h=True) is True
    rechazo = canal_r.plantillas_enviadas[-1]
    assert rechazo["plantilla"] == "venta_rechazada"
    assert rechazo["parametros"] == (NOMBRE, venta_r.ticket, MOTIVO), rechazo["parametros"]


def test_r2_nombre_en_enviar() -> None:
    canal = DobleCanalWhatsApp()
    _, venta, _ = _validada(canal)
    canal_r = DobleCanalWhatsApp()
    _, venta_r, _ = _rechazada(canal_r)

    for c, esperado_en_texto in ((canal, "Comisión:"), (canal_r, f"Motivo: {MOTIVO}")):
        assert len(c.mensajes_enviados) == 1, f"el envío no llegó al doble: {c.mensajes_enviados}"
        envio = c.mensajes_enviados[0]
        assert envio.get("nombre") == NOMBRE, envio
        assert esperado_en_texto in envio["texto"]
        assert NOMBRE not in envio["texto"], "el texto cambió: lleva el nombre"
    assert canal.mensajes_enviados[0]["texto"].startswith("¡Tu venta fue validada con éxito!\nTicket: ")
    assert canal_r.mensajes_enviados[0]["texto"] == f"Tu venta {venta_r.ticket} no pudo ser validada.\nMotivo: {MOTIVO}"


def test_r4_nombre_no_se_registra(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    canal = DobleCanalWhatsApp()
    servicio, venta, vendedor = _validada(canal, "tel_t546_f")
    canal_r = DobleCanalWhatsApp()
    servicio_r, venta_r, vendedor_r = _rechazada(canal_r, "tel_t546_fr")
    canal.simular_fallo = True
    canal_r.simular_fallo = True

    for fuera in (False, True):
        assert servicio._notificador.notificar_validacion(venta, vendedor, fuera_de_ventana_24h=fuera) is False
        assert servicio_r._notificador.notificar_rechazo(venta_r, vendedor_r, MOTIVO, fuera_de_ventana_24h=fuera) is False

    fallidas = servicio._notificador.notificaciones_fallidas + servicio_r._notificador.notificaciones_fallidas
    assert len(fallidas) >= 4, fallidas
    for entrada in fallidas:
        assert NOMBRE not in repr(entrada), entrada
    for registro in caplog.records:
        assert NOMBRE not in repr(registro.__dict__), registro.getMessage()
