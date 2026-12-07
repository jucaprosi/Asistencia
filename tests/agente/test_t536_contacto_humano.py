# ¤agente-enrutador
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-536: el contacto humano del escalamiento llega por configuración y nunca es un número inventado.

Los textos se obtienen de ``BucleHerramientas._generar_degradacion`` con ``cargar_config()`` real, uno por cada
motivo de la spec (``limite_iteraciones``, ``herramienta_fallida``, ``herramienta_caida`` y la rama ``else``). El
número de prueba es ficticio: tras 593, un número nacional que empieza por 0 no se asigna a nadie.
"""
from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path

import pytest

import features.agente.bucle_herramientas_internal as modulo_bucle
from features.agente.agente_service import cargar_config
from features.agente.bucle_herramientas_internal import BucleHerramientas

RAIZ = Path(__file__).resolve().parents[2]
CONFIG_AGENTE = RAIZ / "features" / "agente" / "config_agente.yaml"
VARIABLES = ("CONTACTO_HUMANO_GLAMPING", "CONTACTO_HUMANO_DEPARTAMENTO_CENTRO", "CONTACTO_HUMANO_DEFECTO")
NUMERO_PRUEBA = "593000000536"
MOTIVOS = ("limite_iteraciones", "herramienta_fallida", "herramienta_caida", "timeout_modelo")
MOVIL_EC = re.compile(r"\+?5939\d{8}")
TELEFONO = re.compile(r"\+?\d[\d\s-]{6,}\d")


@pytest.fixture(autouse=True)
def _sin_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    for variable in VARIABLES:
        monkeypatch.delenv(variable, raising=False)


def _texto(motivo: str, propiedad_id: str | None = "glamping") -> str:
    bucle = BucleHerramientas(
        cargar_config(), cliente_modelo=None, herramientas_service=None, observabilidad=None, seguridad=None
    )
    respuesta = bucle._generar_degradacion(
        motivo=motivo,
        detalle="prueba T-536",
        propiedad_id=propiedad_id,
        herramientas_usadas=[],
        tokens_in=0,
        tokens_out=0,
        costo=Decimal("0"),
        modelo="doble",
    )
    return respuesta.texto


def test_r1_por_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CONTACTO_HUMANO_GLAMPING", NUMERO_PRUEBA)
    texto = _texto("limite_iteraciones")
    assert NUMERO_PRUEBA in texto, f"el texto no usa CONTACTO_HUMANO_GLAMPING: {texto!r}"


def test_r2_sin_valor_sin_numero() -> None:
    gestores = {
        propiedad: str(datos.get("nombre_gestor") or "")
        for propiedad, datos in dict(cargar_config().get("propiedades") or {}).items()
    }
    for propiedad_id in ("glamping", "departamento_centro", None):
        for motivo in MOTIVOS:
            texto = _texto(motivo, propiedad_id)
            caso = f"{propiedad_id}/{motivo}: {texto!r}"
            assert not TELEFONO.search(texto), f"número de teléfono sin variable configurada en {caso}"
            assert "${" not in texto, f"marcador sin resolver en {caso}"
            assert " al " not in texto and not re.search(r"\bal\s*[.,]", texto), f"« al » sin número en {caso}"
            gestor = gestores.get(propiedad_id or "glamping", "")
            assert gestor and gestor in texto, f"el texto perdió al gestor en {caso}"


def test_r3_sin_literal() -> None:
    for ruta in (Path(modulo_bucle.__file__), CONFIG_AGENTE):
        hallados = [
            (numero_linea, m.group(0))
            for numero_linea, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), start=1)
            for m in MOVIL_EC.finditer(linea)
        ]
        assert not hallados, f"{ruta.name} contiene números de móvil: {hallados}"
