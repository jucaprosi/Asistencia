# ¤herramientas-mcp
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-435: reloj inyectable en el período por defecto de las herramientas (RF-MCP-09)."""
from __future__ import annotations

import importlib
import inspect
from datetime import date, datetime, timezone
from decimal import Decimal

from features.herramientas_glamping.herramientas_glamping_service import HerramientasGlampingService, cargar_config
from features.seguridad.tipos import Identidad, Rol
from tests.herramientas_glamping.test_contratos import DobleCRM, DoblePMS, DobleSeguridad, ResumenComisionFake


# ¤herramientas-mcp
class _ArmEspia:
    def __init__(self) -> None:
        self.periodos: list = []

    def consultar_comision_propia(self, vendedor_id: str, periodo: str | None = None) -> ResumenComisionFake:
        self.periodos.append(periodo)
        return ResumenComisionFake(vendedor_id, periodo or "", Decimal("0.00"), Decimal("0.00"), 0)


# ¤herramientas-mcp
def _exigir_reloj() -> None:
    assert "reloj" in inspect.signature(HerramientasGlampingService.__init__).parameters, "falta el parámetro reloj"


# ¤herramientas-mcp
def _construir(**extra) -> HerramientasGlampingService:
    return HerramientasGlampingService(
        config=dict(cargar_config()), seguridad=DobleSeguridad(), pms=DoblePMS(), conocimiento=None,
        crm=DobleCRM(), **extra,
    )


# ¤herramientas-mcp
def _internal():
    return importlib.import_module("features.herramientas_glamping.herramientas_internal")


# ¤herramientas-mcp
def test_r1_firma() -> None:
    _exigir_reloj()
    parametros = inspect.signature(HerramientasGlampingService.__init__).parameters
    anteriores = [
        "self",
        "config",
        "seguridad",
        "pms",
        "conocimiento",
        "crm",
        "arm",
        "comisiones",
        "anfitriones",
        "observabilidad",
    ]
    assert list(parametros)[: len(anteriores)] == anteriores
    assert parametros["reloj"].kind is inspect.Parameter.KEYWORD_ONLY
    assert parametros["reloj"].default is None


# ¤herramientas-mcp
def test_r2_la_compuerta_pasa_el_reloj() -> None:
    _exigir_reloj()
    arm = _ArmEspia()
    servicio = _construir(arm=arm, reloj=lambda: date(2031, 3, 15))
    identidad = Identidad(remitente_token="tel_vend_01", rol=Rol.VENDEDOR, sujeto_id="vendedor_01")
    servicio.ejecutar("consultar_comision_propia", {}, identidad=identidad, conversacion_id="conv_reloj")
    assert arm.periodos == ["2031-03"]


# ¤herramientas-mcp
def test_r4_fecha_de_ecuador() -> None:
    _exigir_reloj()
    hoy_ecuador = getattr(_internal(), "_hoy_ecuador", None)
    assert hoy_ecuador is not None, "falta _hoy_ecuador"
    assert hoy_ecuador(datetime(2031, 2, 1, 3, 0, tzinfo=timezone.utc)) == date(2031, 1, 31)


# ¤herramientas-mcp
def test_r4_defecto_ecuador() -> None:
    _exigir_reloj()
    hoy_ecuador = getattr(_internal(), "_hoy_ecuador", None)
    assert hoy_ecuador is not None, "falta _hoy_ecuador"
    servicio = _construir()
    assert getattr(servicio._ejecutor, "_reloj", None) is hoy_ecuador
