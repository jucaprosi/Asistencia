# ¤panel-operativo
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Árbitro de T-439 (RF-PAN-01): la sal de los códigos de acceso no está escrita en el código."""
from __future__ import annotations

import copy
import hashlib
import hmac
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from features.panel_operativo import sesiones_internal
from features.panel_operativo.panel_operativo_service import PanelOperativoService, cargar_config
from features.panel_operativo.persistencia_internal import PersistenciaPanel
from tests.conftest import RAIZ
from tests.panel_operativo.dobles import DobleCanalWhatsappService, DobleSeguridadService

CORREO = "gestor_a@glamping.ec"
USUARIO = "usr_gestor_a"
VALOR_A = "valor-de-prueba-a"
VALOR_B = "valor-de-prueba-b"
LITERAL_ANTIGUO = "panel_default_secret_salt_2026"
SIN_CLAVE = object()

# Cada proceso hijo pide un código con el mismo número y escribe el resumen que quedó guardado.
GUION_PROCESO = """
import secrets, sys
from tests.panel_operativo import test_sal_sesion as t
secrets.randbelow = lambda limite: 123456
valor = t.SIN_CLAVE if sys.argv[1] == "ausente" else ""
servicio, persistencia, canal = t._crear_servicio(valor)
codigo = t._pedir_codigo(servicio, canal)
assert codigo == "123456"
print(t._resumen_guardado(persistencia))
"""


# ¤panel-operativo
def _crear_servicio(
    valor: Any, persistencia: PersistenciaPanel | None = None
) -> tuple[PanelOperativoService, PersistenciaPanel, DobleCanalWhatsappService]:
    config = copy.deepcopy(dict(cargar_config()))
    sesion = dict(config.get("sesion", {}))
    sesion.pop("secreto", None)
    if valor is not SIN_CLAVE:
        sesion["secreto"] = valor
    config["sesion"] = sesion
    persistencia = persistencia or PersistenciaPanel()
    canal = DobleCanalWhatsappService()
    servicio = PanelOperativoService(config, seguridad=DobleSeguridadService(), canal=canal, persistencia=persistencia)
    return servicio, persistencia, canal


# ¤panel-operativo
def _pedir_codigo(servicio: PanelOperativoService, canal: DobleCanalWhatsappService) -> str:
    servicio.solicitar_codigo(CORREO)
    return canal.plantillas_enviadas[-1][1].variables[0]


# ¤panel-operativo
def _resumen_guardado(persistencia: PersistenciaPanel) -> str:
    registro = persistencia.obtener_codigo_activo(USUARIO)
    assert registro is not None, "no quedó ningún código guardado"
    return registro["codigo_hash"]


# ¤panel-operativo
def _hmac_hex(clave: str, codigo: str) -> str:
    return hmac.new(clave.encode("utf-8"), codigo.encode("utf-8"), hashlib.sha256).hexdigest()


# ¤panel-operativo
def _sal_efimera(servicio: PanelOperativoService) -> Any:
    metodo = getattr(servicio, "sesion_con_sal_efimera", None)
    assert callable(metodo), "falta PanelOperativoService.sesion_con_sal_efimera()"
    return metodo()


# ¤panel-operativo
def _verificar(servicio: PanelOperativoService, codigo: str) -> tuple[Any, str]:
    """Devuelve (resultado de iniciar_sesion, "") o (None, código de error)."""
    try:
        return servicio.iniciar_sesion(CORREO, codigo), ""
    except Exception as error:  # el tipo ErrorSesion es privado de la sala
        return None, str(getattr(error, "codigo", type(error).__name__))


# ¤panel-operativo
def test_r3_hmac() -> None:
    servicio, persistencia, canal = _crear_servicio(VALOR_A)
    codigo = _pedir_codigo(servicio, canal)
    assert _resumen_guardado(persistencia) == _hmac_hex(VALOR_A, codigo), "el resumen no es HMAC-SHA256(clave, código)"


# ¤panel-operativo
def test_r2_sin_literal() -> None:
    servicio, persistencia, canal = _crear_servicio(SIN_CLAVE)
    codigo = _pedir_codigo(servicio, canal)
    assert _resumen_guardado(persistencia) != _hmac_hex(LITERAL_ANTIGUO, codigo), "sin clave se usa el literal antiguo"
    fuente = Path(sesiones_internal.__file__).read_text(encoding="utf-8")
    assert LITERAL_ANTIGUO not in fuente, "sesiones_internal.py todavía contiene la sal escrita"


# ¤panel-operativo
def test_r1_vacio() -> None:
    servicio, persistencia, canal = _crear_servicio("")
    codigo = _pedir_codigo(servicio, canal)
    resumen = _resumen_guardado(persistencia)
    assert resumen != _hmac_hex("", codigo), "con secreto vacío se usa HMAC con clave vacía"
    assert resumen != hashlib.sha256(f"{codigo}:".encode("utf-8")).hexdigest(), "con secreto vacío la sal es vacía"


# ¤panel-operativo
def test_r1_espacios_y_none() -> None:
    for valor in ("   ", " \t\n ", None, "", SIN_CLAVE):
        servicio, _, _ = _crear_servicio(valor)
        etiqueta = "clave ausente" if valor is SIN_CLAVE else repr(valor)
        assert _sal_efimera(servicio) is True, f"no se aplicó la sal efímera con {etiqueta}"


# ¤panel-operativo
def test_r1_por_proceso() -> None:
    entorno = {k: v for k, v in os.environ.items() if k not in ("DATABASE_URL", "GLAMPING_SUITE_POSTGRES")}
    entorno["PYTHONDONTWRITEBYTECODE"] = "1"
    entorno["PYTHONIOENCODING"] = "utf-8"
    for modo in ("ausente", "vacio"):
        resumenes = []
        for _ in range(2):
            proceso = subprocess.run(
                [sys.executable, "-B", "-c", GUION_PROCESO, modo],
                cwd=RAIZ, env=entorno, capture_output=True, text=True, encoding="utf-8", timeout=120,
            )
            assert proceso.returncode == 0, proceso.stderr
            resumenes.append(proceso.stdout.strip().splitlines()[-1])
        assert resumenes[0] != resumenes[1], f"dos procesos sin secreto ({modo}) comparten clave"


# ¤panel-operativo
def test_r5_con_secreto() -> None:
    servicio, _, _ = _crear_servicio(VALOR_A)
    assert _sal_efimera(servicio) is False, "con secreto configurado no hay sal efímera"


# ¤panel-operativo
def test_r4_comparacion(monkeypatch: pytest.MonkeyPatch) -> None:
    servicio, persistencia, canal = _crear_servicio(VALOR_A)
    codigo = _pedir_codigo(servicio, canal)
    guardado = _resumen_guardado(persistencia)
    original = hmac.compare_digest
    llamadas: list[tuple[Any, Any]] = []

    def espia(a: Any, b: Any) -> bool:
        llamadas.append((a, b))
        return original(a, b)

    monkeypatch.setattr(hmac, "compare_digest", espia)
    if getattr(sesiones_internal, "compare_digest", None) is original:
        monkeypatch.setattr(sesiones_internal, "compare_digest", espia)

    erroneo = f"{(int(codigo) + 1) % 10 ** len(codigo):0{len(codigo)}d}"
    resultado, error = _verificar(servicio, erroneo)
    assert resultado is None and error == "codigo_invalido"
    formas = (guardado, guardado.encode("ascii"), bytes.fromhex(guardado))
    assert any(valor in formas for par in llamadas for valor in par), "la comparación del resumen no pasa por hmac.compare_digest"
    resultado, error = _verificar(servicio, codigo)
    assert resultado is not None, error


# ¤panel-operativo
def test_r6_sesiones_intactas() -> None:
    primero, persistencia, canal = _crear_servicio(VALOR_A)
    assert callable(getattr(primero, "sesion_con_sal_efimera", None)), "falta sesion_con_sal_efimera()"
    resultado, error = _verificar(primero, _pedir_codigo(primero, canal))
    assert resultado is not None, error
    _, cookie = resultado
    assert persistencia.obtener_sesion(hashlib.sha256(cookie.encode("utf-8")).hexdigest()) is not None, (
        "cambió el resumen del token de sesión"
    )
    segundo, _, _ = _crear_servicio(VALOR_B, persistencia)
    try:
        sesion = segundo.validar_sesion(cookie)
    except Exception as fallo:
        raise AssertionError(f"la sesión abierta dejó de valer con otro secreto: {fallo}") from None
    assert sesion.usuario_id == USUARIO


# ¤panel-operativo
def test_r1_una_vez_por_proceso() -> None:
    primero, persistencia, canal = _crear_servicio(SIN_CLAVE)
    segundo, _, _ = _crear_servicio("", persistencia)
    assert _sal_efimera(primero) is True and _sal_efimera(segundo) is True
    codigo = _pedir_codigo(primero, canal)
    resultado, error = _verificar(segundo, codigo)
    assert resultado is not None, f"el código pedido en un gestor no se verifica en el otro: {error}"
