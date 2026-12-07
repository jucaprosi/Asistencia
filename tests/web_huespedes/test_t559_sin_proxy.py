# ¤web-huespedes
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-559: con ``WEB_PROXIES_CONFIABLES=0`` (sin proxy delante) la IP es la de la conexión, aunque llegue
``X-Forwarded-For`` (A3b), y un dígito no ASCII como ``²`` es configuración inválida y no ``ValueError`` (A3c). Las
pruebas pasan sobre el código de T-548; su exigencia es que mueran m3b (quitar ``N > 0``, con lo que ``entradas[-0]``
sería la primera entrada, la que escribe el cliente) y m3c (``int()`` sin comprobar).

La IP se observa envolviendo ``verificar_limite_ip`` de la instancia, como en la prueba de T-548. Con
``TestClient``, ``request.client.host`` vale ``testclient``.
"""
from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from features.web_huespedes.web_huespedes_service import ErrorWebHuespedes, WebHuespedesService, cargar_config


def test_n_cero_usa_client_host(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEB_PROXIES_CONFIABLES", "0")
    config = dict(cargar_config())
    config["limites"] = {**dict(config.get("limites") or {}), "ip_hmac_secreto": "secreto_t559"}
    servicio = WebHuespedesService(config)
    assert servicio.proxies_confiables() == 0, servicio.proxies_confiables()
    vistas: list[str] = []
    original = servicio.verificar_limite_ip

    def _espia(ip: str) -> Any:
        vistas.append(ip)
        return original(ip)

    servicio.verificar_limite_ip = _espia  # type: ignore[method-assign]
    cliente = TestClient(servicio.crear_app())
    respuesta = cliente.get("/", headers={"X-Forwarded-For": "9.9.9.9, 2.2.2.2"})
    assert respuesta.status_code == 200, respuesta.status_code
    assert vistas == ["testclient"], f"con N=0 la IP no es la de la conexión: {vistas}"


def test_digito_no_ascii_es_configuracion_invalida(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEB_PROXIES_CONFIABLES", "²")
    assert "²".isdigit(), "la premisa de A3c: isdigit() acepta «²»"
    try:
        WebHuespedesService(cargar_config())
        error: BaseException | None = None
    except Exception as exc:  # noqa: BLE001 - el caso afirma el tipo y el código
        error = exc
    assert isinstance(error, ErrorWebHuespedes) and error.codigo == "configuracion_invalida", (
        f"WEB_PROXIES_CONFIABLES=²: {error!r}"
    )