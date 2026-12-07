# ¤herramientas-glamping
# ¤seguridad-canal
# ¤¤backend-developer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-419: ``incidencia_id`` acotado y exento de PII, sin forma de teléfono (RF-SEC-05).

El pattern se prueba con ``re.search`` (semántica de JSON Schema) y las fugas con el detector real.
"""
from __future__ import annotations

import json
import random
import re
import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any

import pytest

from features.herramientas_glamping.herramientas_glamping_service import (
    HerramientasGlampingService,
    cargar_config,
)
from features.seguridad.seguridad_service import SeguridadService
from tests.conftest import RAIZ

ESQUEMA = RAIZ / "features" / "herramientas_glamping" / "esquemas" / "reportar_incidencia.json"
DOCUMENTO = RAIZ / "docs" / "modulos" / "herramientas_glamping.md"
PATTERN = "^I-[0-9]{4}-[0-9]{4,5}$"


def _nodo() -> dict[str, Any]:
    esquema = json.loads(ESQUEMA.read_text(encoding="utf-8"))
    return esquema["salida"]["properties"]["incidencia_id"]


def test_r1_pattern_acotado_y_exento() -> None:
    nodo = _nodo()
    assert nodo.get("pattern") == PATTERN
    assert nodo.get("x-pii-exento") is True
    assert "x-pii" not in nodo


def test_r2_el_pattern_acepta_el_formato_y_rechaza_forma_de_telefono() -> None:
    pattern = _nodo()["pattern"]
    for valor in ("I-2026-0001", "I-2026-9999", "I-2026-12345"):
        assert re.search(pattern, valor), valor
    for valor in (
        "I-2026-123456",
        "I-2026-1234567",
        "I-2026-12345678",
        "I-2026-123",
        "I-2026-abcd",
        "I-26-0001",
        "I-0991-234567",
        "0991234567",
        "I-2026-0001 ",
        "XI-2026-0001",
    ):
        assert not re.search(pattern, valor), repr(valor)


def test_r3_los_ids_validos_no_se_leen_como_pii() -> None:
    pattern = _nodo()["pattern"]
    seguridad = SeguridadService({"pii": {"clave_boveda": "clave-de-prueba-t419"}})
    rng = random.Random(419)
    corpus = [
        f"I-{rng.randint(2025, 2099)}-{''.join(rng.choice('0123456789') for _ in range(largo))}"
        for largo in (4, 5, 6, 7, 8)
        for _ in range(300)
    ]
    aceptados = [v for v in corpus if re.search(pattern, v)]
    assert aceptados, "el pattern no acepta ningún id del corpus"
    for valor in aceptados:
        assert seguridad.tokenizar(valor, "conv-419-r3") == valor, valor
        salida = seguridad.tokenizar_estructura(
            {"incidencia_id": valor}, "conv-419-r3", campos_exentos={"incidencia_id": pattern}
        )
        assert salida == {"incidencia_id": valor}, valor


class _SeguridadPermisiva:
    def autorizar(self, rol: str, herramienta: str) -> SimpleNamespace:
        return SimpleNamespace(permitido=True)


class _PmsSinId:
    """Devuelve una incidencia sin ``incidencia_id``: obliga a usar el id de respaldo."""

    def __init__(self) -> None:
        self.recibidos: list[str] = []

    def registrar_incidencia(self, incidencia: Any, clave_idem: str) -> SimpleNamespace:
        self.recibidos.append(incidencia.incidencia_id)
        return SimpleNamespace(gestor_id="gestor_zona")


def test_r4_el_id_de_respaldo_son_cuatro_digitos_decimales(monkeypatch: pytest.MonkeyPatch) -> None:
    # uuid4 con semilla: la muestra incluye siempre valores que exigen ceros a la izquierda.
    rng = random.Random(419)
    monkeypatch.setattr(uuid, "uuid4", lambda: uuid.UUID(int=rng.getrandbits(128), version=4))
    pms = _PmsSinId()
    servicio = HerramientasGlampingService(
        cargar_config(),
        seguridad=_SeguridadPermisiva(),
        pms=pms,
        conocimiento=object(),
        crm=object(),
    )
    identidad = SimpleNamespace(rol="huesped_activo", remitente_token="tok-419")
    entrada = {"propiedad_id": "prop-419", "descripcion": "Sin señal de red", "categoria": "wifi"}
    pattern = _nodo()["pattern"]

    anio_antes = datetime.now(timezone.utc).year
    devueltos = [
        servicio.ejecutar("reportar_incidencia", entrada, identidad, "conv-419-r4").salida["incidencia_id"]
        for _ in range(100)
    ]
    anios = {anio_antes, datetime.now(timezone.utc).year}

    assert devueltos == pms.recibidos
    for valor in devueltos:
        partes = re.fullmatch(r"I-([0-9]{4})-[0-9]{4}", valor)
        assert partes, valor
        assert int(partes.group(1)) in anios, valor
        assert re.search(pattern, valor), valor


def test_r5_el_modulo_documenta_el_pattern_y_la_exencion() -> None:
    lineas = DOCUMENTO.read_text(encoding="utf-8").splitlines()
    assert any(
        "incidencia_id" in linea and PATTERN in linea and "x-pii-exento" in linea for linea in lineas
    ), "falta una línea con incidencia_id, el pattern y x-pii-exento"
