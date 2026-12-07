# ¤arm-jarvis
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-450: el ARM publica el nombre del vendedor a líder y administrador (A1 a A6).

El método y la excepción se buscan sin importarlos por nombre, para que el rojo falle por aserción y no por
``ImportError``. A6 (enmienda del 2026-12-07): ``exportar_ventas_csv`` no lleva el nombre y ``exportar_csv``, que ya
lo trae en ``ventas_por_vendedor`` para líder y administrador, queda idéntico byte a byte a su salida de antes.
"""
from __future__ import annotations

import json
import uuid
from datetime import date
from typing import Any

import pytest

import features.arm_jarvis.arm_jarvis_service as compuerta_arm
from features.arm_jarvis.arm_jarvis_service import ArmJarvisService
from features.observabilidad.observabilidad_service import ObservabilidadService, cargar_config

NOMBRE_ACTIVO = "Carlota Zambrano Ibarra"
NOMBRE_INACTIVO = "Rodrigo Pazmiño Lasso"
MENSAJE = "No tienes permiso para consultar vendedores."
# Salida de exportar_csv("2026-11") del escenario de A6, medida en 85558ee antes de la ficha.
CSV_TABLERO_ANTES = (
    "seccion,concepto,monto,cantidad\n"
    "totales,comisiones_validadas,50.00,\n"
    "totales,comisiones_pendientes,0.00,\n"
    "totales,por_validar,,0\n"
    "ventas_por_mes,2026-11,500.00,\n"
    f"ventas_por_vendedor,{NOMBRE_ACTIVO},500.00,1\n"
    "ventas_por_propiedad,glamping,500.00,\n"
)


class _Actor:
    def __init__(self, rol: Any) -> None:
        self.sujeto_id = f"actor_{uuid.uuid4().hex[:6]}"
        self.rol = rol


class _ActorSinRol:
    sujeto_id = "actor_sin_rol"


class _ObservabilidadReal(ObservabilidadService):
    """La observabilidad real, que además anota cada evento que llega a ``log``."""

    def __init__(self) -> None:
        super().__init__(cargar_config())
        self.emitidos: list[str] = []

    def log(self, nivel: str, evento: str, **campos: Any) -> None:
        self.emitidos.append(json.dumps([nivel, evento, campos], default=str, ensure_ascii=False))
        super().log(nivel, evento, **campos)


def _error() -> type[Exception]:
    clase = getattr(compuerta_arm, "ConsultaNoAutorizada", None)
    assert isinstance(clase, type) and issubclass(clase, Exception), "la compuerta del ARM no exporta ConsultaNoAutorizada"
    return clase


def _consultar(servicio: ArmJarvisService, actor: Any, ids: list[str]) -> Any:
    metodo = getattr(servicio, "nombres_vendedores", None)
    assert callable(metodo), "ArmJarvisService no tiene nombres_vendedores"
    return metodo(actor, ids)


def _servicio(observabilidad: Any = None) -> tuple[ArmJarvisService, str, str]:
    servicio = ArmJarvisService(observabilidad=observabilidad, reloj=lambda: date(2026, 11, 20))
    activo = servicio.registrar_vendedor(telefono_token=f"tel_{uuid.uuid4().hex[:6]}", nombre=NOMBRE_ACTIVO)
    inactivo = servicio.registrar_vendedor(
        telefono_token=f"tel_{uuid.uuid4().hex[:6]}", nombre=NOMBRE_INACTIVO, activo=False
    )
    return servicio, activo.vendedor_id, inactivo.vendedor_id


@pytest.mark.parametrize("rol", ["lider", "administrador"])
def test_r1_lider(rol: str) -> None:
    servicio, activo, _ = _servicio()
    assert _consultar(servicio, _Actor(rol), [activo]) == {activo: NOMBRE_ACTIVO}


@pytest.mark.parametrize("rol", ["vendedor", "gestor", "anfitrion", "huesped_activo", "sistema", ""])
def test_r1_vendedor(rol: str) -> None:
    servicio, activo, _ = _servicio()
    error = _error()
    with pytest.raises(error) as capturado:
        _consultar(servicio, _Actor(rol), [activo])
    assert getattr(capturado.value, "mensaje_usuario", None) == MENSAJE
    assert NOMBRE_ACTIVO not in str(capturado.value) and NOMBRE_ACTIVO not in repr(vars(capturado.value))


@pytest.mark.parametrize("actor", [_ActorSinRol(), _Actor(None)], ids=["sin_atributo", "rol_none"])
def test_r1_sin_rol(actor: Any) -> None:
    servicio, activo, _ = _servicio()
    with pytest.raises(_error()):
        _consultar(servicio, actor, [activo])


def test_r2_inactivo_y_desconocido() -> None:
    servicio, activo, inactivo = _servicio()
    vacio = servicio.registrar_vendedor(telefono_token=f"tel_{uuid.uuid4().hex[:6]}", nombre="").vendedor_id
    resultado = _consultar(servicio, _Actor("lider"), [activo, inactivo, "vend_desconocido", vacio])
    assert resultado == {activo: NOMBRE_ACTIVO, inactivo: NOMBRE_INACTIVO}


def test_r3_log_sin_nombre(capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture) -> None:
    observabilidad = _ObservabilidadReal()
    servicio, activo, inactivo = _servicio(observabilidad)
    assert _consultar(servicio, _Actor("lider"), [activo, inactivo]) == {activo: NOMBRE_ACTIVO, inactivo: NOMBRE_INACTIVO}
    with pytest.raises(_error()):
        _consultar(servicio, _Actor("vendedor"), [activo, inactivo])
    salida = capsys.readouterr()
    emitido = "\n".join([*observabilidad.emitidos, salida.out, salida.err, caplog.text])
    for nombre in (NOMBRE_ACTIVO, NOMBRE_INACTIVO):
        assert nombre not in emitido, "un nombre de vendedor quedó en lo emitido"


def test_r4_csv() -> None:
    servicio, activo, _ = _servicio()

    class _Mensaje:
        remitente = servicio.repositorio.obtener_vendedor_por_id(activo).telefono_token
        texto = "vendí Domo Bosque por 500 a Juan el 05 de noviembre"
        mensaje_id = f"m_{uuid.uuid4().hex[:6]}"

    servicio.procesar(_Mensaje())
    ventas = servicio.listar(vendedor_id=activo)
    assert len(ventas) == 1
    servicio.validar(ventas[0].venta_id, _Actor("lider"))
    csv_ventas = servicio.exportar_ventas_csv("2026-11")
    assert activo in csv_ventas, "el período no tiene la venta que se quería exportar"
    assert NOMBRE_ACTIVO not in csv_ventas
    assert servicio.exportar_csv("2026-11") == CSV_TABLERO_ANTES, "exportar_csv cambió"
