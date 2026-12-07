# ¤observabilidad
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-455: transporte real de alertas por registro (RF-OBS-04).

``escribir`` se inyecta; la salida por omisión se observa con un ``sys.stdout`` sustituido.
El salto de línea final que reciba ``escribir`` no está especificado: se admite con o sin él.
"""
from __future__ import annotations

import inspect
import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Callable

import pytest

from features.observabilidad import observabilidad_service as compuerta

_T0 = datetime(2031, 3, 4, 15, 0, 0, tzinfo=timezone.utc)
# Texto libre ficticio: un teléfono de relleno y una marca sin forma de dato personal.
_TELEFONO = "0990000000"
_MARCA = "ZXQVW"
_MENSAJE = f"Huésped {_MARCA} sin respuesta en el {_TELEFONO}"


# ¤observabilidad
def _fabrica() -> Callable[..., Any]:
    fabrica = getattr(compuerta, "crear_transporte_alertas", None)
    assert callable(fabrica), "falta observabilidad_service.crear_transporte_alertas"
    return fabrica


# ¤observabilidad
def _config(canal: str | None = None) -> dict[str, Any]:
    config = dict(compuerta.cargar_config())
    if canal is not None:
        config["alertas"] = {**config["alertas"], "canal_aviso": canal}
    return config


# ¤observabilidad
def _alerta(nombre: str = "evento_muerto_canal", severidad: str = "critica", mensaje: str = "detalle") -> Any:
    return compuerta.Alerta(nombre=nombre, severidad=severidad, mensaje=mensaje, disparada_en=_T0)


# ¤observabilidad
def _registro(escrito: str) -> dict[str, Any]:
    """Una sola línea física que es un objeto JSON."""
    linea = escrito[:-1] if escrito.endswith("\n") else escrito
    assert linea.splitlines() == [linea], f"no es una sola línea: {escrito!r}"
    try:
        registro = json.loads(linea)
    except json.JSONDecodeError:
        pytest.fail(f"la línea no es JSON: {escrito!r}")
    assert isinstance(registro, dict), registro
    return registro


# ¤observabilidad
class _Salida:
    """Sustituto de ``sys.stdout`` que anota qué se escribió y cuánto quedó vaciado."""

    def __init__(self) -> None:
        self.texto = ""
        self.vaciado = ""

    # ¤observabilidad
    def write(self, trozo: str) -> int:
        self.texto += trozo
        return len(trozo)

    # ¤observabilidad
    def flush(self) -> None:
        self.vaciado = self.texto


# ¤observabilidad
def test_r1_linea() -> None:
    """A1: cada alerta escribe una sola línea JSON con los cuatro campos."""
    fabrica = _fabrica()
    escritos: list[str] = []
    transporte = fabrica(_config("correo"), escribir=escritos.append)
    assert escritos == [], "construir el transporte no debe escribir"

    casos = (("evento_muerto_canal", "critica"), ("cola_crm_congestionada", "aviso"), ("cola_crm_congestionada", "aviso"))
    for numero, (nombre, severidad) in enumerate(casos, start=1):
        transporte(_alerta(nombre, severidad))
        assert len(escritos) == numero, f"una escritura por alerta: {escritos}"
        registro = _registro(escritos[-1])
        assert registro.get("severity") == "ERROR", registro
        assert registro.get("evento") == "ALERTA_OPERATIVA", registro
        assert registro.get("nombre") == nombre, registro
        assert registro.get("severidad_alerta") == severidad, registro


# ¤observabilidad
def test_r2_sin_mensaje(capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture) -> None:
    """A2: el mensaje libre no sale, ni entero, ni redactado, ni por otro canal."""
    fabrica = _fabrica()
    escritos: list[str] = []
    transporte = fabrica(_config(), escribir=escritos.append)
    caplog.set_level(logging.DEBUG)

    transporte(_alerta(mensaje=_MENSAJE))

    assert len(escritos) == 1
    registro = _registro(escritos[0])
    capturado = capsys.readouterr()
    todo = "\n".join([escritos[0], json.dumps(registro, ensure_ascii=False), capturado.out, capturado.err, caplog.text])
    assert _TELEFONO not in todo, todo
    assert _MARCA not in todo, todo


# ¤observabilidad
def test_r3_canal() -> None:
    """A3: un canal distinto de ``correo`` falla al construir, sin escribir nada."""
    fabrica = _fabrica()
    for canal in ("whatsapp_admin", "sms"):
        escritos: list[str] = []
        try:
            fabrica(_config(canal), escribir=escritos.append)
        except compuerta.ErrorObservabilidad:
            pass
        else:
            pytest.fail(f"canal {canal!r} aceptado al construir")
        assert escritos == []
        # También sin ``escribir`` inyectado.
        with pytest.raises(compuerta.ErrorObservabilidad):
            fabrica(_config(canal))


# ¤observabilidad
def test_r4_propaga() -> None:
    """A4: la excepción de ``escribir`` sale tal cual y ``notificar_alertas`` reintenta."""
    fabrica = _fabrica()
    fallo = OSError("salida cerrada")
    intentos: list[str] = []

    def escribir(linea: str) -> None:
        intentos.append(linea)
        if len(intentos) <= 2:
            raise fallo

    transporte = fabrica(_config(), escribir=escribir)
    try:
        transporte(_alerta())
    except OSError as exc:
        assert exc is fallo, "se propagó otra excepción"
    else:
        pytest.fail("la excepción de escribir se capturó")
    assert len(intentos) == 1

    servicio = compuerta.ObservabilidadService(_config(), transporte_alertas=transporte)
    fuente = {"cola_crm": 12}
    assert servicio.notificar_alertas(fuente_datos=fuente, ahora=_T0) == 0
    assert servicio.notificar_alertas(fuente_datos=fuente, ahora=_T0) == 1
    assert len(intentos) == 3


# ¤observabilidad
def test_api_publica() -> None:
    """API: nombre exportado en ``__all__`` y ``escribir`` solo por palabra clave, opcional."""
    fabrica = _fabrica()
    assert "crear_transporte_alertas" in compuerta.__all__
    escribir = inspect.signature(fabrica).parameters.get("escribir")
    assert escribir is not None, "falta el parámetro escribir"
    assert escribir.kind is inspect.Parameter.KEYWORD_ONLY
    assert escribir.default is None


# ¤observabilidad
def test_api_stdout_con_flush(monkeypatch: pytest.MonkeyPatch) -> None:
    """API: por omisión escribe en stdout, una línea por alerta, y la vacía en cada llamada."""
    fabrica = _fabrica()
    salida = _Salida()
    monkeypatch.setattr(sys, "stdout", salida)
    transporte = fabrica(_config())

    for numero, nombre in enumerate(("evento_muerto_canal", "cola_crm_congestionada"), start=1):
        transporte(_alerta(nombre))
        assert salida.texto.endswith("\n"), f"la línea no queda terminada: {salida.texto!r}"
        assert salida.vaciado == salida.texto, "falta flush"
        lineas = salida.texto.splitlines()
        assert len(lineas) == numero, lineas
        assert _registro(lineas[-1]).get("nombre") == nombre


# ¤observabilidad
def test_r3_canal_ausente() -> None:
    """A5: sin ``canal_aviso``, o con él vacío, falla al construir."""
    fabrica = _fabrica()
    ausente = _config()
    ausente["alertas"] = {k: v for k, v in ausente["alertas"].items() if k != "canal_aviso"}
    for etiqueta, config in (("ausente", ausente), ("vacío", _config(""))):
        escritos: list[str] = []
        try:
            fabrica(config, escribir=escritos.append)
        except compuerta.ErrorObservabilidad:
            pass
        else:
            pytest.fail(f"canal_aviso {etiqueta} aceptado al construir")
        assert escritos == []
