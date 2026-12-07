# ¤panel-operativo
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-533: un envío por WhatsApp que falla se dice, nunca va a un número inventado, y el acceso no revela cuentas.

Los errores se capturan y se afirman por ``codigo`` y ``mensaje_usuario``, para que el rojo caiga por aserción y no
por la excepción escapada. Los textos se comparan con los de la tabla de la spec, no con las constantes del módulo.
"""
from __future__ import annotations

import ast
import copy
import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from fastapi.testclient import TestClient

import features.panel_operativo.panel_operativo_service as modulo_panel
import features.panel_operativo.sesiones_internal as modulo_sesiones
from features.canal_whatsapp.canal_whatsapp_service import ApiMetaNoDisponible
from features.panel_operativo.bff_internal import crear_app_panel
from features.panel_operativo.panel_operativo_service import PanelOperativoService, cargar_config
from features.panel_operativo.tipos import Sesion
from tests.panel_operativo.dobles import (
    DobleAgenteService,
    DobleCanalWhatsappService,
    DobleObservabilidadService,
    DoblePMSConectorService,
    DobleSeguridadService,
)

RAIZ = Path(__file__).resolve().parents[2]
SECRETO = "secreto-de-prueba-t533"
TELEFONO_HUESPED = "+593981230001"

TEXTO_ACCESO = "Ahora no podemos enviar códigos por WhatsApp. Pide ayuda a quien administra el panel."
TEXTO_RESPUESTA = (
    "No pudimos enviar tu mensaje por WhatsApp; el huésped no lo recibió. "
    "Vuelve a intentarlo o comunícate con el huésped por otro medio."
)
TEXTO_INCIDENCIA = "Incidencia resuelta, pero no pudimos avisar al huésped por WhatsApp. Avísale por otro medio."
TEXTO_SIN_TELEFONO = (
    "Esta conversación no tiene el número del huésped, así que no podemos enviarle tu mensaje por WhatsApp. "
    "Comunícate con el huésped por otro medio."
)
TEXTO_PASO_CODIGO = "Si tu correo está registrado, te enviamos un código de 6 dígitos por WhatsApp. Ingrésalo aquí."
TEXTO_PASO_AYUDA = "¿No te llegó? Revisa el correo que escribiste o pide ayuda a quien administra el panel."
TEXTO_CORREO_INVALIDO = "Revisa el correo: no parece una dirección válida."

CON_CUENTA = "gestor_a@glamping.ec"
SIN_CUENTA = "nadie.t533@glamping.ec"
INACTIVA = "inactivo@glamping.ec"
ROL_NO_PERMITIDO = "vendedor.t533@glamping.ec"
NO_VALIDAS = (SIN_CUENTA, INACTIVA, ROL_NO_PERMITIDO)


# --- dobles ---------------------------------------------------------------------------------------------------------


class _Seguridad(DobleSeguridadService):
    """El doble del panel, con una cuenta de rol no permitido y la cuenta de cada búsqueda por correo."""

    def __init__(self) -> None:
        super().__init__()
        self.usuarios[ROL_NO_PERMITIDO] = {
            "usuario_id": "usr_vendedor_t533",
            "correo": ROL_NO_PERMITIDO,
            "rol": "vendedor",
            "zonas": (),
            "telefono": "+593981230002",
            "activo": True,
        }
        self.busquedas: list[str] = []

    def obtener_usuario_por_correo(self, correo: str) -> dict[str, Any] | None:
        self.busquedas.append(correo)
        return super().obtener_usuario_por_correo(correo)


class _Canal(DobleCanalWhatsappService):
    """Canal que registra; ``disponible`` es lo que responde ``envio_disponible`` y ``caido`` hace lanzar los envíos."""

    def __init__(self, *, disponible: bool = True, caido: bool = False) -> None:
        super().__init__()
        self.disponible = disponible
        self.caido = caido
        self.intentos_enviar = 0
        self.intentos_plantilla = 0

    def envio_disponible(self) -> bool:
        return self.disponible

    def enviar(self, *args: Any, **kwargs: Any) -> Any:
        self.intentos_enviar += 1
        if self.caido:
            raise ApiMetaNoDisponible("prueba T-533")
        return super().enviar(*args, **kwargs)

    def enviar_plantilla(self, destinatario: str, plantilla: Any) -> Any:
        self.intentos_plantilla += 1
        if self.caido:
            raise ApiMetaNoDisponible("prueba T-533")
        return super().enviar_plantilla(destinatario, plantilla)


# --- ayudantes ------------------------------------------------------------------------------------------------------


def _servicio(canal: Any) -> tuple[PanelOperativoService, _Seguridad, Any]:
    config = dict(cargar_config())
    config["sesion"] = {**dict(config.get("sesion") or {}), "secreto": SECRETO}
    seguridad = _Seguridad()
    servicio = PanelOperativoService(
        config,
        seguridad=seguridad,
        agente=DobleAgenteService(),
        canal=canal,
        pms=DoblePMSConectorService(),
        observabilidad=DobleObservabilidadService(),
    )
    return servicio, seguridad, canal


def _capturar(funcion: Callable[[], Any]) -> tuple[Any, BaseException | None]:
    try:
        return funcion(), None
    except Exception as exc:  # noqa: BLE001 - el caso afirma el tipo y el código
        return None, exc


def _error(exc: BaseException | None) -> tuple[Any, Any]:
    return getattr(exc, "codigo", None), getattr(exc, "mensaje_usuario", None)


def _hmac_correo(correo: str) -> str:
    return hmac.new(SECRETO.encode("utf-8"), correo.strip().lower().encode("utf-8"), hashlib.sha256).hexdigest()


def _sesion_gestor() -> Sesion:
    return Sesion(
        usuario_id="usr_gestor_a",
        rol="gestor",
        zonas=("zona_a",),
        expira_en=datetime.now(timezone.utc) + timedelta(hours=1),
        csrf="csrf_t533",
    )


def _cliente_con_sesion(servicio: PanelOperativoService, canal: _Canal) -> tuple[TestClient, str]:
    """Inicia sesión con el canal funcionando; después el caso decide si lo tira."""
    cliente = TestClient(crear_app_panel(servicio), raise_server_exceptions=False)
    servicio.solicitar_codigo(CON_CUENTA)
    codigo = canal.plantillas_enviadas[-1][1].variables[0]
    respuesta = cliente.post("/panel/api/sesion", json={"correo": CON_CUENTA, "codigo": codigo})
    assert respuesta.status_code == 200, respuesta.text
    return cliente, respuesta.json()["csrf"]


def _codigo_errado(canal: _Canal, correo: str) -> str:
    """Un código que no es el enviado a ``correo`` (si se envió alguno)."""
    for destinatario, plantilla in reversed(canal.plantillas_enviadas):
        if destinatario:
            enviado = plantilla.variables[0]
            return f"{(int(enviado) + 1) % 1_000_000:06d}"
    return "000001"


def _secuencia_de_verificacion(correo: str) -> list[tuple[Any, Any]]:
    """Pide un código para ``correo`` y lo verifica mal hasta el máximo de intentos (más uno)."""
    servicio, _, canal = _servicio(_Canal())
    servicio.solicitar_codigo(correo)
    errado = _codigo_errado(canal, correo) if correo == CON_CUENTA else "000001"
    pasos = []
    for _ in range(6):
        _, exc = _capturar(lambda: servicio.iniciar_sesion(correo, errado))
        pasos.append(_error(exc))
    return pasos


def _verificar_sin_pedir(correo: str) -> tuple[Any, Any]:
    servicio, _, _ = _servicio(_Canal())
    _, exc = _capturar(lambda: servicio.iniciar_sesion(correo, "123456"))
    return _error(exc)


def _comprobar_verificacion_igual(correos: tuple[str, ...]) -> None:
    referencia = _secuencia_de_verificacion(CON_CUENTA)
    assert referencia[0] == ("codigo_invalido", "Código incorrecto."), referencia
    assert referencia[-1][0] == "demasiados_intentos", referencia
    referencia_sin_pedir = _verificar_sin_pedir(CON_CUENTA)
    assert referencia_sin_pedir[0] == "codigo_expirado", referencia_sin_pedir
    for correo in correos:
        secuencia = _secuencia_de_verificacion(correo)
        assert all(paso[0] != "credenciales_invalidas" for paso in secuencia), f"{correo}: {secuencia}"
        assert secuencia == referencia, f"{correo} se distingue de una cuenta válida: {secuencia} != {referencia}"
        assert _verificar_sin_pedir(correo) == referencia_sin_pedir, correo


# --- acceso (R1, R1b, R8, R9, R10) ----------------------------------------------------------------------------------


def test_r1_sin_whatsapp_igual_para_todos() -> None:
    errores = []
    for correo in (CON_CUENTA, SIN_CUENTA):
        servicio, seguridad, canal = _servicio(_Canal(disponible=False))
        _, exc = _capturar(lambda: servicio.solicitar_codigo(correo))
        errores.append(_error(exc))
        assert seguridad.busquedas == [], f"{correo}: se buscó el correo antes de mirar el canal"
        assert canal.intentos_plantilla == 0
        resultados = [e.get("resultado") if isinstance(e, dict) else getattr(e, "resultado", None)
                      for e in seguridad.audit_log]
        assert "whatsapp_no_disponible" in resultados, f"{correo}: sin auditoría de R1: {resultados}"
    assert errores[0] == ("whatsapp_no_disponible", TEXTO_ACCESO), errores
    assert errores[1] == errores[0], f"la respuesta distingue la cuenta: {errores}"


def test_r1_bff_503_igual() -> None:
    respuestas = []
    for correo in (CON_CUENTA, SIN_CUENTA):
        servicio, _, _ = _servicio(_Canal(disponible=False))
        cliente = TestClient(crear_app_panel(servicio), raise_server_exceptions=False)
        respuestas.append(cliente.post("/panel/api/sesion/codigo", json={"correo": correo}))
    for respuesta in respuestas:
        assert respuesta.status_code == 503, (respuesta.status_code, respuesta.text)
        assert "no-store" in respuesta.headers.get("cache-control", "")
        assert respuesta.json() == {"mensaje_usuario": TEXTO_ACCESO}
    assert respuestas[0].content == respuestas[1].content


def test_r1b_fallo_de_envio_indistinguible() -> None:
    respuestas = {}
    for correo in (CON_CUENTA, SIN_CUENTA):
        servicio, _, canal = _servicio(_Canal(disponible=True, caido=True))
        cliente = TestClient(crear_app_panel(servicio), raise_server_exceptions=False)
        respuestas[correo] = cliente.post("/panel/api/sesion/codigo", json={"correo": correo})
    con, sin = respuestas[CON_CUENTA], respuestas[SIN_CUENTA]
    assert sin.status_code == 200, (sin.status_code, sin.text)
    assert (con.status_code, con.content) == (sin.status_code, sin.content), (
        f"el fallo de envío distingue la cuenta: {con.status_code} {con.text!r} != {sin.status_code} {sin.text!r}"
    )


def test_r8_pedir_codigo_igual() -> None:
    servicio, _, canal = _servicio(_Canal())
    cliente = TestClient(crear_app_panel(servicio), raise_server_exceptions=False)
    respuestas = {c: cliente.post("/panel/api/sesion/codigo", json={"correo": c}) for c in (CON_CUENTA, *NO_VALIDAS)}
    referencia = respuestas[CON_CUENTA]
    assert referencia.status_code == 200, referencia.text
    for correo in NO_VALIDAS:
        assert (respuestas[correo].status_code, respuestas[correo].content) == (referencia.status_code, referencia.content), correo
    assert [d for d, _ in canal.plantillas_enviadas] == ["+593991111111"], canal.plantillas_enviadas
    for correo in NO_VALIDAS:
        fantasma = servicio._persistencia.obtener_codigo_activo("fantasma:" + _hmac_correo(correo))
        assert fantasma is not None, f"{correo}: no hay registro fantasma"
    for usuario_real in ("usr_inactivo", "usr_vendedor_t533"):
        assert servicio._persistencia.obtener_codigo_activo(usuario_real) is None, usuario_real


def test_r8_correo_sin_arroba() -> None:
    """R8b (A16): un correo mal formado se rechaza antes de todo, con el texto de UXUI y sin consultar a nadie.

    La interfaz no puede enviarlo (el campo es type="email"); esta defensa del servidor solo se prueba aquí.
    """
    servicio, seguridad, canal = _servicio(_Canal())
    cliente = TestClient(crear_app_panel(servicio), raise_server_exceptions=False)
    respuesta = cliente.post("/panel/api/sesion/codigo", json={"correo": "juan.example.com"})
    assert respuesta.status_code == 400, (respuesta.status_code, respuesta.text)
    assert "no-store" in respuesta.headers.get("cache-control", "")
    assert respuesta.json() == {"mensaje_usuario": TEXTO_CORREO_INVALIDO}, respuesta.text
    assert "juan" not in respuesta.text, "el rechazo repite el correo"
    assert seguridad.busquedas == [], "se consultó la cuenta de un correo mal formado"
    assert canal.plantillas_enviadas == [] and canal.intentos_plantilla == 0

    # En la compuerta, antes de R1: con WhatsApp caído un correo mal formado sigue siendo correo_invalido.
    for correo in ("juan.example.com", "juan@@example.com", "@example.com", "juan@example", "juan@exa mple.com"):
        servicio, seguridad, canal = _servicio(_Canal(disponible=False))
        _, exc = _capturar(lambda: servicio.solicitar_codigo(correo))
        assert _error(exc) == ("correo_invalido", TEXTO_CORREO_INVALIDO), f"{correo!r}: {exc!r}"
        assert seguridad.busquedas == [], f"{correo!r}: se consultó la cuenta"
        assert canal.intentos_plantilla == 0, f"{correo!r}: se intentó enviar"
        for evento in seguridad.audit_log:
            assert correo.strip().lower() not in repr(evento).lower(), f"{correo!r}: la auditoría lleva el correo"
    # Un correo bien formado sigue su camino (R1 con WhatsApp caído).
    servicio, _, _ = _servicio(_Canal(disponible=False))
    _, exc = _capturar(lambda: servicio.solicitar_codigo("juan@example.com"))
    assert _error(exc)[0] == "whatsapp_no_disponible", repr(exc)


def test_r9_mismo_mensaje_mismo_limite() -> None:
    _comprobar_verificacion_igual(NO_VALIDAS)


def test_r10_texto_del_paso() -> None:
    app_js = (RAIZ / "features" / "panel_operativo" / "estaticos" / "app.js").read_text(encoding="utf-8")
    assert TEXTO_PASO_CODIGO in app_js
    assert TEXTO_PASO_AYUDA in app_js
    assert "enviado a tu WhatsApp" not in app_js


def test_r1_canal_sin_envio_disponible() -> None:
    servicio, _, canal = _servicio(DobleCanalWhatsappService())
    resultado, exc = _capturar(lambda: servicio.solicitar_codigo(CON_CUENTA))
    assert exc is None, f"un canal sin envio_disponible no debe cortar el acceso: {exc!r}"
    assert resultado.get("ok") is True
    assert len(canal.plantillas_enviadas) == 1


def test_auditoria_sin_correo() -> None:
    def eventos(servicio: PanelOperativoService, seguridad: _Seguridad, correo: str, accion: Callable[[], Any],
                *, exige: bool = True) -> None:
        antes = len(seguridad.audit_log)
        _capturar(accion)
        if exige:
            assert len(seguridad.audit_log) > antes, f"{correo}: la acción no dejó auditoría"
        for evento in seguridad.audit_log[antes:]:
            texto = repr(evento)
            actor = evento.get("actor_token") if isinstance(evento, dict) else getattr(evento, "actor_token", None)
            assert actor == _hmac_correo(correo)[:16], f"{correo}: actor_token {actor!r}"
            assert correo not in texto.lower(), f"{correo}: la auditoría lleva el correo"
            assert hashlib.sha256(correo.encode()).hexdigest()[:16] not in texto, f"{correo}: sha256 sin clave"

    for correo in (CON_CUENTA, SIN_CUENTA):
        servicio, seguridad, _ = _servicio(_Canal(disponible=False))
        eventos(servicio, seguridad, correo, lambda: servicio.solicitar_codigo(correo))
    for correo in (CON_CUENTA, *NO_VALIDAS):
        servicio, seguridad, _ = _servicio(_Canal())
        eventos(servicio, seguridad, correo, lambda: servicio.solicitar_codigo(correo))
        eventos(servicio, seguridad, correo, lambda: servicio.iniciar_sesion(correo, "000001"), exige=False)


# --- envíos del panel (R2 a R7) ---------------------------------------------------------------------------------------


def test_r2_responder_sin_whatsapp() -> None:
    servicio, _, canal = _servicio(_Canal(caido=True))
    servicio.registrar_handoff_interno("conv_t533_h", "glamping_norte", "zona_a", "duda", "resumen",
                                       huesped_telefono=TELEFONO_HUESPED)
    sesion = _sesion_gestor()
    servicio.tomar_handoff(sesion, "conv_t533_h")
    antes = copy.deepcopy(servicio._handoffs["conv_t533_h"])
    silencio_antes = dict(servicio._agente.silenciadas)
    _, exc = _capturar(lambda: servicio.responder(sesion, "conv_t533_h", "Le escribo para confirmar."))
    assert _error(exc) == ("whatsapp_no_disponible", TEXTO_RESPUESTA), repr(exc)
    despues = servicio._handoffs["conv_t533_h"]
    assert despues["mensajes"] == antes["mensajes"], "el mensaje no enviado quedó en el historial"
    assert despues["asignado_a"] == "usr_gestor_a" and despues["estado"] == antes["estado"]
    assert servicio._agente.silenciadas == silencio_antes, "cambió el silencio del agente"


def test_r2_r3_inbox_sin_whatsapp() -> None:
    servicio, _, canal = _servicio(_Canal(caido=True))
    servicio.registrar_conversacion_inbox("conv_t533_i", "glamping_norte", "zona_a", huesped_telefono=TELEFONO_HUESPED)
    antes = copy.deepcopy(servicio._conversaciones_inbox["conv_t533_i"]["mensajes"])
    _, exc = _capturar(lambda: servicio.responder_inbox(_sesion_gestor(), "conv_t533_i", "Hola, ¿cómo va todo?"))
    assert _error(exc) == ("whatsapp_no_disponible", TEXTO_RESPUESTA), repr(exc)
    assert servicio._conversaciones_inbox["conv_t533_i"]["mensajes"] == antes
    assert canal.intentos_enviar == 1, f"reintentó con otra firma: {canal.intentos_enviar} envíos"


def test_r4_incidencia_sin_aviso() -> None:
    canal = _Canal()
    servicio, _, _ = _servicio(canal)
    for incidencia in ("inc_t533_1", "inc_t533_2", "inc_t533_3"):
        servicio.registrar_incidencia_interna(incidencia, "glamping_norte", "zona_a", "agua", "alta", "Sin agua",
                                              huesped_telefono=TELEFONO_HUESPED)
    servicio.registrar_incidencia_interna("inc_t533_sin", "glamping_norte", "zona_a", "agua", "alta", "Sin agua",
                                          huesped_telefono=None)
    sesion = _sesion_gestor()
    assert servicio.resolver_incidencia(sesion, "inc_t533_1", "Se repuso el agua.") == {"huesped_avisado": True}
    assert servicio.resolver_incidencia(sesion, "inc_t533_sin", "Se repuso el agua.") == {"huesped_avisado": False}

    cliente, csrf = _cliente_con_sesion(servicio, canal)
    canal.caido = True
    resultado, exc = _capturar(lambda: servicio.resolver_incidencia(sesion, "inc_t533_2", "Se repuso el agua."))
    assert exc is None, repr(exc)
    assert resultado == {"huesped_avisado": False}
    assert servicio._incidencias["inc_t533_2"]["estado"] == "resuelta"

    respuesta = cliente.post("/panel/api/incidencias/inc_t533_3/resolver", json={"nota": "Se repuso el agua."},
                             headers={"x-csrf-token": csrf})
    assert respuesta.status_code == 200, respuesta.text
    cuerpo = respuesta.json()
    assert cuerpo.get("huesped_avisado") is False
    assert cuerpo.get("mensaje_usuario") == TEXTO_INCIDENCIA
    assert servicio._incidencias["inc_t533_3"]["estado"] == "resuelta"


def test_r5_r6_sin_numero_no_hay_envio() -> None:
    servicio, _, canal = _servicio(_Canal())
    servicio.registrar_conversacion_inbox("conv_t533_sin", "glamping_norte", "zona_a")
    servicio.registrar_handoff_interno("conv_t533_hsin", "glamping_norte", "zona_a", "duda", "resumen")
    assert servicio._conversaciones_inbox["conv_t533_sin"]["huesped_telefono"] is None
    assert servicio._handoffs["conv_t533_hsin"]["huesped_telefono"] is None
    sesion = _sesion_gestor()
    antes_inbox = copy.deepcopy(servicio._conversaciones_inbox["conv_t533_sin"]["mensajes"])
    antes_handoff = copy.deepcopy(servicio._handoffs["conv_t533_hsin"]["mensajes"])
    _, exc_inbox = _capturar(lambda: servicio.responder_inbox(sesion, "conv_t533_sin", "Hola"))
    _, exc_handoff = _capturar(lambda: servicio.responder(sesion, "conv_t533_hsin", "Hola"))
    assert _error(exc_inbox) == ("huesped_sin_telefono", TEXTO_SIN_TELEFONO), repr(exc_inbox)
    assert _error(exc_handoff) == ("huesped_sin_telefono", TEXTO_SIN_TELEFONO), repr(exc_handoff)
    assert canal.intentos_enviar == 0 and canal.enviados == []
    assert servicio._conversaciones_inbox["conv_t533_sin"]["mensajes"] == antes_inbox
    assert servicio._handoffs["conv_t533_hsin"]["mensajes"] == antes_handoff


def test_r5_sin_literal() -> None:
    ruta = RAIZ / "features" / "panel_operativo" / "panel_operativo_service.py"
    texto = ruta.read_text(encoding="utf-8")
    lineas = texto.splitlines()
    for nodo in ast.walk(ast.parse(texto)):
        if isinstance(nodo, ast.FunctionDef) and nodo.name == "registrar_anfitrion":
            for i in range(nodo.lineno - 1, nodo.end_lineno or nodo.lineno):
                lineas[i] = ""
    restantes = [n for n, linea in enumerate(lineas, 1) if "593990000000" in linea]
    assert restantes == [], f"panel_operativo_service.py conserva el número inventado en las líneas {restantes}"


def test_r7_textos() -> None:
    esperados = {
        "TEXTO_WHATSAPP_NO_DISPONIBLE_ACCESO": TEXTO_ACCESO,
        "TEXTO_WHATSAPP_NO_DISPONIBLE_RESPUESTA": TEXTO_RESPUESTA,
        "TEXTO_INCIDENCIA_SIN_AVISO": TEXTO_INCIDENCIA,
        "TEXTO_HUESPED_SIN_TELEFONO": TEXTO_SIN_TELEFONO,
    }
    for nombre, esperado in esperados.items():
        valor = getattr(modulo_panel, nombre, None)
        if valor is None:
            valor = getattr(modulo_sesiones, nombre, None)
        assert valor == esperado, f"{nombre}: {valor!r}"
        for prohibido in ("¤", "¦"):
            assert prohibido not in valor, nombre
        assert "handoff" not in valor.lower() and "Meta" not in valor, nombre
