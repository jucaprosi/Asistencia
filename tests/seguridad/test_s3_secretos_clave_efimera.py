# ¤seguridad-canal
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-562 (antes S-3): los secretos operativos sin ``CLAVE_DEFECTO_BOVEDA``, con aviso de clave efímera e
``InvalidTag`` como marcador neutro.

Los gestores se construyen dentro de cada prueba con ``crear_gestor_secretos(conexion, None, config)`` sobre la
conexión de un ``SeguridadService({}, observabilidad=DobleObservabilidad())``. ``clave_efimera`` se toma con
``getattr`` y las lecturas pasan por ``_leer`` y ``_rehidratar``, que devuelven ``("ok", valor)`` o
``("lanza", NombreDelError)``: el rojo cae por ``AssertionError`` y no por la excepción. Un "arranque" distinto es
un proceso distinto (como en T-406-b): A5 guarda el secreto en un subproceso y lo intenta leer aquí.
"""
from __future__ import annotations

import ast
import json
import logging
import os
import subprocess
import sys
from typing import Any, Callable

import pytest

from features.seguridad import secretos_internal
from features.seguridad.secretos_internal import GestorSecretosOperativos, crear_gestor_secretos
from features.seguridad.seguridad_service import SeguridadService
from tests.conftest import RAIZ
from tests.seguridad.dobles import DobleObservabilidad

LOGGER = "features.seguridad.secretos_internal"
AVISO_R2 = "bóveda de secretos: sin clave configurada, usa una clave efímera de este proceso"
AVISO_R5 = "bóveda de secretos: fila ilegible con la clave actual"
CLAVE_A = "clave-s3-a"
CLAVE_B = "clave-s3-b"
CLAVE_ENTORNO = "clave-s3-entorno"
MARCADOR_NEUTRO = "[DATO_BORRADO]"
TITULAR = "h_titular_s3"

GUION_OTRO_ARRANQUE = r"""
import json
from features.seguridad.seguridad_service import SeguridadService
servicio = SeguridadService({})
servicio.guardar_secreto_operativo("wifi_otro_arranque", "clave_wifi", "valor-otro-arranque")
filas = servicio.conexion.execute(
    "SELECT token, titular_hash, tipo, valor_cifrado FROM seguridad.boveda_tokens"
).fetchall()
print(json.dumps([
    {"token": f["token"], "titular_hash": f["titular_hash"], "tipo": f["tipo"], "valor_cifrado": bytes(f["valor_cifrado"]).hex()}
    for f in filas
]))
"""


@pytest.fixture(autouse=True)
def _sin_clave(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PII_VAULT_KEY", raising=False)


def _conexion() -> Any:
    return SeguridadService({}, observabilidad=DobleObservabilidad()).conexion


def _gestor(conexion: Any, config: dict[str, Any] | None = None) -> GestorSecretosOperativos:
    return crear_gestor_secretos(conexion, None, config or {})


def _con_clave(clave: str) -> dict[str, Any]:
    return {"pii": {"clave_boveda": clave}}


def _capturar(funcion: Callable[[], Any]) -> tuple[str, Any]:
    try:
        return ("ok", funcion())
    except Exception as exc:  # noqa: BLE001 - el caso afirma el nombre del error
        return ("lanza", type(exc).__name__)


def _leer(gestor: GestorSecretosOperativos, identificador: str) -> tuple[str, Any]:
    return _capturar(lambda: gestor.obtener_secreto(identificador))


def _rehidratar(gestor: GestorSecretosOperativos, texto: str) -> tuple[str, Any]:
    return _capturar(lambda: gestor.rehidratar_secretos(texto))


def _avisos(caplog: pytest.LogCaptureFixture, solo_del_gestor: bool = True) -> list[tuple[str, int, str]]:
    return [
        (r.name, r.levelno, r.getMessage())
        for r in caplog.records
        if r.levelno >= logging.WARNING and (r.name == LOGGER or not solo_del_gestor)
    ]


# --- R1 y R2 ----------------------------------------------------------------------------------------


def test_r1_sin_clave_el_gestor_reporta_clave_efimera() -> None:
    gestor = _gestor(_conexion())
    assert getattr(gestor, "clave_efimera", None) is True, getattr(gestor, "clave_efimera", None)


def test_r1_con_clave_configurada_no_es_efimera(monkeypatch: pytest.MonkeyPatch) -> None:
    conexion = _conexion()
    por_pii = _gestor(conexion, _con_clave(CLAVE_A))
    por_config_plana = _gestor(conexion, {"clave_boveda": CLAVE_A})
    monkeypatch.setenv("PII_VAULT_KEY", CLAVE_ENTORNO)
    por_entorno = _gestor(conexion)
    resultados = {
        "config pii": getattr(por_pii, "clave_efimera", None),
        "config plana": getattr(por_config_plana, "clave_efimera", None),
        "PII_VAULT_KEY": getattr(por_entorno, "clave_efimera", None),
    }
    assert resultados == {"config pii": False, "config plana": False, "PII_VAULT_KEY": False}, resultados


def test_r2_el_aviso_de_clave_efimera_sale_una_vez_y_solo_sin_clave(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG, logger=LOGGER)
    conexion = _conexion()
    caplog.clear()
    _gestor(conexion)
    assert _avisos(caplog) == [(LOGGER, logging.WARNING, AVISO_R2)], _avisos(caplog)
    caplog.clear()
    _gestor(conexion, _con_clave(CLAVE_A))
    assert [r.getMessage() for r in caplog.records if r.name == LOGGER] == [], "con clave también avisa"


# --- R3 y R4 ----------------------------------------------------------------------------------------


def test_r3_secretos_internal_no_nombra_la_constante() -> None:
    arbol = ast.parse(open(secretos_internal.__file__, encoding="utf-8").read())
    nombrados = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Name) and nodo.id == "CLAVE_DEFECTO_BOVEDA":
            nombrados.append(("nombre", nodo.lineno))
        elif isinstance(nodo, ast.Attribute) and nodo.attr == "CLAVE_DEFECTO_BOVEDA":
            nombrados.append(("atributo", nodo.lineno))
        elif isinstance(nodo, (ast.Import, ast.ImportFrom)):
            nombrados += [("importación", nodo.lineno) for alias in nodo.names if alias.name.endswith("CLAVE_DEFECTO_BOVEDA")]
    assert nombrados == [], f"secretos_internal.py nombra CLAVE_DEFECTO_BOVEDA: {nombrados}"
    assert not hasattr(secretos_internal, "CLAVE_DEFECTO_BOVEDA"), "el módulo expone CLAVE_DEFECTO_BOVEDA"


def test_r3_otro_arranque_sin_clave_no_lee_la_fila_de_este() -> None:
    entorno = {k: v for k, v in os.environ.items() if k not in ("PII_VAULT_KEY", "DATABASE_URL")}
    entorno["PYTHONPATH"] = str(RAIZ)
    entorno["PYTHONIOENCODING"] = "utf-8"
    resultado = subprocess.run(
        [sys.executable, "-c", GUION_OTRO_ARRANQUE],
        cwd=str(RAIZ),
        env=entorno,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    assert resultado.returncode == 0, resultado.stderr
    filas = json.loads(resultado.stdout.strip().splitlines()[-1])
    assert filas, "el otro arranque no guardó el secreto"
    conexion = _conexion()
    for fila in filas:
        conexion.execute(
            "INSERT INTO seguridad.boveda_tokens (token, titular_hash, tipo, valor_cifrado) VALUES (?, ?, ?, ?)",
            (fila["token"], fila["titular_hash"], fila["tipo"], bytes.fromhex(fila["valor_cifrado"])),
        )
    conexion.commit()
    assert _leer(_gestor(conexion), "wifi_otro_arranque") == ("ok", None)


def test_r4_el_servicio_sin_clave_entrega_el_secreto_en_la_salida() -> None:
    servicio = SeguridadService({}, observabilidad=DobleObservabilidad())
    servicio.guardar_secreto_operativo("wifi_salida", "clave_wifi", "valor-salida-s3")
    salida = servicio.filtrar_salida("La clave es [[SECRETO:wifi_salida]].", "conv-s3")
    assert salida == "La clave es valor-salida-s3.", salida


def test_r4_dos_gestores_del_mismo_proceso_comparten_la_clave_efimera() -> None:
    conexion = _conexion()
    _gestor(conexion).guardar_secreto("wifi_compartido", "clave_wifi", "valor-compartido-s3")
    assert _leer(_gestor(conexion), "wifi_compartido") == ("ok", "valor-compartido-s3")


# --- R5 a R7 ----------------------------------------------------------------------------------------


def test_r5_una_fila_ilegible_devuelve_none_y_deja_un_aviso_sin_datos(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    conexion = _conexion()
    _gestor(conexion, _con_clave(CLAVE_A)).guardar_secreto("wifi_ilegible", "clave_wifi", "valor-ilegible-s3", TITULAR)
    lector = _gestor(conexion, _con_clave(CLAVE_B))
    caplog.clear()
    assert _leer(lector, "wifi_ilegible") == ("ok", None)
    assert _avisos(caplog, solo_del_gestor=False) == [(LOGGER, logging.WARNING, AVISO_R5)], _avisos(caplog, False)
    registro = caplog.text + "".join(r.getMessage() for r in caplog.records)
    for dato in ("valor-ilegible-s3", "wifi_ilegible", TITULAR, "[[SECRETO:"):
        assert dato not in registro, f"el registro contiene {dato!r}"


def test_r5_la_fila_ilegible_no_se_borra_ni_se_sobrescribe() -> None:
    conexion = _conexion()
    _gestor(conexion, _con_clave(CLAVE_A)).guardar_secreto("wifi_ilegible", "clave_wifi", "valor-ilegible-s3")
    _leer(_gestor(conexion, _con_clave(CLAVE_B)), "wifi_ilegible")
    assert _leer(_gestor(conexion, _con_clave(CLAVE_A)), "wifi_ilegible") == ("ok", "valor-ilegible-s3")


def test_r6_rehidratar_sustituye_la_fila_ilegible_por_el_marcador_neutro() -> None:
    conexion = _conexion()
    _gestor(conexion, _con_clave(CLAVE_A)).guardar_secreto("wifi_ilegible", "clave_wifi", "valor-ilegible-s3")
    lector = _gestor(conexion, _con_clave(CLAVE_B))
    lector.guardar_secreto("wifi_legible", "clave_wifi", "otro-valor-s3")
    resultado = _rehidratar(lector, "Wifi [[SECRETO:wifi_ilegible]] y [[SECRETO:wifi_legible]]")
    assert resultado == ("ok", f"Wifi {MARCADOR_NEUTRO} y otro-valor-s3"), resultado


def test_r7_un_blob_corrupto_sigue_lanzando_su_error() -> None:
    conexion = _conexion()
    conexion.execute(
        "INSERT INTO seguridad.boveda_tokens (token, titular_hash, tipo, valor_cifrado) VALUES (?, ?, ?, ?)",
        ("[[SECRETO:wifi_corrupto]]", "global", "clave_wifi", b"abc"),
    )
    conexion.commit()
    assert _leer(_gestor(conexion, _con_clave(CLAVE_A)), "wifi_corrupto") == ("lanza", "TokenDesconocido")


# --- R8 ---------------------------------------------------------------------------------------------


def test_r8_la_clave_del_config_manda_sobre_el_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PII_VAULT_KEY", CLAVE_ENTORNO)
    conexion = _conexion()
    _gestor(conexion, _con_clave(CLAVE_A)).guardar_secreto("wifi_config", "clave_wifi", "valor-config-s3")
    assert _leer(_gestor(conexion, _con_clave(CLAVE_A)), "wifi_config") == ("ok", "valor-config-s3")
    assert _leer(_gestor(conexion), "wifi_config") == ("ok", None)
