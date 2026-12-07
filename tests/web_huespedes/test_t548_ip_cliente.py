# ¤web-huespedes
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-548: la web pública toma la IP del cliente desde la derecha de X-Forwarded-For.

La IP se observa envolviendo ``verificar_limite_ip`` de la instancia: el router la llama en cada petición.
``proxies_confiables`` se busca con ``getattr`` para que el rojo caiga por aserción y no por AttributeError.
"""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from features.web_huespedes.web_huespedes_service import ErrorWebHuespedes, WebHuespedesService, cargar_config

RAIZ = Path(__file__).resolve().parents[2]
SALA = RAIZ / "features" / "web_huespedes"


def _servicio(**limites: Any) -> tuple[WebHuespedesService, TestClient, list[str]]:
    config = dict(cargar_config())
    config["limites"] = {**dict(config.get("limites") or {}), "ip_hmac_secreto": "secreto_t548", **limites}
    servicio = WebHuespedesService(config)
    vistas: list[str] = []
    original = servicio.verificar_limite_ip

    def _espia(ip: str) -> Any:
        vistas.append(ip)
        return original(ip)

    servicio.verificar_limite_ip = _espia  # type: ignore[method-assign]
    return servicio, TestClient(servicio.crear_app()), vistas


def _ip_vista(cliente: TestClient, vistas: list[str], cabeceras: dict[str, str] | None = None) -> str:
    antes = len(vistas)
    respuesta = cliente.get("/", headers=cabeceras or {})
    assert respuesta.status_code == 200, respuesta.status_code
    assert len(vistas) == antes + 1, "la petición no pasó por verificar_limite_ip"
    return vistas[-1]


def test_r1_desde_la_derecha(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WEB_PROXIES_CONFIABLES", raising=False)
    _, cliente, vistas = _servicio(proxies_confiables=1)
    assert _ip_vista(cliente, vistas, {"X-Forwarded-For": "9.9.9.9, 2.2.2.2"}) == "2.2.2.2"


def test_r1_no_se_esquiva(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WEB_PROXIES_CONFIABLES", raising=False)
    _, cliente, _ = _servicio(proxies_confiables=1, por_ip_minuto=30)
    codigos = [
        cliente.get("/", headers={"X-Forwarded-For": f"1.0.0.{k}, 2.2.2.2"}).status_code for k in range(1, 32)
    ]
    assert codigos[:30] == [200] * 30, codigos
    assert codigos[30] == 429, f"cambiar solo la primera entrada esquiva el límite: {codigos[30]}"
    otra = cliente.get("/", headers={"X-Forwarded-For": "1.0.0.99, 3.3.3.3"})
    assert otra.status_code == 200, "otra última entrada debe pasar"


def test_r1_n_configurable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WEB_PROXIES_CONFIABLES", raising=False)
    _, cliente, vistas = _servicio(proxies_confiables=2)
    assert _ip_vista(cliente, vistas, {"X-Forwarded-For": "9.9.9.9, 3.3.3.3, 2.2.2.2"}) == "3.3.3.3"
    assert _ip_vista(cliente, vistas, {"X-Forwarded-For": "2.2.2.2"}) == "testclient"


def test_r1_sin_cabecera(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WEB_PROXIES_CONFIABLES", raising=False)
    _, cliente, vistas = _servicio(proxies_confiables=1)
    assert _ip_vista(cliente, vistas) == "testclient"


def test_r2_configuracion(monkeypatch: pytest.MonkeyPatch) -> None:
    for valor in ("abc", "-1"):
        monkeypatch.setenv("WEB_PROXIES_CONFIABLES", valor)
        try:
            WebHuespedesService(dict(cargar_config()))
        except ErrorWebHuespedes as exc:
            assert exc.codigo == "configuracion_invalida", (valor, exc.codigo)
        else:
            raise AssertionError(f"WEB_PROXIES_CONFIABLES={valor!r} se aceptó al construir")

    monkeypatch.setenv("WEB_PROXIES_CONFIABLES", "3")
    servicio = WebHuespedesService(dict(cargar_config()))
    proxies = getattr(servicio, "proxies_confiables", None)
    assert callable(proxies), "WebHuespedesService no expone proxies_confiables()"
    assert proxies() == 3

    monkeypatch.delenv("WEB_PROXIES_CONFIABLES", raising=False)
    assert WebHuespedesService(dict(cargar_config())).proxies_confiables() == 1


def test_r3_sin_import_lateral() -> None:
    for ruta in sorted(SALA.rglob("*.py")):
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
        for nodo in ast.walk(arbol):
            modulos: list[str] = []
            if isinstance(nodo, ast.Import):
                modulos = [a.name for a in nodo.names]
            elif isinstance(nodo, ast.ImportFrom) and nodo.module:
                modulos = [nodo.module]
            for modulo in modulos:
                assert not modulo.startswith("features.panel_operativo"), f"{ruta.name}:{nodo.lineno} importa {modulo}"
