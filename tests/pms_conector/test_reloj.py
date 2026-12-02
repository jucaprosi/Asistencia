# ¤pms-conector
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-436: reloj inyectable en el PMS (RF-PMS-07, RF-PMS-08)."""
from __future__ import annotations

import importlib
import inspect
from datetime import date, datetime, timedelta, timezone

from features.pms_conector.fake_internal import FakePMS
from features.pms_conector.plataforma_internal import PlataformaPMS
from features.pms_conector.pms_conector_service import PMSConectorService
from features.pms_conector.tipos import Incidencia

HOY = date(2031, 3, 15)
PROPIEDAD = "glamping_imbabura"


# ¤pms-conector
def _reloj() -> date:
    return HOY


# ¤pms-conector
def _exigir_reloj() -> None:
    for clase in (PMSConectorService, PlataformaPMS, FakePMS):
        assert "reloj" in inspect.signature(clase.__init__).parameters, f"{clase.__name__}: falta el parámetro reloj"


# ¤pms-conector
def _incidencia() -> Incidencia:
    return Incidencia(
        incidencia_id="", propiedad_id=PROPIEDAD, unidad_id="domo_lago", reserva_codigo=None,
        categoria="limpieza", prioridad="media", descripcion_token="Falta toalla", estado="abierta", gestor_id=None,
    )


# ¤pms-conector
def _ofrecidas(conector, desde: date, hasta: date) -> list:
    return [u.unidad_id for u in conector.consultar_disponibilidad(PROPIEDAD, desde, hasta, huespedes=2).unidades]


# ¤pms-conector
def _tarea(conector) -> str:
    return conector.registrar_tarea_housekeeping(
        PROPIEDAD, "domo_lago", fecha=HOY + timedelta(days=1), nota="Limpieza", clave_idempotencia="idemp_hk_reloj"
    )


# ¤pms-conector
def test_r1_firmas() -> None:
    _exigir_reloj()
    anteriores_por_clase = {
        PMSConectorService: ["self", "config", "observabilidad", "conector", "conexion"],
        PlataformaPMS: ["self", "conexion", "anfitriones_unidades"],
        FakePMS: ["self", "latencia_s"],
    }
    for clase, anteriores in anteriores_por_clase.items():
        parametros = inspect.signature(clase.__init__).parameters
        assert list(parametros)[: len(anteriores)] == anteriores, clase.__name__
        assert parametros["reloj"].kind is inspect.Parameter.KEYWORD_ONLY, clase.__name__
        assert parametros["reloj"].default is None, clase.__name__


# ¤pms-conector
def test_r2_plataforma_recibe_el_reloj() -> None:
    _exigir_reloj()
    servicio = PMSConectorService(config={"proveedor": "plataforma"}, reloj=_reloj)
    assert "domo_lago" in _ofrecidas(servicio, date(2031, 3, 25), date(2031, 3, 27))


# ¤pms-conector
def test_r2_fake_recibe_el_reloj() -> None:
    _exigir_reloj()
    config = {"proveedor": "fake", "escrituras_habilitadas": {"registrar_incidencia": True}}
    servicio = PMSConectorService(config=config, reloj=_reloj)
    creada = servicio.registrar_incidencia(_incidencia(), clave_idempotencia="idemp_inc_reloj")
    assert creada.incidencia_id.startswith("I-2031-")


# ¤pms-conector
def test_r3_siembra_desde_el_reloj() -> None:
    _exigir_reloj()
    conector = PlataformaPMS(reloj=_reloj)
    assert "domo_lago" in _ofrecidas(conector, HOY, HOY + timedelta(days=1))
    assert "domo_lago" not in _ofrecidas(conector, HOY - timedelta(days=1), HOY)


# ¤pms-conector
def test_r4_incidencia_plataforma() -> None:
    _exigir_reloj()
    creada = PlataformaPMS(reloj=_reloj).registrar_incidencia(_incidencia(), clave_idempotencia="idemp_inc_reloj")
    assert creada.incidencia_id.startswith("I-2031-")


# ¤pms-conector
def test_r4_housekeeping_plataforma() -> None:
    _exigir_reloj()
    assert _tarea(PlataformaPMS(reloj=_reloj)).startswith("HK-2031-")


# ¤pms-conector
def test_r4_reserva_fake() -> None:
    _exigir_reloj()
    reserva = FakePMS(reloj=_reloj).crear_reserva_preliminar(
        PROPIEDAD, "domo_lago", HOY + timedelta(days=10), HOY + timedelta(days=12), 2, "tok_reloj", "idemp_res_reloj"
    )
    assert reserva.codigo.startswith("RES-2031-")


# ¤pms-conector
def test_r4_incidencia_fake() -> None:
    _exigir_reloj()
    creada = FakePMS(reloj=_reloj).registrar_incidencia(_incidencia(), clave_idempotencia="idemp_inc_reloj")
    assert creada.incidencia_id.startswith("I-2031-")


# ¤pms-conector
def test_r4_housekeeping_fake() -> None:
    _exigir_reloj()
    assert _tarea(FakePMS(reloj=_reloj)).startswith("HK-2031-")


# ¤pms-conector
def test_r6_fecha_de_ecuador() -> None:
    _exigir_reloj()
    modulo = importlib.import_module("features.pms_conector.plataforma_internal")
    hoy_ecuador = getattr(modulo, "_hoy_ecuador", None)
    assert hoy_ecuador is not None, "falta _hoy_ecuador"
    assert hoy_ecuador(datetime(2031, 2, 1, 3, 0, tzinfo=timezone.utc)) == date(2031, 1, 31)


# ¤pms-conector
def test_r6_defecto_ecuador() -> None:
    _exigir_reloj()
    modulo = importlib.import_module("features.pms_conector.plataforma_internal")
    hoy_ecuador = getattr(modulo, "_hoy_ecuador", None)
    assert hoy_ecuador is not None, "falta _hoy_ecuador"
    assert getattr(PlataformaPMS(), "_reloj", None) is hoy_ecuador
    assert getattr(FakePMS(), "_reloj", None) is hoy_ecuador
