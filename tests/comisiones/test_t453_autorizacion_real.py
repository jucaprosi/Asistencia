# ¤comisiones
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-453: comisiones autoriza y audita contra la seguridad real (RF-COM-02, RF-COM-04, RF-SEC-02)."""
from __future__ import annotations

import csv
import io
import sqlite3
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Callable

import pytest

from features.comisiones.comisiones_service import ComisionesService
from features.comisiones.persistencia_internal import PersistenciaComisiones
from features.comisiones.tipos import ReglaComision, TipoRegla
from features.seguridad.seguridad_service import (
    AccionNoAutorizada,
    Identidad,
    Rol,
    SeguridadService,
)
from tests.comisiones.dobles import DobleObservabilidad

ADMIN = Identidad(remitente_token="tok_admin_t453", rol=Rol.ADMINISTRADOR)
LIDER = Identidad(remitente_token="tok_lider_t453", rol=Rol.LIDER)
SISTEMA = Identidad(remitente_token="tok_sistema_t453", rol=Rol.SISTEMA)
PERIODO = "2026-10"


# ¤comisiones
@dataclass(frozen=True)
class _ActorConRolDeTexto:
    remitente_token: str = "tok_texto_t453"
    rol: str = "administrador"


# ¤comisiones
def _regla(regla_id: str = "regla_t453", **extra: Any) -> ReglaComision:
    return ReglaComision(
        regla_id=regla_id,
        version=1,
        tipo=TipoRegla.PORCENTAJE,
        valor=Decimal("10.00"),
        vigente_desde=date(2026, 1, 1),
        **extra,
    )


# ¤comisiones
class _Banco:
    """Comisiones con persistencia propia y una venta fijada, sembrada sin pasar por las acciones bajo prueba."""

    def __init__(self, seguridad: Any) -> None:
        self.conexion = sqlite3.connect(":memory:")
        self.persistencia = PersistenciaComisiones(self.conexion)
        self.seguridad = seguridad
        self.servicio = ComisionesService(
            {}, seguridad=seguridad, observabilidad=DobleObservabilidad(), persistencia=self.persistencia
        )
        self.persistencia.guardar_regla(_regla())
        comision = self.servicio.calcular(
            "venta_t453", "vend_t453", None, "alojamiento", Decimal("200.00"), date(2026, 10, 5)
        )
        self.comision = self.servicio.fijar(comision.comision_id)

    def foto(self) -> tuple[Any, ...]:
        return tuple(
            [tuple(fila) for fila in self.conexion.execute(f"SELECT * FROM {tabla} ORDER BY 1, 2")]
            for tabla in ("reglas", "periodos", "comisiones")
        )


# ¤comisiones
def _banco_real() -> _Banco:
    return _Banco(SeguridadService({}))


# ¤comisiones
def _hacer(accion: Callable[[], Any]) -> Any:
    """Ejecuta una acción permitida; cualquier error es un fallo de aserción."""
    try:
        return accion()
    except Exception as error:
        raise AssertionError(f"la acción permitida falló: {type(error).__name__}: {error}") from error


# ¤comisiones
def _exigir_rechazo(banco: _Banco, accion: Callable[[], Any]) -> None:
    antes = banco.foto()
    try:
        accion()
    except AccionNoAutorizada:
        pass
    except Exception as error:
        raise AssertionError(f"esperaba AccionNoAutorizada y llegó {type(error).__name__}: {error}") from error
    else:
        raise AssertionError("la acción no se rechazó")
    assert banco.foto() == antes, "una acción rechazada no cambia nada"


# ¤comisiones
def _auditoria(seguridad: SeguridadService) -> list[dict[str, str]]:
    contenido = seguridad.informe_semanal(date(2000, 1, 1), date(2100, 1, 1)).decode("utf-8")
    return list(csv.DictReader(io.StringIO(contenido)))


# ¤comisiones
def test_r1_cierre_lider() -> None:
    banco = _banco_real()
    periodo = _hacer(lambda: banco.servicio.cerrar_periodo(PERIODO, LIDER))
    assert periodo.cerrado_en is not None
    assert banco.persistencia.obtener_periodo(PERIODO).cerrado_en is not None
    assert any(f["accion"] == "cerrar_periodo" for f in _auditoria(banco.seguridad))


# ¤comisiones
def test_r1_cierre_sistema() -> None:
    banco = _banco_real()
    _exigir_rechazo(banco, lambda: banco.servicio.cerrar_periodo(PERIODO, SISTEMA))
    assert banco.persistencia.obtener_periodo(PERIODO).cerrado_en is None


# ¤comisiones
def test_r1_anular() -> None:
    banco = _banco_real()
    _exigir_rechazo(banco, lambda: banco.servicio.anular_venta("venta_t453", LIDER, "cancelada"))


# ¤comisiones
def test_r1_ajustar() -> None:
    banco = _banco_real()
    _exigir_rechazo(
        banco, lambda: banco.servicio.ajustar(banco.comision.comision_id, LIDER, Decimal("5.00"), "corrección")
    )


# ¤comisiones
def test_r1_crear_regla() -> None:
    banco = _banco_real()
    _exigir_rechazo(banco, lambda: banco.servicio.crear_regla(LIDER, _regla("regla_lider", producto_patron="tour")))


# ¤comisiones
@pytest.mark.parametrize("actor", ["administrador", _ActorConRolDeTexto()], ids=["texto", "rol_de_texto"])
def test_r2_actor_texto(actor: Any) -> None:
    banco = _banco_real()
    _exigir_rechazo(banco, lambda: banco.servicio.crear_regla(actor, _regla("regla_texto", producto_patron="tour")))
    _exigir_rechazo(banco, lambda: banco.servicio.cerrar_periodo(PERIODO, actor))


# ¤comisiones
def test_r3_auditoria_real() -> None:
    banco = _banco_real()
    _hacer(lambda: banco.servicio.crear_regla(ADMIN, _regla("regla_auditada", producto_patron="tour")))
    filas = [f for f in _auditoria(banco.seguridad) if f["herramienta"] == "regla_auditada"]
    assert len(filas) == 1, filas
    assert filas[0]["actor_token"] == ADMIN.remitente_token
    assert filas[0]["rol"].lower().endswith("administrador")
    assert filas[0]["accion"] == "crear_regla"
    assert filas[0]["resultado"] == "ok"


# ¤comisiones
def test_r3_evento_cierre() -> None:
    banco = _banco_real()
    _hacer(lambda: banco.servicio.cerrar_periodo(PERIODO, ADMIN))
    filas = [f for f in _auditoria(banco.seguridad) if f["accion"] == "cerrar_periodo"]
    assert len(filas) == 1, filas
    assert filas[0]["herramienta"] == PERIODO
    assert filas[0]["resultado"] == "ok"


# ¤comisiones
def test_r5_resumen_guardado() -> None:
    banco = _banco_real()
    _hacer(lambda: banco.servicio.cerrar_periodo(PERIODO, ADMIN))
    resumen = banco.persistencia.obtener_periodo(PERIODO).resumen
    assert resumen.get("vendedores", {}).get("vend_t453", {}).get("total") == "20.00", resumen


# ¤comisiones
def test_r5_motivo_ajuste() -> None:
    banco = _banco_real()
    ajuste = _hacer(
        lambda: banco.servicio.ajustar(banco.comision.comision_id, ADMIN, Decimal("5.00"), "motivo del ajuste")
    )
    assert banco.persistencia.obtener_comision(ajuste.comision_id).motivo == "motivo del ajuste"


# ¤comisiones
def test_r5_motivo_anulacion() -> None:
    banco = _banco_real()
    ajuste = _hacer(lambda: banco.servicio.anular_venta("venta_t453", ADMIN, "motivo de la anulación"))
    assert banco.persistencia.obtener_comision(ajuste.comision_id).motivo == "motivo de la anulación"


# ¤comisiones
def test_r6_sin_compuerta() -> None:
    banco = _Banco(None)
    comision_id = banco.comision.comision_id
    for accion in (
        lambda: banco.servicio.anular_venta("venta_t453", ADMIN, "motivo"),
        lambda: banco.servicio.ajustar(comision_id, ADMIN, Decimal("5.00"), "motivo"),
        lambda: banco.servicio.crear_regla(ADMIN, _regla("regla_sin", producto_patron="tour")),
        lambda: banco.servicio.cerrar_periodo(PERIODO, ADMIN),
    ):
        _exigir_rechazo(banco, accion)
