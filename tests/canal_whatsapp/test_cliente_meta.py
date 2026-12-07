# ¤canal-whatsapp
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-432: el cliente real de la Cloud API de Meta (A1 a A19). Sin red: ``httpx.MockTransport``.

Lo que aún no existe se obtiene con ``find_spec`` y ``getattr``.
"""
from __future__ import annotations

import ast
import importlib
import importlib.util
import json
import logging
import traceback
from typing import Any, Callable, Iterator

import httpx
import pytest

from features.canal_whatsapp import canal_whatsapp_service as compuerta
from features.canal_whatsapp.canal_whatsapp_service import CanalWhatsappService, cargar_config
from features.canal_whatsapp.tipos import MensajeSaliente
from tests.canal_whatsapp.dobles import DobleSeguridadService
from tests.conftest import RAIZ, archivos_python

MODULO = "features.canal_whatsapp.cliente_meta_internal"
TOKEN = "tok-secreto-t432"
NUMERO = "123"
DESTINATARIO = "593900000001"
PAYLOAD = {"to": DESTINATARIO, "type": "text"}
URL_MEDIO = "https://lookaside.fbsbx.com/a"
URL_FIRMADA = URL_MEDIO + "?hash=SECRETO-t432"
RESPUESTA_ENVIO = {"messages": [{"id": "wamid.X"}]}
LOGGERS = ("httpx", "httpcore", "httpcore.connection", "httpcore.http11")


# ¤canal-whatsapp
@pytest.fixture(autouse=True)
def _niveles_de_loggers_restaurados() -> Iterator[None]:
    previos = {nombre: logging.getLogger(nombre).level for nombre in LOGGERS}
    yield
    for nombre, nivel in previos.items():
        logging.getLogger(nombre).setLevel(nivel)


# ¤canal-whatsapp
def _modulo() -> Any:
    assert importlib.util.find_spec(MODULO) is not None, f"no existe {MODULO}"
    return importlib.import_module(MODULO)


# ¤canal-whatsapp
def _atributo(objeto: Any, nombre: str) -> Any:
    valor = getattr(objeto, nombre, None)
    assert valor is not None, f"no existe {nombre}"
    return valor


# ¤canal-whatsapp
def _error() -> type[Exception]:
    return _atributo(_modulo(), "ErrorClienteMeta")


# ¤canal-whatsapp
def _fabrica() -> Callable[..., Any]:
    return _atributo(compuerta, "crear_cliente_meta")


# ¤canal-whatsapp
class Transporte:
    """``MockTransport`` que guarda las peticiones recibidas."""

    def __init__(self, responder: Callable[[httpx.Request], httpx.Response]) -> None:
        self.peticiones: list[httpx.Request] = []
        self._responder = responder
        self.mock = httpx.MockTransport(self._atender)

    def _atender(self, peticion: httpx.Request) -> httpx.Response:
        self.peticiones.append(peticion)
        return self._responder(peticion)


# ¤canal-whatsapp
def _fijo(estado: int = 200, **kwargs: Any) -> Transporte:
    return Transporte(lambda _: httpx.Response(estado, **kwargs))


# ¤canal-whatsapp
def _caido(mensaje: str = "sin conexion") -> Transporte:
    def responder(peticion: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(mensaje, request=peticion)

    return Transporte(responder)


# ¤canal-whatsapp
def _cliente(transporte: Transporte, **kwargs: Any) -> Any:
    clase = _atributo(_modulo(), "ClienteMeta")
    return clase(TOKEN, NUMERO, transporte=transporte.mock, **kwargs)


# ¤canal-whatsapp
def _mensaje_de_error(llamada: Callable[[], Any]) -> str:
    with pytest.raises(_error()) as info:
        llamada()
    return str(info.value)


# ¤canal-whatsapp
def _config(**extra: Any) -> dict[str, Any]:
    return {"token_acceso": TOKEN, "numero_id": NUMERO, **extra}


# ¤canal-whatsapp
def test_r1_fabrica_falla_cerrada() -> None:
    fabrica = _fabrica()
    for config in (
        _config(token_acceso=""),
        _config(numero_id=""),
        _config(token_acceso="${META_ACCESS_TOKEN}"),
        _config(numero_id="${META_PHONE_NUMBER_ID}"),
        {"numero_id": NUMERO},
        {"token_acceso": TOKEN},
        _config(token_acceso=None),
    ):
        assert fabrica(config) is None, sorted(config)
    cliente = fabrica(_config())
    for metodo in ("enviar", "obtener_url_medio", "descargar_bytes"):
        assert callable(getattr(cliente, metodo, None)), metodo


# ¤canal-whatsapp
def _capturar_red(monkeypatch: pytest.MonkeyPatch) -> list[httpx.Request]:
    """Sustituye el transporte real de la biblioteca: ninguna petición sale a la red."""
    pedidas: list[httpx.Request] = []

    def atender(_: Any, peticion: httpx.Request) -> httpx.Response:
        pedidas.append(peticion)
        return httpx.Response(200, json=RESPUESTA_ENVIO)

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", atender)
    return pedidas


# ¤canal-whatsapp
def test_r1_fabrica_respeta_version_api(monkeypatch: pytest.MonkeyPatch) -> None:
    fabrica = _fabrica()
    pedidas = _capturar_red(monkeypatch)
    for config in (
        _config(version_api="v99.0"),
        _config(),
        _config(version_api=""),
        _config(cliente_meta={"version_api": "v1.0"}),
    ):
        fabrica(config).enviar(PAYLOAD)

    base = "https://graph.facebook.com"
    assert [str(p.url) for p in pedidas] == [
        f"{base}/v99.0/123/messages",
        f"{base}/v21.0/123/messages",
        f"{base}/v21.0/123/messages",
        f"{base}/v21.0/123/messages",
    ]


# ¤canal-whatsapp
def test_fabrica_lee_la_seccion_cliente_meta(monkeypatch: pytest.MonkeyPatch) -> None:
    fabrica = _fabrica()
    pedidas = _capturar_red(monkeypatch)
    cliente = fabrica(_config(cliente_meta={"timeout_s": 3, "dominios_medios": ["medios.example"]}))

    cliente.descargar_bytes("https://a.medios.example/x")
    assert pedidas[0].extensions["timeout"]["read"] == 3
    assert _mensaje_de_error(lambda: cliente.descargar_bytes(URL_MEDIO)) == "url_no_permitida"
    assert len(pedidas) == 1


# ¤canal-whatsapp
def test_r2_envio_publica_el_payload() -> None:
    transporte = _fijo(json=RESPUESTA_ENVIO)
    assert _cliente(transporte).enviar(PAYLOAD) == RESPUESTA_ENVIO

    (peticion,) = transporte.peticiones
    assert peticion.method == "POST"
    assert str(peticion.url) == "https://graph.facebook.com/v21.0/123/messages"
    assert peticion.headers["Authorization"] == f"Bearer {TOKEN}"
    assert json.loads(peticion.content) == PAYLOAD


# ¤canal-whatsapp
def test_r2_error_sin_cuerpo_ni_token() -> None:
    casos = (
        (_fijo(503, json={"error": "cuerpo-secreto-t432"}), "Meta respondió con el estado 503"),
        (_caido(), "Meta no respondió"),
    )
    for transporte, esperado in casos:
        cliente = _cliente(transporte)
        mensaje = _mensaje_de_error(lambda: cliente.enviar(PAYLOAD))
        assert mensaje == esperado
        for prohibido in (TOKEN, "cuerpo-secreto-t432", DESTINATARIO):
            assert prohibido not in mensaje
        assert len(transporte.peticiones) == 1


# ¤canal-whatsapp
def test_r2_respuesta_no_utilizable() -> None:
    cuerpos: tuple[dict[str, Any], ...] = (
        {"content": b"no-json"},
        {"json": {}},
        {"json": {"messages": []}},
        {"json": {"messages": [{}]}},
        {"json": []},
    )
    for cuerpo in cuerpos:
        transporte = _fijo(**cuerpo)
        cliente = _cliente(transporte)
        assert _mensaje_de_error(lambda: cliente.enviar(PAYLOAD)) == "Meta respondió algo no utilizable", cuerpo
        assert len(transporte.peticiones) == 1


# ¤canal-whatsapp
def test_r3_metadatos_y_medio_id() -> None:
    esperado = {"url": URL_MEDIO, "mime_type": "audio/ogg; codecs=opus"}
    transporte = _fijo(json={**esperado, "id": "media_aud_1"})
    cliente = _cliente(transporte)

    assert cliente.obtener_url_medio("media_aud_1") == esperado
    (peticion,) = transporte.peticiones
    assert peticion.method == "GET"
    assert str(peticion.url) == "https://graph.facebook.com/v21.0/media_aud_1"
    assert peticion.headers["Authorization"] == f"Bearer {TOKEN}"

    transporte.peticiones.clear()
    for malo in ("../x", "a/b", "", ".", "..", "a\n", "a" * 129):
        assert _mensaje_de_error(lambda: cliente.obtener_url_medio(malo)) == "medio_id_invalido", repr(malo)
    assert transporte.peticiones == []


# ¤canal-whatsapp
def test_r3_r4_estados_y_cuerpos_invalidos() -> None:
    cuerpo = "cuerpo-secreto-t432"
    casos: tuple[tuple[Transporte, str, str], ...] = (
        (_fijo(404, text=cuerpo), "obtener_url_medio", "Meta respondió con el estado 404"),
        (_fijo(200, content=b"no-json"), "obtener_url_medio", "Meta respondió algo no utilizable"),
        (_fijo(200, json={"mime_type": "audio/ogg"}), "obtener_url_medio", "Meta respondió algo no utilizable"),
        (_caido(), "obtener_url_medio", "Meta no respondió"),
        (_fijo(404, text=cuerpo), "descargar_bytes", "Meta respondió con el estado 404"),
        (_caido(), "descargar_bytes", "Meta no respondió"),
    )
    for transporte, metodo, esperado in casos:
        llamar = getattr(_cliente(transporte), metodo)
        argumento = "media_aud_1" if metodo == "obtener_url_medio" else URL_MEDIO
        mensaje = _mensaje_de_error(lambda: llamar(argumento))
        assert mensaje == esperado, metodo
        assert cuerpo not in mensaje
        assert len(transporte.peticiones) == 1


# ¤canal-whatsapp
def test_r4_descarga_con_token() -> None:
    transporte = _fijo(content=b"OGG_BYTES")
    cliente = _cliente(transporte)
    for url in (URL_MEDIO, "https://fbsbx.com/a", "https://mmg.whatsapp.net/a", "https://graph.facebook.com/a"):
        assert cliente.descargar_bytes(url) == b"OGG_BYTES", url
    for peticion in transporte.peticiones:
        assert peticion.method == "GET"
        assert peticion.headers["Authorization"] == f"Bearer {TOKEN}"


# ¤canal-whatsapp
def test_r4_url_no_permitida_no_filtra_el_token() -> None:
    transporte = _fijo(content=b"x")
    cliente = _cliente(transporte)
    for url in (
        "http://lookaside.fbsbx.com/a",
        "https://evil.example.com/a",
        "https://evilfbsbx.com/a",
        "https://fbsbx.com.evil.example.com/a",
        "https://lookaside.fbsbx.com@evil.example.com/a",
        "",
        "https://[mal",
    ):
        assert _mensaje_de_error(lambda: cliente.descargar_bytes(url)) == "url_no_permitida", url
    assert transporte.peticiones == []


# ¤canal-whatsapp
def test_r4_no_sigue_redirecciones() -> None:
    transporte = _fijo(302, headers={"Location": "https://evil.example.com/a"})
    cliente = _cliente(transporte)
    assert _mensaje_de_error(lambda: cliente.descargar_bytes(URL_MEDIO)) == "Meta respondió con el estado 302"
    assert len(transporte.peticiones) == 1


# ¤canal-whatsapp
class Trozos(httpx.SyncByteStream):
    """Cuerpo por trozos que cuenta los que se han leído."""

    def __init__(self, total: int) -> None:
        self.total = total
        self.leidos = 0

    def __iter__(self) -> Iterator[bytes]:
        for _ in range(self.total):
            self.leidos += 1
            yield b"x" * 65536


# ¤canal-whatsapp
def test_r4_limite_de_tamano() -> None:
    justo = _cliente(_fijo(content=b"x" * 10), max_bytes=10)
    assert justo.descargar_bytes(URL_MEDIO) == b"x" * 10

    pasado = _cliente(_fijo(content=b"x" * 11), max_bytes=10)
    assert _mensaje_de_error(lambda: pasado.descargar_bytes(URL_MEDIO)) == "medio_demasiado_grande"

    cuerpo = Trozos(total=100)
    largo = _cliente(Transporte(lambda _: httpx.Response(200, stream=cuerpo)), max_bytes=10)
    assert _mensaje_de_error(lambda: largo.descargar_bytes(URL_MEDIO)) == "medio_demasiado_grande"
    assert cuerpo.leidos < cuerpo.total


# ¤canal-whatsapp
def _tres_llamadas(cliente: Any) -> tuple[Callable[[], Any], ...]:
    return (
        lambda: cliente.enviar(PAYLOAD),
        lambda: cliente.obtener_url_medio("media_aud_1"),
        lambda: cliente.descargar_bytes(URL_FIRMADA),
    )


# ¤canal-whatsapp
def _responder_todo(peticion: httpx.Request) -> httpx.Response:
    if peticion.method == "POST":
        return httpx.Response(200, json=RESPUESTA_ENVIO)
    if peticion.url.path.endswith("/media_aud_1"):
        return httpx.Response(200, json={"url": URL_FIRMADA, "mime_type": "audio/ogg; codecs=opus"})
    return httpx.Response(200, content=b"OGG_BYTES")


# ¤canal-whatsapp
def test_r6_cada_peticion_lleva_plazo() -> None:
    for argumentos, plazo in (({}, 10), ({"timeout_s": 3}, 3)):
        transporte = Transporte(_responder_todo)
        for llamada in _tres_llamadas(_cliente(transporte, **argumentos)):
            llamada()
        assert len(transporte.peticiones) == 3
        for peticion in transporte.peticiones:
            extension = peticion.extensions["timeout"]
            assert [extension[fase] for fase in ("connect", "read", "write")] == [plazo] * 3


# ¤canal-whatsapp
def test_r5_el_token_no_sale() -> None:
    cliente = _cliente(_fijo(503))
    assert repr(cliente) == "ClienteMeta(...)"
    assert TOKEN not in str(cliente)

    errores = []
    for llamada in (
        lambda: cliente.enviar(PAYLOAD),
        lambda: _cliente(_caido(f"fallo {TOKEN}")).enviar(PAYLOAD),
        lambda: cliente.obtener_url_medio("../x"),
        lambda: cliente.descargar_bytes("https://evil.example.com/a"),
    ):
        errores.append(_mensaje_de_error(llamada))
    assert all(TOKEN not in mensaje for mensaje in errores)


# ¤canal-whatsapp
def _loggers_en_debug() -> None:
    for nombre in ("httpx", "httpcore"):
        logging.getLogger(nombre).setLevel(logging.DEBUG)


# ¤canal-whatsapp
def test_r5_la_url_firmada_no_llega_a_los_logs(caplog: pytest.LogCaptureFixture) -> None:
    _loggers_en_debug()
    caplog.set_level(logging.DEBUG)
    for llamada in _tres_llamadas(_cliente(Transporte(_responder_todo))):
        llamada()
    assert "SECRETO-t432" not in caplog.text
    assert TOKEN not in caplog.text


# ¤canal-whatsapp
def test_r5_httpcore_no_traza() -> None:
    _loggers_en_debug()
    _cliente(_fijo())
    for nombre in ("httpcore", "httpcore.connection", "httpcore.http11"):
        assert logging.getLogger(nombre).getEffectiveLevel() >= logging.WARNING, nombre


# ¤canal-whatsapp
def test_r5_la_excepcion_de_la_biblioteca_no_se_encadena() -> None:
    cliente = _cliente(_caido(f"fallo en {URL_FIRMADA} Bearer {TOKEN}"))
    for llamada in _tres_llamadas(cliente):
        with pytest.raises(_error()) as info:
            llamada()
        error = info.value
        assert error.__cause__ is None
        assert error.__suppress_context__
        traza = "".join(traceback.format_exception(error))
        assert "SECRETO-t432" not in traza
        assert TOKEN not in traza


# ¤canal-whatsapp
def test_r7_el_canal_usa_el_cliente() -> None:
    transporte = Transporte(_responder_todo)
    canal = CanalWhatsappService(
        dict(cargar_config()),
        seguridad=DobleSeguridadService(),
        cliente_http=_cliente(transporte),
        sleep_fn=lambda _: None,
    )
    canal.repositorio.guardar_mensaje_meta(
        mensaje_id="in_t432",
        direccion="in",
        remitente_token=DESTINATARIO,
        canal="huespedes",
        tipo="texto",
        estado="recibido",
    )

    resultado = canal.enviar(MensajeSaliente(destinatario=DESTINATARIO, texto="Hola"))
    assert resultado.mensaje_id == "wamid.X"

    recibido = canal.con_audio("media_aud_1", DESTINATARIO, None, lambda b, m: (b, m), 1024)
    assert recibido == (b"OGG_BYTES", "audio/ogg")
    assert canal.repositorio.obtener_medio("media_aud_1") is None
    assert canal._almacenamiento._almacen == {}
    assert len(transporte.peticiones) == 3


# ¤canal-whatsapp
def test_r8_sin_calificativos() -> None:
    privado = RAIZ / "features" / "canal_whatsapp" / "cliente_meta_internal.py"
    assert privado.is_file()

    fuente = (RAIZ / "features" / "canal_whatsapp" / "canal_whatsapp_service.py").read_text(encoding="utf-8")
    funciones = [
        n for n in ast.parse(fuente).body if isinstance(n, ast.FunctionDef) and n.name == "crear_cliente_meta"
    ]
    assert len(funciones) == 1

    documento = (RAIZ / "docs" / "modulos" / "canal_whatsapp.md").read_text(encoding="utf-8")
    encabezado = "\n## Cliente de Meta (T-432)"
    assert encabezado in documento
    seccion = documento.split(encabezado, 1)[1].split("\n## ", 1)[0]

    textos = (privado.read_text(encoding="utf-8"), ast.get_source_segment(fuente, funciones[0]) or "", seccion)
    for texto in textos:
        for tronco in ("adecuad", "conforme", "garantiz"):
            assert tronco not in texto.lower(), tronco


# ¤canal-whatsapp
def test_la_fabrica_es_de_la_compuerta() -> None:
    assert "crear_cliente_meta" in compuerta.__all__

    sala = RAIZ / "features" / "canal_whatsapp"
    for ruta in archivos_python("features", "app_core", "scripts"):
        if sala in ruta.parents:
            continue
        for nodo in ast.walk(ast.parse(ruta.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.Import):
                nombres = [alias.name for alias in nodo.names]
            elif isinstance(nodo, ast.ImportFrom):
                nombres = [nodo.module or "", *(alias.name for alias in nodo.names)]
            else:
                continue
            assert not any("cliente_meta_internal" in n for n in nombres), ruta
