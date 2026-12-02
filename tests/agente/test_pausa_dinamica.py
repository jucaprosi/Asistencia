# ¤agente-enrutador
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-420 (docs/spec/tareas/T-420.md): la pausa dinámica del asistente (cuota agotada, proveedor caído o modelo lento).

R1: el motivo viaja en ``Respuesta.motivo_degradacion``. R2: la pausa empieza con una falla del modelo. R3: termina
cuando el modelo responde. R4: solo el bucle la mueve. R5: ``estado_asistente`` suma la pausa a lo de T-417.
R7: nada cambia hacia el huésped.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

import pytest

from features.agente import agente_service as modulo
from features.agente import tipos
from features.agente.agente_service import AgenteService
from features.agente.tipos import ModeloNoDisponible, Respuesta, RespuestaModelo, TimeoutModelo
from tests.agente.test_degradacion import DobleHerramientas
from tests.agente.test_estado_asistente import (
    T0,
    T1,
    InferenciaFalsa,
    _atender,
    _campos,
    _estado,
    _pide_herramienta,
    _servicio,
)

CODIGOS = ("tope_diario_alcanzado", "proveedor_no_disponible", "timeout_modelo", "modelo_no_disponible")
CONSULTA_CACHEABLE = "¿A qué hora es el check-in?"
OTRA_CONSULTA = "¿El domo tiene agua caliente?"


# ¤agente-enrutador
@pytest.fixture
def reloj(monkeypatch: pytest.MonkeyPatch) -> dict[str, datetime]:
    instante = {"t": T0}
    monkeypatch.setattr(modulo, "_ahora", lambda: instante["t"], raising=False)
    return instante


# ¤agente-enrutador
def _cuota() -> ModeloNoDisponible:
    return ModeloNoDisponible(detalle_tecnico="tope_diario_alcanzado")


# ¤agente-enrutador
def _motivos_pausa() -> frozenset[str]:
    motivos = getattr(tipos, "MOTIVOS_PAUSA", None)
    assert motivos is not None, "T-420: falta MOTIVOS_PAUSA en features/agente/tipos.py"
    assert motivos == frozenset(CODIGOS)
    return motivos


# ¤agente-enrutador
def _motivo(respuesta: Any) -> str:
    motivo = getattr(respuesta, "motivo_degradacion", None)
    assert motivo is not None, "T-420: falta Respuesta.motivo_degradacion"
    return motivo


# ¤agente-enrutador
def _pausa_abierta(servicio: AgenteService, motivo: str = "tope_diario_alcanzado") -> Any:
    estado = _estado(servicio)
    assert (estado.disponible, estado.motivo) == (False, motivo), "T-420: la pausa no está abierta"
    assert estado.motivo in _motivos_pausa()
    return estado


# ¤agente-enrutador
def test_r2_cuota_agotada_pausa(reloj: dict[str, datetime]) -> None:
    servicio, _ = _servicio(InferenciaFalsa(), _cuota())
    respuesta = _atender(servicio, "a1")
    assert _motivo(respuesta) == "tope_diario_alcanzado"
    assert _campos(_estado(servicio)) == (False, "tope_diario_alcanzado", T0, 1)


# ¤agente-enrutador
def test_r1_proveedor_sin_sufijo(reloj: dict[str, datetime]) -> None:
    falla = ModeloNoDisponible(detalle_tecnico="proveedor_no_disponible:ServiceUnavailable")
    servicio, _ = _servicio(InferenciaFalsa(), falla)
    respuesta = _atender(servicio, "a2")
    assert _motivo(respuesta) == "proveedor_no_disponible"
    _pausa_abierta(servicio, "proveedor_no_disponible")


# ¤agente-enrutador
def test_r2_timeout_pausa(reloj: dict[str, datetime]) -> None:
    servicio, _ = _servicio(InferenciaFalsa(), TimeoutModelo(45.0))
    respuesta = _atender(servicio, "a3")
    assert _motivo(respuesta) == "timeout_modelo"
    _pausa_abierta(servicio, "timeout_modelo")


# ¤agente-enrutador
def test_r1_codigo_cerrado(reloj: dict[str, datetime]) -> None:
    servicio, _ = _servicio(InferenciaFalsa(), ModeloNoDisponible(detalle_tecnico="error_raro:¤x"))
    respuesta = _atender(servicio, "a4")
    assert _motivo(respuesta) == "modelo_no_disponible"
    _pausa_abierta(servicio, "modelo_no_disponible")


# ¤agente-enrutador
def test_r3_el_modelo_responde_y_termina(reloj: dict[str, datetime]) -> None:
    servicio, _ = _servicio(InferenciaFalsa(), _cuota(), RespuestaModelo(texto="Claro, con gusto."))
    _atender(servicio, "a5")
    _pausa_abierta(servicio)
    reloj["t"] = T1
    respuesta = _atender(servicio, "a5", OTRA_CONSULTA)
    assert respuesta.degradada is False and _motivo(respuesta) == ""
    assert _campos(_estado(servicio)) == (True, "", None, 0)


# ¤agente-enrutador
def test_r3_falla_de_herramienta_termina(reloj: dict[str, datetime]) -> None:
    herramientas = DobleHerramientas()
    herramientas.error_programado = "PMSConectorTimeout: conexión caída"
    servicio, _ = _servicio(InferenciaFalsa(), _cuota(), _pide_herramienta("a6"), herramientas=herramientas)
    _atender(servicio, "a6")
    _pausa_abierta(servicio)
    respuesta = _atender(servicio, "a6", OTRA_CONSULTA)
    assert _motivo(respuesta) == "herramienta_fallida"
    assert _campos(_estado(servicio)) == (True, "", None, 0)


# ¤agente-enrutador
def test_r4_el_cache_no_termina_la_pausa(reloj: dict[str, datetime]) -> None:
    normal = RespuestaModelo(texto="El check-in es desde las 14:00.")
    servicio, _ = _servicio(InferenciaFalsa(), normal, _cuota())
    assert _atender(servicio, "a7-uno", CONSULTA_CACHEABLE).degradada is False
    _atender(servicio, "a7-dos", OTRA_CONSULTA)
    _pausa_abierta(servicio)
    reloj["t"] = T1
    respuesta = _atender(servicio, "a7-tres", CONSULTA_CACHEABLE)
    assert respuesta.modelo == "cache_semantico", "premisa: la tercera consulta sale del caché"
    assert _motivo(respuesta) == ""
    assert _pausa_abierta(servicio).desde == T0


# ¤agente-enrutador
def test_r5_la_configuracion_manda(reloj: dict[str, datetime]) -> None:
    inferencia = InferenciaFalsa(disponible=False, motivo="sin_tope_diario")
    servicio, _ = _servicio(inferencia, TimeoutModelo(45.0))
    respuesta = _atender(servicio, "a8")
    assert _motivo(respuesta) == "timeout_modelo"
    assert _estado(servicio).motivo == "sin_tope_diario"


# ¤agente-enrutador
def test_r5_la_primera_cuenta(reloj: dict[str, datetime]) -> None:
    servicio, modelo = _servicio(InferenciaFalsa(), _cuota(), _cuota(), _cuota())
    for _ in range(3):
        _atender(servicio, "a9")
    assert len(modelo.llamadas) == 3, "premisa: la pausa no deja de llamar al modelo (R6)"
    assert _estado(servicio).derivadas == 3


# ¤agente-enrutador
def test_r7_campo_con_defecto() -> None:
    assert _motivo(Respuesta(texto="x")) == ""


# ¤agente-enrutador
def test_r7_textos_al_huesped_intactos(reloj: dict[str, datetime]) -> None:
    fallas = (_cuota(), ModeloNoDisponible(detalle_tecnico="error_raro"), TimeoutModelo(45.0))
    textos = []
    for indice, falla in enumerate(fallas):
        servicio, _ = _servicio(InferenciaFalsa(), falla)
        textos.append(_atender(servicio, f"a11-{indice}").texto)
    assert textos[0] and len(set(textos)) == 1
    for codigo in CODIGOS:
        assert codigo not in textos[0]
    assert not any(marca in textos[0] for marca in ("¤", "¦"))


# ¤agente-enrutador
def test_r4_el_silencio_no_termina_la_pausa(reloj: dict[str, datetime]) -> None:
    servicio, _ = _servicio(InferenciaFalsa(), _cuota())
    _atender(servicio, "a12")
    _pausa_abierta(servicio)
    servicio.entrar_en_silencio("a12", "handoff")
    reloj["t"] = T1
    respuesta = _atender(servicio, "a12", OTRA_CONSULTA)
    assert respuesta.degradada is True and respuesta.texto == "", "premisa: la conversación está en silencio"
    assert _motivo(respuesta) == ""
    assert _pausa_abierta(servicio).desde == T0
