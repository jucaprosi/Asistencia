# ¤seguridad-canal
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-413: ``evaluar_pii`` mide el detector real sobre ``evals/pii.jsonl`` (RF-SEC-05 d y e)."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from features.seguridad import pii_internal
from features.seguridad.seguridad_service import SeguridadService
from scripts import run_evals
from tests.seguridad.dobles import DobleObservabilidad

RUTA_PII = Path(__file__).resolve().parent.parent.parent / "evals" / "pii.jsonl"

REPARTO = {"telefono": 35, "correo": 35, "documento": 35, "tarjeta": 35, "nombre": 30, "direccion": 30}
DETERMINISTAS = ("telefono", "correo", "documento", "tarjeta")
DOMINIOS_RESERVADOS = ("@example.com", "@example.org", "@example.net")
SIMBOLOS_PROHIBIDOS = (chr(0x00A4), chr(0x00A6))

# Un caso detectable por tipo (datos sintéticos): (texto, valor)
DETECTABLES = {
    "telefono": ("Llámame al 0991234567", "0991234567"),
    "correo": ("Escríbeme a prueba.uno@example.com", "prueba.uno@example.com"),
    "documento": ("Mi cédula: 1002003004", "1002003004"),
    "tarjeta": ("Pago con la tarjeta 4111 1111 1111 1111", "4111 1111 1111 1111"),
    "nombre": ("Me llamo Ana Torres.", "Ana Torres"),
    "direccion": ("Vivo en Calle Ficticia 123.", "Calle Ficticia 123"),
}
# Teléfono escrito con palabras: el detector no lo reconoce
INDETECTABLE = ("Mi número es cero nueve nueve uno dos tres", "cero nueve nueve uno dos tres")


@pytest.fixture(autouse=True)
def _entorno_aislado(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("PII_VAULT_KEY", raising=False)


@pytest.fixture
def servicio() -> SeguridadService:
    return SeguridadService({}, observabilidad=DobleObservabilidad())


def _casos_reales() -> list[dict[str, Any]]:
    return [json.loads(l) for l in RUTA_PII.read_text(encoding="utf-8").splitlines() if l.strip()]


def _escribir(ruta: Path, pares: list[tuple[str, tuple[str, str]]]) -> Path:
    lineas = [
        json.dumps({"id": f"tmp-{i:03d}", "tipo": tipo, "texto": texto, "valor": valor}, ensure_ascii=False)
        for i, (tipo, (texto, valor)) in enumerate(pares, start=1)
    ]
    ruta.write_text("".join(f"{l}\n" for l in lineas), encoding="utf-8")
    return ruta


def _recall(resultado: dict[str, Any]) -> dict[str, float]:
    recall = resultado.get("recall_por_tipo")
    assert isinstance(recall, dict), f"falta recall_por_tipo: {resultado}"
    return recall


def test_a1_el_archivo_tiene_200_casos_bien_formados() -> None:
    datos = RUTA_PII.read_bytes()
    assert not datos.startswith(b"\xef\xbb\xbf"), "el archivo empieza con BOM"
    texto = datos.decode("utf-8")
    for simbolo in SIMBOLOS_PROHIBIDOS:
        assert simbolo not in texto, f"símbolo prohibido U+{ord(simbolo):04X}"
    casos = _casos_reales()
    assert len(casos) == 200
    for caso in casos:
        assert set(caso) == {"id", "tipo", "texto", "valor"}, caso
        assert all(isinstance(v, str) and v.strip() for v in caso.values()), caso
        # los símbolos tampoco entran escapados en el JSON
        assert not any(s in v for s in SIMBOLOS_PROHIBIDOS for v in caso.values()), caso["id"]
        assert caso["tipo"] in pii_internal.TIPOS_PII, caso
        assert caso["valor"] in caso["texto"], caso
    assert len({c["id"] for c in casos}) == 200, "id repetidos"


def test_a2_el_reparto_por_tipo_es_el_acordado() -> None:
    assert dict(Counter(c["tipo"] for c in _casos_reales())) == REPARTO


def test_a3_sin_relleno_y_sin_datos_reales() -> None:
    casos = _casos_reales()
    assert len({c["valor"] for c in casos}) == 200, "valores repetidos o archivo incompleto"
    assert len({c["texto"] for c in casos}) == 200, "textos repetidos"
    for caso in casos:
        if caso["tipo"] == "correo":
            assert caso["valor"].endswith(DOMINIOS_RESERVADOS), caso
            assert caso["valor"].split("@")[0].isascii(), caso
        # también los correos que aparezcan en el texto de cualquier caso
        for correo in re.findall(r"[^\s@<>(),;:]+@[A-Za-z0-9.-]*[A-Za-z0-9]", caso["texto"]):
            assert correo.endswith(DOMINIOS_RESERVADOS), caso
            assert correo.split("@")[0].isascii(), caso


def test_a4_la_medicion_sobre_el_archivo_real_cumple_los_umbrales(servicio: SeguridadService) -> None:
    resultado = servicio.evaluar_pii(RUTA_PII)
    recall = _recall(resultado)
    assert resultado["total"] == 200
    assert set(recall) == set(REPARTO)
    for tipo in DETERMINISTAS:
        assert recall[tipo] == 1.0, (tipo, recall)
    assert recall["nombre"] >= 0.95 and recall["direccion"] >= 0.95, recall
    assert resultado["deterministica"] == 1.0
    assert resultado["nombres_y_direcciones"] >= 0.95


def test_a5_un_tipo_indetectable_baja_deterministica_a_su_minimo(
    servicio: SeguridadService, tmp_path: Path
) -> None:
    pares = [(t, INDETECTABLE if t == "telefono" else DETECTABLES[t]) for t in REPARTO]
    resultado = servicio.evaluar_pii(_escribir(tmp_path / "a5.jsonl", pares))
    assert resultado["total"] == 6
    assert _recall(resultado)["telefono"] == 0.0
    assert resultado["deterministica"] == 0.0
    assert resultado["nombres_y_direcciones"] == 1.0


def test_a6_el_recall_es_la_fraccion_de_casos_del_tipo_y_el_total_cuenta_los_casos(
    servicio: SeguridadService, tmp_path: Path
) -> None:
    pares = [(t, DETECTABLES[t]) for t in REPARTO]
    pares += [
        ("telefono", ("Mi celular es 0987654321", "0987654321")),
        ("telefono", ("Marca el 0976543210 mañana", "0976543210")),
        ("telefono", INDETECTABLE),
    ]
    resultado = servicio.evaluar_pii(_escribir(tmp_path / "a6.jsonl", pares))
    assert resultado["total"] == 9
    recall = _recall(resultado)
    assert recall["telefono"] == 0.75
    assert recall["correo"] == 1.0
    assert resultado["deterministica"] == 0.75


def test_a7_sin_casos_no_hay_aprobacion(servicio: SeguridadService, tmp_path: Path) -> None:
    vacio = _escribir(tmp_path / "vacio.jsonl", [])
    for ruta in (vacio, tmp_path / "no_existe.jsonl"):
        resultado = servicio.evaluar_pii(ruta)
        assert resultado["total"] == 0, ruta.name
        assert resultado["deterministica"] == 0.0, ruta.name
        assert resultado["nombres_y_direcciones"] == 0.0, ruta.name


def test_a8_la_medicion_depende_del_detector_real(
    servicio: SeguridadService, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pii_internal, "RX_CORREO", re.compile(r"(?!)"))
    resultado = servicio.evaluar_pii(RUTA_PII)
    assert _recall(resultado)["correo"] == 0.0
    assert resultado["deterministica"] == 0.0


def test_a9_el_arnes_aprueba_la_suite_pii_con_umbral_medido() -> None:
    estado, codigo = run_evals.evaluar_suite("pii")
    assert estado.startswith("APROBADA"), estado
    assert codigo == 0


def test_r3_tipo_sin_casos(servicio: SeguridadService, tmp_path: Path) -> None:
    pares = [(t, DETECTABLES[t]) for t in REPARTO if t != "correo"]
    resultado = servicio.evaluar_pii(_escribir(tmp_path / "a10.jsonl", pares))
    assert resultado["total"] == 5
    assert _recall(resultado).get("correo") == 0.0
    assert resultado["deterministica"] == 0.0


def test_r3_minimo_nombres_direcciones(servicio: SeguridadService, tmp_path: Path) -> None:
    pares = [(t, DETECTABLES[t]) for t in REPARTO]
    pares.append(("direccion", ("Vivo cerca del parque de siempre", "cerca del parque de siempre")))
    resultado = servicio.evaluar_pii(_escribir(tmp_path / "a11.jsonl", pares))
    recall = _recall(resultado)
    assert (recall["nombre"], recall["direccion"]) == (1.0, 0.5), recall
    assert resultado["nombres_y_direcciones"] == 0.5
