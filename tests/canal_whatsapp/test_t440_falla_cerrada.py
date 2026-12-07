# ¤canal-whatsapp
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-440: sin cliente de Meta el canal falla cerrado y no registra identificadores (A1 a A13).

Sin red: ``httpx.MockTransport``. ``dobles.py`` no se toca. ``ErrorClienteMeta`` se construye con
``reintentable`` y, si aún no lo admite, se le pone el atributo, para que el rojo falle por aserción.
"""
from __future__ import annotations

import hashlib
import inspect
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

import httpx

from features.canal_whatsapp.canal_whatsapp_service import CanalWhatsappService, cargar_config
from features.canal_whatsapp.cliente_meta_internal import ClienteMeta, ErrorClienteMeta
from features.canal_whatsapp.envio_internal import GestorEnvio
from features.canal_whatsapp.medios_internal import AlmacenamientoMedios, GestorMedios
from features.canal_whatsapp.persistencia_internal import RepositorioCanal
from features.canal_whatsapp.tipos import ApiMetaNoDisponible, MensajeSaliente, Plantilla
from features.observabilidad.observabilidad_service import ObservabilidadService
from features.observabilidad.observabilidad_service import cargar_config as cargar_config_observabilidad
from tests.canal_whatsapp.dobles import ApiMetaSimulada, DobleObservabilidadService, DobleSeguridadService

HUESPED = "593991234567"
TOKEN = "tok-secreto-t440"
NUMERO = "123"
DESTINO_A13 = "593900000001"
TEXTO_A13 = "Texto privado del huesped T440"
MEDIO_REALISTA = "123456789000435"
HUELLA_REALISTA = "mnffcjhmahhhighie"


class _AlmacenEspia(AlmacenamientoMedios):
    def __init__(self) -> None:
        super().__init__()
        self.guardados: list[str] = []

    def guardar(self, medio_id: str, contenido: bytes, extension: str = "") -> str:
        self.guardados.append(medio_id)
        return super().guardar(medio_id, contenido, extension=extension)


class _ObservabilidadEspia:
    """Observabilidad real que además anota lo que recibe."""

    def __init__(self) -> None:
        self.real = ObservabilidadService(cargar_config_observabilidad())
        self.logs: list[dict[str, Any]] = []

    def __getattr__(self, nombre: str) -> Any:
        return getattr(self.real, nombre)

    def log(self, nivel: str, evento: str, **campos: Any) -> None:
        self.logs.append({"nivel": nivel, "evento": evento, **campos})
        self.real.log(nivel, evento, **campos)


class _ClienteGuion:
    """Cliente con ``enviar`` que sigue un guion: una excepción se lanza, otra cosa se devuelve."""

    def __init__(self, *pasos: Any) -> None:
        self.pasos = list(pasos)
        self.llamadas = 0

    def enviar(self, payload: dict[str, Any]) -> Any:
        self.llamadas += 1
        paso = self.pasos[min(self.llamadas, len(self.pasos)) - 1]
        if isinstance(paso, BaseException):
            raise paso
        return paso


def _capturar(funcion: Callable[[], Any]) -> BaseException | None:
    try:
        funcion()
    except BaseException as exc:  # noqa: BLE001 - el caso afirma el tipo
        return exc
    return None


def _error_meta(reintentable: bool) -> ErrorClienteMeta:
    try:
        return ErrorClienteMeta("Meta no respondió", reintentable=reintentable)  # type: ignore[call-arg]
    except TypeError:
        error = ErrorClienteMeta("Meta no respondió")
        error.reintentable = reintentable  # type: ignore[attr-defined]
        return error


def _servicio(
    cliente: Any,
    *,
    observabilidad: Any = None,
    almacen: AlmacenamientoMedios | None = None,
) -> tuple[CanalWhatsappService, list[float], list[dict[str, Any]]]:
    esperas: list[float] = []
    servicio = CanalWhatsappService(
        dict(cargar_config()),
        seguridad=DobleSeguridadService(),
        observabilidad=observabilidad if observabilidad is not None else DobleObservabilidadService(),
        cliente_http=cliente,
        almacenamiento=almacen,
        sleep_fn=esperas.append,
    )
    servicio.repositorio.guardar_mensaje_meta(
        mensaje_id="in_previo_t440",
        direccion="in",
        remitente_token=HUESPED,
        canal="huespedes",
        tipo="texto",
        estado="recibido",
        enviado_en=datetime.now(timezone.utc),
    )
    salientes: list[dict[str, Any]] = []
    original = servicio.repositorio.guardar_mensaje_meta

    def _espia(*args: Any, **kwargs: Any) -> None:
        if kwargs.get("direccion", args[1] if len(args) > 1 else None) == "out":
            salientes.append(dict(kwargs))
        original(*args, **kwargs)

    servicio.repositorio.guardar_mensaje_meta = _espia  # type: ignore[method-assign]
    return servicio, esperas, salientes


def _eventos(observabilidad: Any, evento: str) -> list[dict[str, Any]]:
    return [registro for registro in observabilidad.logs if registro["evento"] == evento]


def _huella(medio_id: str) -> str:
    hexa = hashlib.sha256(medio_id.encode("utf-8")).hexdigest()[:16]
    return "m" + hexa.translate(str.maketrans("0123456789abcdef", "abcdefghijklmnop"))


def test_r1_enviar() -> None:
    servicio, esperas, salientes = _servicio(None)
    error = _capturar(lambda: servicio.enviar(MensajeSaliente(destinatario=HUESPED, texto="Hola")))
    assert isinstance(error, ApiMetaNoDisponible), f"sin cliente se esperaba ApiMetaNoDisponible, salió {error!r}"
    assert salientes == [], "sin cliente no debe quedar mensaje saliente"
    assert esperas == [], "sin cliente no debe haber esperas de reintento"


def test_r1_plantilla() -> None:
    servicio, esperas, salientes = _servicio(None)
    servicio.aprobar_plantilla("instrucciones_checkin", True)
    plantilla = Plantilla(nombre="instrucciones_checkin", idioma="es", variables=("Juan", "Domo Bosque", "15:00"))
    error = _capturar(lambda: servicio.enviar_plantilla(HUESPED, plantilla))
    assert isinstance(error, ApiMetaNoDisponible), f"sin cliente se esperaba ApiMetaNoDisponible, salió {error!r}"
    assert salientes == [], "sin cliente no debe quedar la plantilla como enviada"
    assert esperas == []


def test_r2_respuesta_sin_id() -> None:
    cliente = _ClienteGuion({})
    servicio, _, salientes = _servicio(cliente)
    error = _capturar(lambda: servicio.enviar(MensajeSaliente(destinatario=HUESPED, texto="Hola")))
    assert isinstance(error, ApiMetaNoDisponible), f"sin messages[0].id se esperaba ApiMetaNoDisponible, salió {error!r}"
    assert salientes == [], "una respuesta sin id de Meta no puede quedar como sent"
    assert cliente.llamadas >= 1


def test_r3_sin_descarga() -> None:
    almacen = _AlmacenEspia()
    servicio, _, _ = _servicio(None, almacen=almacen)
    error = _capturar(lambda: servicio.descargar_medio("media_img_1"))
    assert isinstance(error, ApiMetaNoDisponible), f"sin cliente se esperaba ApiMetaNoDisponible, salió {error!r}"
    assert almacen.guardados == [], "sin cliente no debe guardarse contenido"
    assert servicio.repositorio.obtener_medio("media_img_1") is None, "sin cliente no debe quedar fila del medio"


def test_r3_medio_guardado() -> None:
    servicio, _, _ = _servicio(None)
    referencia = "s3://glamping-medios/whatsapp/media_guardado.jpg"
    servicio.repositorio.guardar_medio(
        medio_id="media_guardado",
        mensaje_id=None,
        medio_ref=referencia,
        tipo="imagen",
        bytes_len=3,
        expira_en=datetime.now(timezone.utc) + timedelta(days=1),
    )
    assert servicio.descargar_medio("media_guardado") == referencia


def test_r4_identificador_realista() -> None:
    assert _huella(MEDIO_REALISTA) == HUELLA_REALISTA
    observabilidad = _ObservabilidadEspia()
    servicio, _, _ = _servicio(ApiMetaSimulada(), observabilidad=observabilidad)
    resultado: list[str] = []
    error = _capturar(lambda: resultado.append(servicio.descargar_medio(MEDIO_REALISTA)))
    assert error is None, f"un medio_id numérico de Meta no debe romper el registro: {error!r}"
    assert resultado and resultado[0].startswith("s3://")
    descargas = _eventos(observabilidad, "MEDIO_DESCARGADO")
    assert len(descargas) == 1
    assert descargas[0].get("medio") == HUELLA_REALISTA


def test_r4_campos() -> None:
    observabilidad = DobleObservabilidadService()
    servicio, _, _ = _servicio(ApiMetaSimulada(), observabilidad=observabilidad)
    referencia = servicio.descargar_medio("media_img_1")
    descargas = _eventos(observabilidad, "MEDIO_DESCARGADO")
    assert len(descargas) == 1
    registro = descargas[0]
    assert registro.get("medio") == _huella("media_img_1")
    assert registro.get("bytes") == len(b"JPEG_BINARY_DATA")
    assert "medio_id" not in registro and "medio_ref" not in registro
    valores = json.dumps(registro, default=str)
    assert "media_img_1" not in valores and referencia not in valores


def test_r5_sin_telefono() -> None:
    observabilidad = _ObservabilidadEspia()
    cliente = _ClienteGuion(ConnectionError("Meta caída"))
    servicio, _, _ = _servicio(cliente, observabilidad=observabilidad)
    error = _capturar(lambda: servicio.enviar(MensajeSaliente(destinatario=HUESPED, texto="Hola")))
    assert isinstance(error, ApiMetaNoDisponible), f"se esperaba ApiMetaNoDisponible, salió {error!r}"
    fallidos = _eventos(observabilidad, "ENVIO_META_FALLIDO")
    assert len(fallidos) == 1
    assert HUESPED not in json.dumps(fallidos[0], default=str)


def test_r5_registro_sin_cliente() -> None:
    observabilidad = DobleObservabilidadService()
    servicio, _, _ = _servicio(None, observabilidad=observabilidad)
    _capturar(lambda: servicio.enviar(MensajeSaliente(destinatario=HUESPED, texto="Hola")))
    fallidos = _eventos(observabilidad, "ENVIO_META_FALLIDO")
    assert len(fallidos) == 1, "sin cliente debe quedar ENVIO_META_FALLIDO"
    assert fallidos[0].get("intentos") == 0
    assert "destinatario" not in fallidos[0]
    assert HUESPED not in json.dumps(fallidos[0], default=str)


def test_r6_sin_simulacion() -> None:
    for funcion in (GestorEnvio._ejecutar_con_reintentos, GestorMedios.descargar_medio):
        fuente = inspect.getsource(funcion)
        assert "simulated_media_content" not in fuente, funcion.__qualname__
        assert "uuid4" not in fuente, funcion.__qualname__


def test_r8_sin_reintento_si_meta_pudo_recibir() -> None:
    observabilidad = DobleObservabilidadService()
    cliente = _ClienteGuion(_error_meta(False))
    servicio, esperas, salientes = _servicio(cliente, observabilidad=observabilidad)
    error = _capturar(lambda: servicio.enviar(MensajeSaliente(destinatario=HUESPED, texto="Hola")))
    assert isinstance(error, ApiMetaNoDisponible), f"se esperaba ApiMetaNoDisponible, salió {error!r}"
    assert cliente.llamadas == 1, f"un error no reintentable se envió {cliente.llamadas} veces"
    assert esperas == []
    assert salientes == []
    fallidos = _eventos(observabilidad, "ENVIO_META_FALLIDO")
    assert len(fallidos) == 1
    assert fallidos[0].get("reintentable") is False
    assert fallidos[0].get("intentos") == 1

    cliente = _ClienteGuion(_error_meta(True), _error_meta(True), {"messages": [{"id": "wamid.REAL440"}]})
    servicio, esperas, _ = _servicio(cliente)
    resultado = servicio.enviar(MensajeSaliente(destinatario=HUESPED, texto="Hola"))
    assert cliente.llamadas == 3
    assert len(esperas) == 2
    assert resultado.estado == "sent" and resultado.mensaje_id == "wamid.REAL440"


def _cliente_meta(atender: Callable[[httpx.Request], httpx.Response]) -> ClienteMeta:
    return ClienteMeta(TOKEN, NUMERO, transporte=httpx.MockTransport(atender))


def test_r7_clasificacion_del_cliente() -> None:
    def lanza(tipo: type[Exception]) -> Callable[[httpx.Request], httpx.Response]:
        def atender(peticion: httpx.Request) -> httpx.Response:
            raise tipo("fallo de red con CUERPO-SECRETO", request=peticion)  # type: ignore[call-arg]

        return atender

    def responde(estado: int, cuerpo: Any) -> Callable[[httpx.Request], httpx.Response]:
        return lambda peticion: httpx.Response(estado, json=cuerpo)

    casos: list[tuple[str, Callable[[httpx.Request], httpx.Response], bool]] = [
        ("ConnectError", lanza(httpx.ConnectError), True),
        ("ConnectTimeout", lanza(httpx.ConnectTimeout), True),
        ("PoolTimeout", lanza(httpx.PoolTimeout), True),
        ("429", responde(429, {"error": "CUERPO-SECRETO"}), True),
        ("503", responde(503, {"error": "CUERPO-SECRETO"}), True),
        ("ReadTimeout", lanza(httpx.ReadTimeout), False),
        ("RemoteProtocolError", lanza(httpx.RemoteProtocolError), False),
        ("500", responde(500, {"error": "CUERPO-SECRETO"}), False),
        ("400", responde(400, {"error": "CUERPO-SECRETO"}), False),
        ("sin messages[0].id", responde(200, {"CUERPO-SECRETO": True}), False),
    ]
    payload = {"to": DESTINO_A13, "type": "text", "text": {"body": TEXTO_A13}}
    for nombre, atender, esperado in casos:
        error = _capturar(lambda: _cliente_meta(atender).enviar(payload))
        assert isinstance(error, ErrorClienteMeta), f"{nombre}: se esperaba ErrorClienteMeta, salió {error!r}"
        assert getattr(error, "reintentable", None) is esperado, f"{nombre}: reintentable debe ser {esperado}"
        texto = f"{error} {error!r}"
        for secreto in ("CUERPO-SECRETO", TOKEN, "graph.facebook.com", DESTINO_A13, TEXTO_A13):
            assert secreto not in texto, f"{nombre}: el error lleva {secreto!r}"


def test_r5_el_cliente_no_registra_logs_propios(caplog: Any) -> None:
    caplog.set_level(logging.DEBUG)
    guion: list[Any] = [
        httpx.Response(200, json={"messages": [{"id": "wamid.A13"}]}),
        httpx.Response(500, json={"error": "fallo"}),
        httpx.ReadTimeout,
    ]

    def atender(peticion: httpx.Request) -> httpx.Response:
        paso = guion.pop(0)
        if isinstance(paso, httpx.Response):
            return paso
        raise paso("lectura agotada", request=peticion)

    cliente = _cliente_meta(atender)
    payload = {"to": DESTINO_A13, "type": "text", "text": {"body": TEXTO_A13}}
    assert cliente.enviar(payload)["messages"][0]["id"] == "wamid.A13"
    assert isinstance(_capturar(lambda: cliente.enviar(payload)), ErrorClienteMeta)
    assert isinstance(_capturar(lambda: cliente.enviar(payload)), ErrorClienteMeta)
    assert guion == []

    propios = [r for r in caplog.records if r.name.startswith("features.canal_whatsapp.cliente_meta_internal")]
    assert propios == [], f"el cliente registró logs propios: {[r.getMessage() for r in propios]}"
    for registro in caplog.records:
        texto = registro.getMessage()
        for secreto in (DESTINO_A13, TEXTO_A13, TOKEN, "graph.facebook.com"):
            assert secreto not in texto, f"{registro.name} registró {secreto!r}"


def test_r5_campos_del_fallo_agotado() -> None:
    texto_error = "fallo 593991234567"
    observabilidad = DobleObservabilidadService()
    cliente = _ClienteGuion(RuntimeError(texto_error))
    esperas: list[float] = []
    gestor = GestorEnvio(
        {"reintentos": {"max": 3, "backoff_s": [1, 4, 10]}},
        RepositorioCanal(),
        cliente,
        observabilidad=observabilidad,
        sleep_fn=esperas.append,
    )
    assert gestor.max_reintentos == 3
    error = _capturar(
        lambda: gestor.enviar_mensaje(MensajeSaliente(destinatario=HUESPED, texto="Hola"), en_ventana=True)
    )
    assert isinstance(error, ApiMetaNoDisponible), f"se esperaba ApiMetaNoDisponible, salió {error!r}"
    assert cliente.llamadas == 4, f"con max_reintentos=3 se esperaban 4 llamadas, hubo {cliente.llamadas}"
    fallidos = _eventos(observabilidad, "ENVIO_META_FALLIDO")
    assert len(fallidos) == 1
    assert fallidos[0].get("error_clase") == "RuntimeError"
    assert fallidos[0].get("intentos") == 4, f"intentos debe ser el número de llamadas: {fallidos[0].get('intentos')!r}"
    for campo, valor in fallidos[0].items():
        assert texto_error not in str(valor) and HUESPED not in str(valor), f"el campo {campo!r} lleva el texto del error"


class _ClienteContado:
    """Cliente que cuenta cualquier llamada a sus métodos de envío o descarga."""

    def __init__(self) -> None:
        self.llamadas: list[str] = []

    def descargar(self, *args: Any, **kwargs: Any) -> bytes:
        self.llamadas.append("descargar")
        return b""


class _ClienteConEnviar(_ClienteContado):
    def enviar(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        self.llamadas.append("enviar")
        return {"messages": [{"id": "wamid.no_debio_llamarse"}]}


class _ClienteConPost(_ClienteContado):
    def post(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        self.llamadas.append("post")
        return {"messages": [{"id": "wamid.no_debio_llamarse"}]}


def test_r9_envio_disponible() -> None:
    """A15: envio_disponible() dice si hay cliente con enviar o post, sin llamar a Meta."""
    casos = (
        ("sin_cliente", lambda: None, False),
        ("sin_enviar_ni_post", _ClienteContado, False),
        ("con_enviar", _ClienteConEnviar, True),
        ("con_post", _ClienteConPost, True),
    )
    for nombre, fabrica, esperado in casos:
        cliente = fabrica()
        servicio, _, _ = _servicio(cliente)
        consulta = getattr(servicio, "envio_disponible", None)
        assert callable(consulta), "CanalWhatsappService no expone envio_disponible()"
        assert consulta() is esperado, nombre
        if cliente is not None:
            assert cliente.llamadas == [], f"{nombre}: envio_disponible() llamó al cliente: {cliente.llamadas}"
