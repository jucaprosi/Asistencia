# ¤observabilidad
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-447: las alertas operativas salen por un transporte inyectado (RF-OBS-04).

El reloj de la supresión se inyecta con ``ahora``. Las alertas se provocan con datos que no
dependen de la hora real: cola del CRM y evento muerto.
"""
from __future__ import annotations

import inspect
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

import pytest

from features.observabilidad.logs_internal import LoggerObservabilidad
from features.observabilidad.observabilidad_service import ObservabilidadService, cargar_config

_T0 = datetime(2031, 3, 4, 15, 0, 0, tzinfo=timezone.utc)
_COLA = "cola_crm_congestionada"
_MUERTO = "evento_muerto_canal"
_DOS = {"cola_crm": 12, "eventos": [{"id": "e1", "estado": "muerto"}]}


# ¤observabilidad
def _config(repetir_min: int | None = None) -> dict[str, Any]:
    config = dict(cargar_config())
    if repetir_min is not None:
        config["alertas"] = {**config["alertas"], "repetir_min": repetir_min}
    return config


# ¤observabilidad
def _servicio(
    transporte: Callable[[Any], None] | None = None,
    config: dict[str, Any] | None = None,
    logger: LoggerObservabilidad | None = None,
) -> ObservabilidadService:
    config = config if config is not None else _config()
    extra: dict[str, Any] = {}
    if transporte is not None:
        parametros = inspect.signature(ObservabilidadService.__init__).parameters
        assert "transporte_alertas" in parametros, "falta el parámetro transporte_alertas del constructor"
        extra["transporte_alertas"] = transporte
    return ObservabilidadService(config, logger=logger, **extra)


# ¤observabilidad
def _notificar(servicio: ObservabilidadService, fuente: dict[str, Any], ahora: datetime | None = None) -> int:
    metodo = getattr(servicio, "notificar_alertas", None)
    assert callable(metodo), "falta ObservabilidadService.notificar_alertas"
    if ahora is None:
        return metodo(fuente_datos=fuente)
    return metodo(fuente_datos=fuente, ahora=ahora)


# ¤observabilidad
def test_r1_entrega() -> None:
    """A1: con dos alertas activas, el transporte recibe las dos y devuelve 2."""
    recibidas: list[Any] = []
    servicio = _servicio(recibidas.append)
    assert {a.nombre for a in servicio.alertas_activas(_DOS)} == {_COLA, _MUERTO}

    entregadas = _notificar(servicio, _DOS, _T0)

    assert sorted(a.nombre for a in recibidas) == [_COLA, _MUERTO]
    assert entregadas == 2


# ¤observabilidad
def test_r2_no_repite() -> None:
    """A2: dentro del plazo no se repite, por nombre; un nombre nuevo sí sale."""
    recibidas: list[str] = []
    servicio = _servicio(lambda a: recibidas.append(a.nombre))
    assert _notificar(servicio, {"cola_crm": 12}, _T0) == 1

    # Mismo nombre con otro mensaje, a un minuto del vencimiento: no sale.
    assert _notificar(servicio, {"cola_crm": 30}, _T0 + timedelta(minutes=59)) == 0
    assert recibidas == [_COLA]
    # La supresión es por nombre: la otra alerta no queda tapada.
    assert _notificar(servicio, _DOS, _T0 + timedelta(minutes=59)) == 1
    assert recibidas == [_COLA, _MUERTO]

    # Sin ``ahora`` la supresión también rige.
    sin_reloj = _servicio(lambda a: None)
    assert _notificar(sin_reloj, _DOS) == 2
    assert _notificar(sin_reloj, _DOS) == 0


# ¤observabilidad
def test_r2_vence() -> None:
    """A3: pasado ``alertas.repetir_min`` (60 por defecto) vuelve a entregar."""
    assert cargar_config()["alertas"].get("repetir_min") == 60, "falta alertas.repetir_min: 60 en la configuración"
    sin_clave = _config()
    sin_clave["alertas"] = {k: v for k, v in sin_clave["alertas"].items() if k != "repetir_min"}

    for config, plazo in ((_config(), 60), (sin_clave, 60), (_config(5), 5), (_config(180), 180)):
        recibidas: list[str] = []
        servicio = _servicio(lambda a: recibidas.append(a.nombre), config=config)
        fuente = {"cola_crm": 12}
        assert _notificar(servicio, fuente, _T0) == 1
        # Una llamada suprimida no reinicia el plazo.
        assert _notificar(servicio, fuente, _T0 + timedelta(minutes=plazo - 1)) == 0, plazo
        assert _notificar(servicio, fuente, _T0 + timedelta(minutes=plazo + 1)) == 1, plazo
        assert recibidas == [_COLA, _COLA]
        # La nueva entrega abre un plazo nuevo.
        assert _notificar(servicio, fuente, _T0 + timedelta(minutes=plazo + 2)) == 0, plazo


# ¤observabilidad
def test_r3_reintento() -> None:
    """A4: si falla la primera, la segunda llega y la primera se reintenta."""
    intentos: list[str] = []
    llegadas: list[str] = []

    def transporte(alerta: Any) -> None:
        intentos.append(alerta.nombre)
        if len(intentos) == 1:
            raise ConnectionError("transporte caído")
        llegadas.append(alerta.nombre)

    servicio = _servicio(transporte)
    try:
        primera = _notificar(servicio, _DOS, _T0)
    except ConnectionError:
        pytest.fail("la excepción del transporte se propagó")

    assert len(intentos) == 2 and set(intentos) == {_COLA, _MUERTO}
    fallida, entregada = intentos
    assert llegadas == [entregada]
    assert primera == 1

    segunda = _notificar(servicio, _DOS, _T0 + timedelta(minutes=1))
    assert intentos[2:] == [fallida]
    assert llegadas == [entregada, fallida]
    assert segunda == 1


# ¤observabilidad
def test_r4_log_sin_texto(capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture) -> None:
    """A5: el registro del fallo lleva nombre y tipo de excepción, nunca su texto."""
    # Sin forma de PII a propósito: el filtro de PII del logger no debe ser quien salve la prueba.
    secreto = "buzon-interno-ZXQVW rechazó la clave"

    def transporte(alerta: Any) -> None:
        raise RuntimeError(secreto)

    logger = LoggerObservabilidad(_config())
    servicio = _servicio(transporte, logger=logger)
    caplog.set_level(logging.DEBUG)
    try:
        entregadas = _notificar(servicio, {"cola_crm": 12}, _T0)
    except RuntimeError:
        pytest.fail("la excepción del transporte se propagó")
    assert entregadas == 0

    salida = capsys.readouterr()
    lineas = [*logger.lineas(), *salida.out.splitlines(), *salida.err.splitlines(), *caplog.text.splitlines()]
    assert any(_COLA in linea and "RuntimeError" in linea for linea in lineas), lineas
    todo = "\n".join(lineas)
    assert "ZXQVW" not in todo
    assert "buzon-interno" not in todo


# ¤observabilidad
def test_r5_sin_transporte(caplog: pytest.LogCaptureFixture) -> None:
    """A6: sin transporte devuelve 0 y registra ALERTA_SIN_TRANSPORTE en nivel ERROR."""
    logger = LoggerObservabilidad(_config())
    servicio = _servicio(logger=logger)
    assert len(servicio.alertas_activas(_DOS)) == 2
    caplog.set_level(logging.DEBUG)

    assert _notificar(servicio, _DOS, _T0) == 0

    registros = [json.loads(linea) for linea in logger.lineas()]
    por_logger = [r for r in registros if r["evento"] == "ALERTA_SIN_TRANSPORTE" and r["nivel"] == "ERROR"]
    por_logging = [
        r for r in caplog.records if r.levelno == logging.ERROR and "ALERTA_SIN_TRANSPORTE" in r.getMessage()
    ]
    assert por_logger or por_logging, registros
