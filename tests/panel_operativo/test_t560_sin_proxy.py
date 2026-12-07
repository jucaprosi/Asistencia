# ¤panel-operativo
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-560: con ``PANEL_PROXIES_CONFIABLES=0`` el límite por IP de ``/sesion/codigo`` cuenta la IP de la conexión, y
con un valor negativo el servicio no arranca. Las pruebas pasan sobre el código de T-545; su exigencia es que mueran
m6b (quitar ``N > 0``: ``entradas[-0]`` sería la primera entrada) y m6c (aceptar enteros negativos).

Con ``TestClient``, ``request.client.host`` vale ``testclient``: las once solicitudes de A6b vienen de la misma
conexión aunque cada una traiga dos entradas distintas en ``X-Forwarded-For``.
"""
from __future__ import annotations

import copy
from typing import Any

import pytest
from fastapi.testclient import TestClient

from features.panel_operativo.bff_internal import crear_app_panel
from features.panel_operativo.panel_operativo_service import PanelOperativoService, cargar_config
from tests.panel_operativo.dobles import (
    DobleAgenteService,
    DobleCanalWhatsappService,
    DobleObservabilidadService,
    DoblePMSConectorService,
    DobleSeguridadService,
)

VARIABLES = (
    "DATABASE_URL",
    "PANEL_PROXIES_CONFIABLES",
    "PANEL_LIMITE_CODIGOS_POR_CORREO",
    "PANEL_LIMITE_CODIGOS_POR_IP",
    "PANEL_LIMITE_CODIGOS_VENTANA_MIN",
)


@pytest.fixture(autouse=True)
def _entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    for variable in VARIABLES:
        monkeypatch.delenv(variable, raising=False)


def _servicio() -> PanelOperativoService:
    config: dict[str, Any] = copy.deepcopy(dict(cargar_config()))
    config["sesion"] = {**dict(config.get("sesion") or {}), "secreto": "secreto-de-prueba-t560"}
    return PanelOperativoService(
        config,
        seguridad=DobleSeguridadService(),
        agente=DobleAgenteService(),
        canal=DobleCanalWhatsappService(),
        pms=DoblePMSConectorService(),
        observabilidad=DobleObservabilidadService(),
    )


def test_n_cero_usa_client_host(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PANEL_PROXIES_CONFIABLES", "0")
    servicio = _servicio()
    assert servicio.proxies_confiables() == 0, servicio.proxies_confiables()
    cliente = TestClient(crear_app_panel(servicio), raise_server_exceptions=False)
    codigos = [
        cliente.post(
            "/panel/api/sesion/codigo",
            json={"correo": f"t560.{i}@glamping.ec"},
            headers={"X-Forwarded-For": f"9.9.9.{i}, 2.2.2.{i}"},
        ).status_code
        for i in range(11)
    ]
    assert codigos[:10] == [200] * 10, codigos
    assert codigos[10] == 429, f"con N=0, variar X-Forwarded-For esquiva el límite por IP: {codigos}"


def test_n_negativo_no_arranca(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PANEL_PROXIES_CONFIABLES", "-1")
    try:
        _servicio()
        error: BaseException | None = None
    except Exception as exc:  # noqa: BLE001 - el caso afirma el código
        error = exc
    assert type(error).__name__ == "ErrorSesion" and getattr(error, "codigo", None) == "configuracion_invalida", (
        f"PANEL_PROXIES_CONFIABLES=-1: {error!r}"
    )
