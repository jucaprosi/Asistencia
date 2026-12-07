# ¤arm-jarvis
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-543: el notificador del ARM no da por enviado un mensaje que el canal no envió.

Los canales de la prueba devuelven lo que cada caso necesita; la venta y el vendedor son objetos con los atributos
que lee el notificador. El evento ``NOTIFICACION_FALLIDA`` se mira en ``caplog``.
"""
from __future__ import annotations

import ast
import logging
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable

import pytest

from features.arm_jarvis.notificador_internal import NotificadorVendedor

TELEFONO = "+593990000001"
MOTIVO = "Foto ilegible"
TEXTO_EXCEPCION = f"fallo hacia {TELEFONO} con motivo secreto"
CLAVES_EVENTO = {"evento", "venta_id", "tipo", "ticket", "error", "error_clase"}
CODIGOS = {"sin_resultado", "estado_failed", "estado_desconocido", "canal_sin_envio", "excepcion"}
LOGGER = "features.arm_jarvis.notificador"
SALA = Path(__file__).resolve().parents[2] / "features" / "arm_jarvis"

VENTA = SimpleNamespace(
    venta_id="venta-t543",
    ticket="V-2026-0543",
    comision_fijada=Decimal("30"),
    extraida=SimpleNamespace(producto="Domo Lago"),
)
VENDEDOR = SimpleNamespace(vendedor_id="vend-t543", telefono_token=TELEFONO, nombre="Diana")


class _Canal:
    """Canal con ``enviar`` y ``enviar_plantilla`` que devuelven (o lanzan) lo que diga ``respuesta``."""

    def __init__(self, respuesta: Callable[[], Any]) -> None:
        self._respuesta = respuesta
        self.llamadas: list[str] = []

    def enviar(self, destinatario: str, texto: str, *, nombre: str | None = None) -> Any:
        self.llamadas.append("enviar")
        return self._respuesta()

    def enviar_plantilla(self, destinatario: str, plantilla: str, parametros: Any) -> Any:
        self.llamadas.append("enviar_plantilla")
        return self._respuesta()


class _CanalSinEnvio:
    pass


def _resultado(**atributos: Any) -> Callable[[], Any]:
    return lambda: SimpleNamespace(mensaje_id="wamid.t543", **atributos)


def _lanza() -> Any:
    raise RuntimeError(TEXTO_EXCEPCION)


def _notificar(canal: Any, tipo: str, fuera_de_ventana: bool = False) -> tuple[bool, NotificadorVendedor]:
    notificador = NotificadorVendedor(canal)
    if tipo == "validacion":
        ok = notificador.notificar_validacion(VENTA, VENDEDOR, fuera_de_ventana_24h=fuera_de_ventana)
    else:
        ok = notificador.notificar_rechazo(VENTA, VENDEDOR, MOTIVO, fuera_de_ventana_24h=fuera_de_ventana)
    return ok, notificador


TIPOS = ("validacion", "rechazo")


@pytest.mark.parametrize("tipo", TIPOS)
@pytest.mark.parametrize("estado", ["sent", "delivered", "read"])
@pytest.mark.parametrize("fuera_de_ventana", [False, True])
def test_r1_confirmado(tipo: str, estado: str, fuera_de_ventana: bool) -> None:
    ok, notificador = _notificar(_Canal(_resultado(estado=estado)), tipo, fuera_de_ventana)
    assert ok is True and notificador.notificaciones_fallidas == []


def _exigir_fallo(ok: bool, notificador: NotificadorVendedor, tipo: str, codigo: str) -> dict[str, Any]:
    assert ok is False, f"{tipo}: se dio por enviado ({codigo})"
    assert len(notificador.notificaciones_fallidas) == 1, notificador.notificaciones_fallidas
    entrada = notificador.notificaciones_fallidas[0]
    assert (entrada.get("venta_id"), entrada.get("vendedor_id"), entrada.get("tipo")) == (
        VENTA.venta_id, VENDEDOR.vendedor_id, tipo,
    ), entrada
    assert entrada.get("error") == codigo, entrada
    if tipo == "rechazo":
        assert entrada.get("motivo") == MOTIVO, entrada
    return entrada


@pytest.mark.parametrize("tipo", TIPOS)
def test_r2_sin_resultado(tipo: str) -> None:
    ok, notificador = _notificar(_Canal(lambda: None), tipo)
    _exigir_fallo(ok, notificador, tipo, "sin_resultado")


@pytest.mark.parametrize("tipo", TIPOS)
@pytest.mark.parametrize(
    ("respuesta", "codigo"),
    [
        (_resultado(estado="failed"), "estado_failed"),
        (_resultado(estado="otro"), "estado_desconocido"),
        (_resultado(), "estado_desconocido"),
    ],
    ids=["failed", "otro", "sin_estado"],
)
def test_r2_failed_y_desconocido(tipo: str, respuesta: Callable[[], Any], codigo: str) -> None:
    ok, notificador = _notificar(_Canal(respuesta), tipo)
    _exigir_fallo(ok, notificador, tipo, codigo)


@pytest.mark.parametrize("tipo", TIPOS)
def test_r2_plantilla_failed(tipo: str) -> None:
    canal = _Canal(_resultado(estado="failed"))
    ok, notificador = _notificar(canal, tipo, fuera_de_ventana=True)
    assert canal.llamadas == ["enviar_plantilla"], canal.llamadas
    _exigir_fallo(ok, notificador, tipo, "estado_failed")


@pytest.mark.parametrize("tipo", TIPOS)
@pytest.mark.parametrize("fuera_de_ventana", [False, True])
def test_r3_canal_sin_envio(tipo: str, fuera_de_ventana: bool) -> None:
    ok, notificador = _notificar(_CanalSinEnvio(), tipo, fuera_de_ventana)
    _exigir_fallo(ok, notificador, tipo, "canal_sin_envio")


@pytest.mark.parametrize("tipo", TIPOS)
def test_r4_sin_texto_del_error(tipo: str) -> None:
    ok, notificador = _notificar(_Canal(_lanza), tipo)
    entrada = _exigir_fallo(ok, notificador, tipo, "excepcion")
    assert entrada.get("error_clase") == "RuntimeError", entrada
    for clave, valor in entrada.items():
        assert TELEFONO not in str(valor) and "motivo secreto" not in str(valor), f"{clave}: {valor!r}"


CASOS_DE_FALLO: list[tuple[Callable[[], Any], str, str | None]] = [
    (lambda: _Canal(lambda: None), "sin_resultado", None),
    (lambda: _Canal(_resultado(estado="failed")), "estado_failed", None),
    (lambda: _Canal(_resultado(estado="otro")), "estado_desconocido", None),
    (lambda: _Canal(_resultado()), "estado_desconocido", None),
    (_CanalSinEnvio, "canal_sin_envio", None),
    (lambda: _Canal(_lanza), "excepcion", "RuntimeError"),
]


def test_r6_evento_notificacion_fallida(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    base = set(logging.LogRecord("x", logging.INFO, __file__, 1, "x", None, None).__dict__) | {"message", "asctime"}

    for tipo in TIPOS:
        for fabrica, codigo, clase in CASOS_DE_FALLO:
            caplog.clear()
            _ok, notificador = _notificar(fabrica(), tipo)
            registros = [r for r in caplog.records if r.name == LOGGER and r.getMessage() == "NOTIFICACION_FALLIDA"]
            assert len(registros) == 1, f"{tipo}/{codigo}: {len(registros)} registros NOTIFICACION_FALLIDA"
            registro = registros[0]
            extra = set(registro.__dict__) - base
            assert extra == CLAVES_EVENTO, f"{tipo}/{codigo}: atributos del evento {sorted(extra)}"
            entrada = notificador.notificaciones_fallidas[0] if notificador.notificaciones_fallidas else {}
            assert registro.__dict__["evento"] == "NOTIFICACION_FALLIDA"
            assert registro.__dict__["error"] == codigo and codigo in CODIGOS, (tipo, codigo, registro.__dict__["error"])
            assert (registro.__dict__["venta_id"], registro.__dict__["tipo"], registro.__dict__["ticket"]) == (
                VENTA.venta_id, tipo, VENTA.ticket,
            )
            assert registro.__dict__["error_clase"] == clase == entrada.get("error_clase"), (tipo, codigo)
            for r in caplog.records:
                volcado = repr(r.__dict__)
                for prohibido in (TELEFONO, MOTIVO, "motivo secreto"):
                    assert prohibido not in volcado, f"{tipo}/{codigo}: «{prohibido}» en {r.name}: {r.getMessage()}"

    caplog.clear()
    _notificar(_Canal(_resultado(estado="sent")), "validacion")
    assert [r for r in caplog.records if r.getMessage() == "NOTIFICACION_FALLIDA"] == [], "el caso correcto emitió el evento"


def test_r1_sin_import_lateral() -> None:
    for archivo in sorted(SALA.rglob("*.py")):
        for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
            nombres = []
            if isinstance(nodo, ast.Import):
                nombres = [a.name for a in nodo.names]
            elif isinstance(nodo, ast.ImportFrom):
                nombres = [nodo.module or ""]
            for nombre in nombres:
                assert not nombre.startswith("features.canal_whatsapp"), f"{archivo.name}:{nodo.lineno} importa {nombre}"


@pytest.mark.parametrize("fuera_de_ventana", [False, True])
def test_r5_el_doble_confirma(fuera_de_ventana: bool) -> None:
    from features.arm_jarvis.dobles_internal import DobleCanalWhatsApp

    canal = DobleCanalWhatsApp()
    directo = canal.enviar(destinatario=TELEFONO, texto="hola")
    plantilla = canal.enviar_plantilla(destinatario=TELEFONO, plantilla="comision_validada", parametros=("a", "b", "c"))
    assert getattr(directo, "estado", None) == "sent", f"enviar del doble devuelve {directo!r}"
    assert getattr(plantilla, "estado", None) == "sent", f"enviar_plantilla del doble devuelve {plantilla!r}"
    assert type(directo).__name__ == type(plantilla).__name__ == "ResultadoEnvioDoble"
    ok, notificador = _notificar(DobleCanalWhatsApp(), "validacion", fuera_de_ventana)
    assert ok is True and notificador.notificaciones_fallidas == []
    with pytest.raises(RuntimeError):
        DobleCanalWhatsApp(simular_fallo=True).enviar(destinatario=TELEFONO, texto="hola")