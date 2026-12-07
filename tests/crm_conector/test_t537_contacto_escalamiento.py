# ¤crm-conector
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-537: el contacto de escalamiento del CRM llega por configuración y nunca es un número inventado.

Se usa ``cargar_config()`` real con la variable puesta o quitada y la bandeja de handoff apagada (la rama de
``solicitar_humano`` sin bandeja). El número de prueba es ficticio: tras 593, un nacional que empieza por 0 no se asigna.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

import features.crm_conector.crm_conector_service as modulo_crm
from features.crm_conector.crm_conector_service import CRMConectorService, cargar_config
from tests.crm_conector.dobles import DobleObservabilidadService

RAIZ = Path(__file__).resolve().parents[2]
CONFIG_CRM = RAIZ / "features" / "crm_conector" / "config_crm_conector.yaml"
NUMERO_PRUEBA = "593000000537"
MOVIL_EC = re.compile(r"\+?5939\d{8}")
# Nueve o más dígitos seguidos: un teléfono. Antes se quitan los UUID, como conversacion_id: su último grupo tiene
# doce caracteres hexadecimales y a veces son todos dígitos (p. ej. ...-297353013716), lo que daría un falso positivo.
TELEFONO = re.compile(r"\+?\d{9,}")
UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


def _hay_telefono(valor: Any) -> bool:
    return bool(TELEFONO.search(UUID.sub("<uuid>", repr(valor))))


@pytest.fixture(autouse=True)
def _entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CRM_CONTACTO_ESCALAMIENTO", raising=False)
    monkeypatch.delenv("CRM_PROVEEDOR", raising=False)


def _solicitar() -> tuple[dict[str, Any], DobleObservabilidadService]:
    config = dict(cargar_config())
    config["bandeja_handoff_activa"] = False
    observabilidad = DobleObservabilidadService()
    servicio = CRMConectorService(config, observabilidad=observabilidad)
    respuesta = servicio.solicitar_humano(motivo="prueba_t537", resumen="Quiere hablar con una persona")
    return respuesta, observabilidad


def test_r1_por_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CRM_CONTACTO_ESCALAMIENTO", NUMERO_PRUEBA)
    respuesta, _ = _solicitar()
    assert respuesta.get("contacto_humano") == NUMERO_PRUEBA, respuesta


def test_r2_sin_valor_se_omite() -> None:
    respuesta, observabilidad = _solicitar()
    assert "contacto_humano" not in respuesta, f"la respuesta trae contacto sin variable: {respuesta}"
    assert not _hay_telefono(respuesta), f"número en la respuesta: {respuesta}"
    avisos = [log for log in observabilidad.logs if log["evento"] == "escalamiento_sin_contacto"]
    assert len(avisos) == 1, f"avisos escalamiento_sin_contacto: {len(avisos)}"
    assert avisos[0]["nivel"] == "WARN" and avisos[0]["campos"] == {}, avisos[0]
    for log in observabilidad.logs:
        if log["evento"] in ("escalamiento_sin_contacto", "escalamiento_sin_bandeja"):
            assert not _hay_telefono(log), f"número en el log {log['evento']}: {log}"


def test_r3_sin_literal() -> None:
    for ruta in (Path(modulo_crm.__file__), CONFIG_CRM):
        hallados = [
            (numero_linea, m.group(0))
            for numero_linea, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), start=1)
            for m in MOVIL_EC.finditer(linea)
        ]
        assert not hallados, f"{ruta.name} contiene números de móvil: {hallados}"
