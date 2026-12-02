# ¤panel-operativo
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-437: el panel deja de fijar períodos de 2026 (RF-PAN-04, RF-PAN-05)."""
from __future__ import annotations

import ast
import importlib
import inspect
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.panel_operativo.bff_internal import crear_app_panel
from features.panel_operativo.panel_operativo_service import PanelOperativoService, cargar_config
from features.panel_operativo.tipos import Sesion
from tests.conftest import RAIZ
from tests.panel_operativo.dobles import (
    DobleAnfitrionesService,
    DobleArmJarvisService,
    DobleCanalWhatsappService,
    DobleComisionesService,
    DobleSeguridadService,
)

HOY = date(2031, 1, 15)


# ¤panel-operativo
class _ComisionesEspia(DobleComisionesService):
    def __init__(self) -> None:
        super().__init__()
        self.exportados: list = []

    def exportar(self, periodo_id: str, formato: str) -> bytes:
        self.exportados.append(periodo_id)
        return super().exportar(periodo_id, formato)


# ¤panel-operativo
def _exigir_reloj() -> None:
    assert "reloj" in inspect.signature(PanelOperativoService.__init__).parameters, "falta el parámetro reloj"


# ¤panel-operativo
def _armar(**extra):
    canal = DobleCanalWhatsappService()
    comisiones = _ComisionesEspia()
    servicio = PanelOperativoService(
        dict(cargar_config()), seguridad=DobleSeguridadService(), canal=canal, comisiones=comisiones,
        arm=DobleArmJarvisService(comisiones=comisiones, canal=canal), anfitriones=DobleAnfitrionesService(),
        **extra,
    )
    return servicio, canal, comisiones


# ¤panel-operativo
def _con_reloj():
    _exigir_reloj()
    return _armar(reloj=lambda: HOY)


# ¤panel-operativo
def _sesion(rol: str = "lider") -> Sesion:
    return Sesion("usr_reloj", rol, (), datetime.now(timezone.utc) + timedelta(hours=1), "csrf")


# ¤panel-operativo
def test_r1_firma() -> None:
    _exigir_reloj()
    parametros = inspect.signature(PanelOperativoService.__init__).parameters
    anteriores = [
        "self",
        "config",
        "seguridad",
        "arm",
        "comisiones",
        "agente",
        "canal",
        "crm",
        "pms",
        "conocimiento",
        "observabilidad",
        "anfitriones",
        "persistencia",
        "webpush_sender",
    ]
    assert list(parametros)[: len(anteriores)] == anteriores
    assert parametros["reloj"].kind is inspect.Parameter.KEYWORD_ONLY
    assert parametros["reloj"].default is None


# ¤panel-operativo
def test_r2_tablero() -> None:
    servicio, _, _ = _con_reloj()
    assert servicio.tablero_comisiones(_sesion())["periodo_id"] == "2031-01"


# ¤panel-operativo
def test_r2_estado_y_resumen() -> None:
    servicio, _, _ = _con_reloj()
    assert servicio.estado_cuenta_vendedor(_sesion(), "usr_vendedor_juan")["periodo_id"] == "2031-01"
    assert servicio.resumen_cierre(_sesion())["periodo_id"] == "2031-01"


# ¤panel-operativo
def test_r2_exportacion() -> None:
    servicio, _, comisiones = _con_reloj()
    servicio.exportar_periodo(_sesion(), "")
    assert comisiones.exportados == ["2031-01"]


# ¤panel-operativo
def test_r2_bff() -> None:
    servicio, canal, _ = _con_reloj()
    cliente = TestClient(crear_app_panel(servicio))
    servicio.solicitar_codigo("lider@glamping.ec")
    codigo = canal.plantillas_enviadas[-1][1].variables[0]
    assert cliente.post("/panel/api/sesion", json={"correo": "lider@glamping.ec", "codigo": codigo}).status_code == 200
    tablero = cliente.get("/panel/api/comisiones/tablero")
    assert tablero.status_code == 200
    assert tablero.json()["periodo_id"] == "2031-01"
    estado = cliente.get("/panel/api/comisiones/vendedores/usr_vendedor_juan/estado_cuenta")
    assert estado.status_code == 200
    assert estado.json()["periodo_id"] == "2031-01"


# ¤panel-operativo
def test_r3_serie_cruza_el_anio() -> None:
    servicio, _, _ = _con_reloj()
    serie = servicio.tablero_comisiones(_sesion(), "2031-01")["ventas_por_mes"]
    assert [punto["mes"] for punto in serie] == ["2030-11", "2030-12", "2031-01"]


# ¤panel-operativo
def test_r4_confirmacion_exacta() -> None:
    servicio, _, comisiones = _con_reloj()
    modulo = importlib.import_module("features.panel_operativo.panel_operativo_service")
    with pytest.raises(modulo.ErrorPanel) as error:
        servicio.cerrar_periodo(_sesion(), "2031-01", "OCT-2026")
    assert error.value.codigo == "confirmacion_invalida"
    assert not comisiones.periodos_cerrados


# ¤panel-operativo
def test_r5_semillas() -> None:
    servicio, _, _ = _con_reloj()
    assert servicio._estados_cuenta_anfitrion["ec_octubre"]["periodo"] == "2031-01"
    assert servicio._estados_cuenta_anfitrion["ec_vencido"]["periodo"] == "2030-12"
    assert servicio._reglas_comision["regla_depa"][0].vigencia_desde == "2031-01-01"
    nueva = servicio.crear_regla_comision(_sesion("administrador"), {"regla_id": "regla_reloj"})
    assert nueva.vigencia_desde == "2031-01-15"


# ¤panel-operativo
def test_r5_sin_fechas_fijas() -> None:
    _exigir_reloj()
    for nombre in ("panel_operativo_service.py", "bff_internal.py"):
        ruta = Path(RAIZ) / "features" / "panel_operativo" / nombre
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
        hallazgos = []
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Call) and ast.unparse(nodo.func).endswith("date.today"):
                hallazgos.append((nodo.lineno, "date.today()"))
            if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str) and re.search(r"\b20\d{2}-\d{2}", nodo.value):
                hallazgos.append((nodo.lineno, nodo.value[:40]))
        assert hallazgos == [], f"{nombre}: {hallazgos}"


# ¤panel-operativo
def test_r6_fecha_de_ecuador() -> None:
    _exigir_reloj()
    modulo = importlib.import_module("features.panel_operativo.panel_operativo_service")
    hoy_ecuador = getattr(modulo, "_hoy_ecuador", None)
    assert hoy_ecuador is not None, "falta _hoy_ecuador"
    assert hoy_ecuador(datetime(2031, 2, 1, 3, 0, tzinfo=timezone.utc)) == date(2031, 1, 31)


# ¤panel-operativo
def test_r6_defecto_ecuador() -> None:
    _exigir_reloj()
    modulo = importlib.import_module("features.panel_operativo.panel_operativo_service")
    hoy_ecuador = getattr(modulo, "_hoy_ecuador", None)
    assert hoy_ecuador is not None, "falta _hoy_ecuador"
    servicio, _, _ = _armar()
    assert getattr(servicio, "_reloj", None) is hoy_ecuador
