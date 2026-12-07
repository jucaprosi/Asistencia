# ¤herramientas-mcp
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-472: la reserva preliminar que crea el asistente queda enlazada al remitente huésped (A1 a A3).

El doble del PMS enlaza cada llamada con la firma real de ``PMSConectorService.crear_reserva_preliminar``: si el
despacho la llama de otra forma, la prueba lo dice. «No lleva remitente» (R2) admite el argumento ausente o ``None``.
"""
from __future__ import annotations

import inspect
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

import pytest

from features.herramientas_glamping.herramientas_glamping_service import HerramientasGlampingService, cargar_config
from features.herramientas_glamping.herramientas_internal import EjecutorHerramientas
from features.pms_conector.pms_conector_service import PMSConectorService
from features.pms_conector.tipos import EstadoReserva, Reserva
from features.seguridad.tipos import Identidad, Rol, Veredicto

HERRAMIENTA = "crear_reserva_preliminar"
REMITENTE = f"tok_remitente_{uuid.uuid4().hex[:8]}"
_FIRMA = inspect.signature(PMSConectorService.crear_reserva_preliminar)


class _SeguridadQuePermite:
    """Autoriza la herramienta a cualquier rol: R2 trata a quien «llega a ejecutarla»."""

    def autorizar(self, rol: str, herramienta: str) -> Veredicto:
        return Veredicto(permitido=True)

    def auditar(self, evento: Any) -> None:
        pass


class _PMSEspia:
    def __init__(self) -> None:
        self.llamadas: list[dict[str, Any]] = []

    def crear_reserva_preliminar(self, *args: Any, **kwargs: Any) -> Reserva:
        enlazada = _FIRMA.bind(self, *args, **kwargs)
        argumentos = dict(enlazada.arguments)
        argumentos.pop("self")
        argumentos["_remitente_explicito"] = "remitente_token" in argumentos
        self.llamadas.append(argumentos)
        return Reserva(
            codigo="RES-T472",
            propiedad_id=argumentos["propiedad_id"],
            unidad_id=argumentos["unidad_id"],
            huesped_token=argumentos["huesped_token"],
            desde=argumentos["desde"],
            hasta=argumentos["hasta"],
            huespedes=argumentos["huespedes"],
            estado=EstadoReserva.PRELIMINAR,
            total=Decimal("100.00"),
            expira_en=datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc),
            pms_ref="ref_t472",
        )


def _servicio() -> tuple[HerramientasGlampingService, _PMSEspia]:
    pms = _PMSEspia()
    servicio = HerramientasGlampingService(
        config=dict(cargar_config()), seguridad=_SeguridadQuePermite(), pms=pms, conocimiento=None, crm=None
    )
    return servicio, pms


def _entrada() -> dict[str, Any]:
    return {
        "propiedad_id": "prop_t472",
        "unidad_id": "domo_1",
        "desde": "2026-12-20",
        "hasta": "2026-12-22",
        "huespedes": 2,
        "nombre_token": "[[TOKEN_NOMBRE]]",
        "clave_idempotencia": str(uuid.uuid4()),
    }


def _una_llamada(pms: _PMSEspia) -> dict[str, Any]:
    assert len(pms.llamadas) == 1, f"el PMS recibió {len(pms.llamadas)} llamadas"
    return pms.llamadas[0]


@pytest.mark.parametrize("rol", [Rol.HUESPED_POTENCIAL, Rol.HUESPED_ACTIVO], ids=lambda r: r.value)
def test_r1_huesped(rol: Rol) -> None:
    servicio, pms = _servicio()
    resultado = servicio.ejecutar(HERRAMIENTA, _entrada(), Identidad(remitente_token=REMITENTE, rol=rol), "conv_t472")
    assert resultado.error is None
    llamada = _una_llamada(pms)
    assert llamada.get("remitente_token") == REMITENTE, "la reserva de un huésped debe llevar su remitente"


@pytest.mark.parametrize(
    "rol",
    [Rol.VENDEDOR, Rol.ANFITRION, Rol.SISTEMA, Rol.ADMINISTRADOR, Rol.DESCONOCIDO],
    ids=lambda r: r.value,
)
def test_r2_otro_rol(rol: Rol) -> None:
    servicio, pms = _servicio()
    resultado = servicio.ejecutar(HERRAMIENTA, _entrada(), Identidad(remitente_token=REMITENTE, rol=rol), "conv_t472")
    assert resultado.error is None
    llamada = _una_llamada(pms)
    assert llamada.get("remitente_token") is None, f"con rol {rol.value} la reserva no debe llevar remitente"


def test_r3_contexto() -> None:
    pms = _PMSEspia()
    ejecutor = EjecutorHerramientas(
        dict(cargar_config()), seguridad=_SeguridadQuePermite(), pms=pms, conocimiento=None, crm=None
    )
    entrada = {**_entrada(), "remitente_token": "tok_ajeno_de_la_entrada"}
    ejecutor._despachar(HERRAMIENTA, entrada, REMITENTE, Rol.HUESPED_POTENCIAL.value, "conv_t472")
    llamada = _una_llamada(pms)
    assert llamada.get("remitente_token") != "tok_ajeno_de_la_entrada", "el remitente no puede salir de la entrada"
    assert llamada.get("remitente_token") == REMITENTE, "el remitente sale del contexto del mensaje"
