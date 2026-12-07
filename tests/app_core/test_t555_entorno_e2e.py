# ¤pasillo-central
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-555: el entorno de las pruebas de extremo a extremo lleva un número de WhatsApp de prueba, nunca uno real.

``construir(entorno=…)`` expande ``${VAR}`` desde ese diccionario y no desde ``os.environ``: por eso el número tiene
que estar en ``ENTORNO_TEST``. La prueba retira la variable del proceso para no aprobar por arrastre.
"""
from __future__ import annotations

import re

import pytest

from app_core.app_core_service import construir
from features.web_huespedes.web_huespedes_service import ErrorWebHuespedes
from tests.e2e.conftest import ENTORNO_TEST


def test_r1_numero_de_prueba(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WEB_WHATSAPP_NUMERO", raising=False)

    assert "WEB_WHATSAPP_NUMERO" in ENTORNO_TEST, "ENTORNO_TEST no lleva WEB_WHATSAPP_NUMERO"
    numero = re.sub(r"\D", "", ENTORNO_TEST["WEB_WHATSAPP_NUMERO"])
    assert re.fullmatch(r"5930\d{8}", numero), f"no es un número ficticio (593 seguido de 0): {numero!r}"

    contenedor = construir(entorno=ENTORNO_TEST)
    try:
        enlace = contenedor.web.crear_enlace_contacto("EJ-01")
    except ErrorWebHuespedes as error:
        raise AssertionError(f"la web del entorno e2e falla cerrada: {error.codigo}") from error
    assert enlace.startswith(f"https://wa.me/{numero}?text="), f"el enlace no usa el número de ENTORNO_TEST: {enlace}"
