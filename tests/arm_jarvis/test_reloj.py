# ¤arm-jarvis
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-434: reloj inyectable en ARM Jarvis (RF-ARM-02, RF-ARM-07, RF-ARM-09)."""
from __future__ import annotations

import ast
import importlib
import inspect
from datetime import date, datetime, timezone
from pathlib import Path

from features.arm_jarvis.arm_jarvis_service import ArmJarvisService
from tests.conftest import RAIZ

HOY = date(2031, 3, 15)


# ¤arm-jarvis
class _Mensaje:
    def __init__(self, texto: str, mensaje_id: str) -> None:
        self.remitente = "tel_reloj"
        self.texto = texto
        self.mensaje_id = mensaje_id


# ¤arm-jarvis
class _Lider:
    sujeto_id = "lider_reloj"
    rol = "lider"


# ¤arm-jarvis
def _exigir_reloj() -> None:
    assert "reloj" in inspect.signature(ArmJarvisService.__init__).parameters, "falta el parámetro reloj"


# ¤arm-jarvis
def _lider_internal():
    return importlib.import_module("features.arm_jarvis.asistente_lider_internal")


# ¤arm-jarvis
def _servicio(nombre: str = "Ana Ruiz"):
    _exigir_reloj()
    servicio = ArmJarvisService(reloj=lambda: HOY)
    vendedor = servicio.registrar_vendedor(telefono_token="tel_reloj", nombre=nombre)
    return servicio, vendedor


# ¤arm-jarvis
def test_r1_firma() -> None:
    _exigir_reloj()
    parametros = inspect.signature(ArmJarvisService.__init__).parameters
    anteriores = [
        "self",
        "config",
        "seguridad",
        "comisiones",
        "crm",
        "canal",
        "observabilidad",
        "conexion",
    ]
    assert list(parametros)[: len(anteriores)] == anteriores
    assert parametros["reloj"].kind is inspect.Parameter.KEYWORD_ONLY
    assert parametros["reloj"].default is None


# ¤arm-jarvis
def test_r2_la_venta_usa_el_reloj() -> None:
    servicio, vendedor = _servicio()
    servicio.procesar(_Mensaje("vendí Domo Lago por 1000 a cliente VIP", "m_r2"))
    venta = servicio.listar(vendedor_id=vendedor.vendedor_id)[0]
    assert venta.extraida.fecha_venta == HOY
    assert venta.ticket.startswith("V-2031-")


# ¤arm-jarvis
def test_r3_periodo_por_defecto() -> None:
    servicio, vendedor = _servicio()
    assert servicio.consultar_comision_propia(vendedor.vendedor_id).periodo == "2031-03"


# ¤arm-jarvis
def test_r3_consulta_por_mensaje() -> None:
    servicio, _ = _servicio()
    respuesta = servicio.procesar(_Mensaje("¿cuánto llevo ganado este mes?", "m_r3"))
    assert "(2031-03)" in respuesta


# ¤arm-jarvis
def test_r3_consulta_del_lider() -> None:
    servicio, _ = _servicio(nombre="Carlos Gómez")
    respuesta = servicio.preguntar_jarvis(_Lider(), "¿cuánto vendió Carlos en septiembre?")
    assert "2031-09" in respuesta


# ¤arm-jarvis
def test_r4_sin_today() -> None:
    _exigir_reloj()
    for nombre in ("arm_jarvis_service.py", "asistente_lider_internal.py"):
        ruta = Path(RAIZ) / "features" / "arm_jarvis" / nombre
        arbol = ast.parse(ruta.read_text(encoding="utf-8"))
        llamadas = [
            nodo.lineno for nodo in ast.walk(arbol)
            if isinstance(nodo, ast.Call) and ast.unparse(nodo.func).endswith("date.today")
        ]
        assert llamadas == [], f"{nombre}: date.today() en las líneas {llamadas}"


# ¤arm-jarvis
def test_r5_fecha_de_ecuador() -> None:
    _exigir_reloj()
    hoy_ecuador = getattr(_lider_internal(), "_hoy_ecuador", None)
    assert hoy_ecuador is not None, "falta _hoy_ecuador"
    assert hoy_ecuador(datetime(2031, 2, 1, 3, 0, tzinfo=timezone.utc)) == date(2031, 1, 31)


# ¤arm-jarvis
def test_r5_defecto_ecuador() -> None:
    _exigir_reloj()
    modulo = _lider_internal()
    hoy_ecuador = getattr(modulo, "_hoy_ecuador", None)
    assert hoy_ecuador is not None, "falta _hoy_ecuador"
    servicio = ArmJarvisService()
    assert getattr(servicio, "_reloj", None) is hoy_ecuador
    asistente = modulo.AsistenteLider(servicio.repositorio)
    assert getattr(asistente, "_reloj", None) is hoy_ecuador
