# ¤seguridad-canal
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-462: identificador de teléfono con clave secreta (RF-SEC-05, INV_PII_FUERA_DEL_MODELO).

La clave de las pruebas es ficticia y los teléfonos son sintéticos.
"""
from __future__ import annotations

import logging
import os
import re
import subprocess
import sys
import warnings
from pathlib import Path
from typing import Any

import pytest

from features.observabilidad.observabilidad_service import LogConPII, ObservabilidadService
from features.seguridad.seguridad_service import SeguridadService
from tests.seguridad.dobles import DobleObservabilidad

CLAVE = "clave-de-prueba-t462"
OTRA_CLAVE = "otra-clave-de-prueba-t462"
NUMERO = "+593990002467"
NUMERO_CON_ESPACIOS = " +593 99 000 2467 "
NUMERO_MISMA_TERMINACION = "+593981112467"
ESPERADO = "ecbfemfoobfogddonfnkfiaacjaebghh"
MARCADOR = "${ID_USUARIO_KEY:-}"
CAMPO_EFIMERA = "clave_identificadores_efimera"
RAIZ = Path(__file__).resolve().parents[2]
OTRO_PROCESO = """
from features.seguridad.seguridad_service import SeguridadService
from tests.seguridad.dobles import DobleObservabilidad

servicio = SeguridadService({{"identificadores": {{}}}}, observabilidad=DobleObservabilidad())
print(servicio.identificador_de_numero({numero!r}))
"""


# ¤seguridad-canal
@pytest.fixture(autouse=True)
def _entorno_sin_claves(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ninguna prueba hereda claves del entorno de quien la ejecuta."""
    monkeypatch.delenv("ID_USUARIO_KEY", raising=False)
    monkeypatch.delenv("PII_VAULT_KEY", raising=False)


# ¤seguridad-canal
def _servicio(clave: str | None = None, **secciones: Any) -> SeguridadService:
    """Servicio nuevo; sin ``clave`` la sección ``identificadores`` no trae ninguna."""
    identificadores = {} if clave is None else {"clave": clave}
    config = {"identificadores": identificadores, **secciones}
    return SeguridadService(config, observabilidad=DobleObservabilidad())


# ¤seguridad-canal
def _identificador(servicio: SeguridadService, numero: str) -> str:
    metodo = getattr(servicio, "identificador_de_numero", None)
    assert callable(metodo), "falta SeguridadService.identificador_de_numero"
    return metodo(numero)


# ¤seguridad-canal
def test_r1_estable() -> None:
    primero = _servicio(CLAVE)
    segundo = _servicio(CLAVE)
    obtenidos = [
        _identificador(primero, NUMERO),
        _identificador(primero, NUMERO),
        _identificador(primero, NUMERO_CON_ESPACIOS),
        _identificador(segundo, NUMERO),
        _identificador(segundo, NUMERO_CON_ESPACIOS),
    ]
    assert len(set(obtenidos)) == 1, obtenidos


# ¤seguridad-canal
def test_r1_otra_clave() -> None:
    assert _identificador(_servicio(CLAVE), NUMERO) == ESPERADO
    assert _identificador(_servicio(OTRA_CLAVE), NUMERO) != ESPERADO


# ¤seguridad-canal
def test_r1_numero_completo() -> None:
    assert NUMERO[-4:] == NUMERO_MISMA_TERMINACION[-4:]
    servicio = _servicio(CLAVE)
    assert _identificador(servicio, NUMERO) != _identificador(servicio, NUMERO_MISMA_TERMINACION)


# ¤seguridad-canal
def test_r3_estado() -> None:
    sin_clave = {
        "sin clave": _servicio(),
        "solo espacios": _servicio("  "),
        "marcador sin resolver": _servicio(MARCADOR),
    }
    for caso, servicio in sin_clave.items():
        assert servicio.estado().get(CAMPO_EFIMERA) is True, caso
        assert re.fullmatch(r"[a-p]{32}", _identificador(servicio, NUMERO)), caso
    assert _servicio(CLAVE).estado().get(CAMPO_EFIMERA) is False


# ¤seguridad-canal
def test_r4_independiente(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PII_VAULT_KEY", "boveda-de-prueba-uno")
    antes = _identificador(_servicio(CLAVE, pii={"clave_boveda": "boveda-de-prueba-uno"}), NUMERO)
    monkeypatch.setenv("PII_VAULT_KEY", "boveda-de-prueba-dos")
    despues = _identificador(_servicio(CLAVE, pii={"clave_boveda": "boveda-de-prueba-dos"}), NUMERO)
    assert antes == despues


# ¤seguridad-canal
def test_r5_sin_logs(caplog: pytest.LogCaptureFixture, capfd: pytest.CaptureFixture[str]) -> None:
    caplog.set_level(1)
    with warnings.catch_warnings(record=True) as avisos:
        warnings.simplefilter("always")
        con_clave = _servicio(CLAVE)
        sin_clave = _servicio()
        for servicio in (con_clave, sin_clave):
            assert _identificador(servicio, NUMERO)
            assert _identificador(servicio, NUMERO_CON_ESPACIOS)
            servicio.estado()
    salida = capfd.readouterr()
    emitido = "\n".join(
        [caplog.text, salida.out, salida.err]
        + [repr((r.msg, r.args, r.__dict__)) for r in caplog.records]
        + [str(aviso.message) for aviso in avisos]
        + [repr(s._observabilidad.logs) for s in (con_clave, sin_clave)]
    )
    for prohibido in (NUMERO[1:], NUMERO[-9:], NUMERO_CON_ESPACIOS.strip(), CLAVE):
        assert prohibido not in emitido, f"los registros contienen {prohibido!r}"


# ¤seguridad-canal
def test_r1_sin_digitos() -> None:
    identificador = _identificador(_servicio(CLAVE), NUMERO)
    rechazo = None
    try:
        ObservabilidadService({}).log("INFO", "alta_vendedor", vendedor_id="ven_" + identificador)
    except LogConPII as error:
        rechazo = error
    assert rechazo is None, f"observabilidad rechazó el identificador: {rechazo}"
    assert re.fullmatch(r"[a-p]{32}", identificador), identificador


# ¤seguridad-canal
def test_r2_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ID_USUARIO_KEY", CLAVE)
    # Configuración no vacía y sin la sección: con ``{}`` la compuerta cargaría el YAML y su marcador.
    servicio = SeguridadService({"identidad": {}}, observabilidad=DobleObservabilidad())
    assert _identificador(servicio, NUMERO) == ESPERADO
    assert servicio.estado().get(CAMPO_EFIMERA) is False


# ¤seguridad-canal
def _identificador_en_otro_proceso() -> str:
    """Identificador sin clave calculado por un intérprete nuevo, sin ``ID_USUARIO_KEY``."""
    entorno = {
        nombre: valor
        for nombre, valor in os.environ.items()
        if nombre.upper() not in ("ID_USUARIO_KEY", "PII_VAULT_KEY")
    }
    hijo = subprocess.run(
        [sys.executable, "-c", OTRO_PROCESO.format(numero=NUMERO)],
        cwd=RAIZ,
        env=entorno,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert hijo.returncode == 0, hijo.stderr
    return hijo.stdout.strip().splitlines()[-1]


# ¤seguridad-canal
def test_r3_clave_por_proceso() -> None:
    del_primero = _identificador(_servicio(), NUMERO)
    assert _identificador(_servicio(), NUMERO) == del_primero, "la clave cambia entre servicios"
    uno, otro = _identificador_en_otro_proceso(), _identificador_en_otro_proceso()
    assert all(re.fullmatch(r"[a-p]{32}", valor) for valor in (uno, otro)), (uno, otro)
    assert len({del_primero, uno, otro}) == 3, "dos procesos sin clave comparten identificador"
