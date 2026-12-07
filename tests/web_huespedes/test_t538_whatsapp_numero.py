# ¤web-huespedes
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-538: el número de WhatsApp público y la sal de la IP llegan por configuración y nunca son inventados.

Cada prueba fija o retira ``WEB_WHATSAPP_NUMERO`` y ``WEB_IP_HMAC_SECRET`` con ``monkeypatch``: el YAML real
las lee como ``${VAR:-}``.
"""
from __future__ import annotations

import ast
import inspect
import re
from typing import Any

import pytest

from features.web_huespedes import web_huespedes_service as modulo
from features.web_huespedes.web_huespedes_service import ErrorWebHuespedes, WebHuespedesService, cargar_config

NUMERO = "593987650001"
TEXTO_NO_CONFIGURADO = "El contacto por WhatsApp no está disponible en este momento. Inténtalo más tarde."
IP = "203.0.113.7"


class _Observabilidad:
    def __init__(self) -> None:
        self.eventos: list[tuple[str, str, dict[str, Any]]] = []

    def log(self, nivel: str, evento: str, **campos: Any) -> None:
        self.eventos.append((nivel, evento, campos))


class _Repositorio(modulo.RepositorioWeb):
    def __init__(self) -> None:
        super().__init__()
        self.enlaces_guardados = 0

    def guardar_enlace(self, *args: Any, **kwargs: Any) -> Any:
        self.enlaces_guardados += 1
        return super().guardar_enlace(*args, **kwargs)


def _servicio(**kwargs: Any) -> WebHuespedesService:
    return WebHuespedesService(dict(cargar_config()), **kwargs)


def test_r1_por_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("WEB_WHATSAPP_NUMERO", f"+{NUMERO}")
    enlace = _servicio().crear_enlace_contacto("EJ-01")
    assert enlace.startswith(f"https://wa.me/{NUMERO}?text="), enlace


def test_r2_falla_cerrada(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WEB_WHATSAPP_NUMERO", raising=False)
    observabilidad = _Observabilidad()
    repositorio = _Repositorio()
    servicio = _servicio(observabilidad=observabilidad, repositorio=repositorio)
    with pytest.raises(ErrorWebHuespedes) as error:
        servicio.crear_enlace_contacto("EJ-01")
    assert error.value.codigo == "contacto_no_configurado"
    assert error.value.mensaje_usuario == TEXTO_NO_CONFIGURADO
    assert repositorio.enlaces_guardados == 0, "guardó un enlace sin número al que mandarlo"
    assert [e for _, e, _ in observabilidad.eventos if e == "web_contacto_creado"] == []


def _defectos_de_resolver(fuente: str) -> dict[str, list[str]]:
    """Por cada asignación ``self._x = _resolver_valor_config(…, defecto)``, los defectos literales no vacíos."""
    encontrados: dict[str, list[str]] = {}
    for nodo in ast.walk(ast.parse(fuente)):
        if not isinstance(nodo, ast.Call) or getattr(nodo.func, "id", None) != "_resolver_valor_config":
            continue
        defectos = [a for a in nodo.args[1:]] + [k.value for k in nodo.keywords if k.arg == "defecto"]
        literales = [d.value for d in defectos if isinstance(d, ast.Constant) and isinstance(d.value, str) and d.value]
        origen = ast.unparse(nodo.args[0]) if nodo.args else ""
        encontrados.setdefault(origen, []).extend(literales)
    return encontrados


def test_r3_sin_literal() -> None:
    fuente = inspect.getsource(modulo)
    assert not re.search(r"\+?5939\d{8}", fuente), "el servicio contiene un número de teléfono"
    assert "glamping_default_ip_salt_2026" not in fuente, "el servicio conserva la sal por defecto"
    constructor = inspect.getsource(WebHuespedesService.__init__)
    defectos = _defectos_de_resolver(inspect.cleandoc("\n" + constructor))
    sospechosos = {o: d for o, d in defectos.items() if d and ("whatsapp" in o or "hmac" in o or "secreto" in o)}
    assert sospechosos == {}, f"defectos literales para whatsapp_numero o ip_hmac_secreto: {sospechosos}"


def test_r4_sin_sal_conocida(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("WEB_IP_HMAC_SECRET", raising=False)
    uno, otro = _servicio(), _servicio()
    sal_efimera = getattr(uno, "sal_ip_efimera", None)
    assert callable(sal_efimera), "falta WebHuespedesService.sal_ip_efimera()"
    assert uno.sal_ip_efimera() is True and otro.sal_ip_efimera() is True
    assert uno.verificar_limite_ip(IP)[2] != otro.verificar_limite_ip(IP)[2], "sin secreto, la sal es la misma en dos instancias"

    monkeypatch.setenv("WEB_IP_HMAC_SECRET", "secreto_t538")
    uno, otro = _servicio(), _servicio()
    assert uno.sal_ip_efimera() is False and otro.sal_ip_efimera() is False
    permitido, conteo, huella = uno.verificar_limite_ip(IP)
    assert (permitido, conteo) == (True, 1)
    assert huella == otro.verificar_limite_ip(IP)[2], "con secreto, dos instancias dan hashes distintos"
    assert re.fullmatch(r"[0-9a-f]{64}", huella), huella
