# ¤canal-whatsapp
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-426: el canal entrega un audio a una función y lo elimina siempre (A1 a A17).

Los espías viven aquí; ``dobles.py`` no se toca. Lo que aún no existe se obtiene con ``getattr``.
"""
from __future__ import annotations

import hashlib
import inspect
import logging
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

from features.canal_whatsapp.canal_whatsapp_service import CanalWhatsappService, cargar_config
from features.canal_whatsapp.medios_internal import AlmacenamientoMedios, GestorMedios
from features.canal_whatsapp.persistencia_internal import RepositorioCanal
from features.canal_whatsapp.tipos import ErrorCanalWhatsapp, MedioNoPermitido
from features.observabilidad.observabilidad_service import ObservabilidadService
from features.observabilidad.observabilidad_service import cargar_config as cargar_config_observabilidad
from features.seguridad.seguridad_service import SeguridadService
from features.seguridad.tipos import Identidad, Rol
from tests.canal_whatsapp.dobles import ApiMetaSimulada, DobleObservabilidadService, DobleSeguridadService
from tests.conftest import RAIZ

REMITENTE = "593991234567"
AUDIO = b"OGG_OPUS_AUDIO_DATA"
MAXIMO = 1024


# ¤canal-whatsapp
class ApiEspia(ApiMetaSimulada):
    """``ApiMetaSimulada`` que cuenta las descargas."""

    def __init__(self) -> None:
        super().__init__()
        self.descargas: list[str] = []

    def descargar_medio_bytes(self, medio_id: str) -> tuple[bytes, str, str]:
        self.descargas.append(medio_id)
        return super().descargar_medio_bytes(medio_id)


# ¤canal-whatsapp
class ClientePorUrl:
    """Cliente por el camino de ``obtener_url_medio`` más ``descargar_bytes``."""

    def __init__(self, mime: str, contenido: bytes = AUDIO) -> None:
        self.mime = mime
        self.contenido = contenido

    def obtener_url_medio(self, medio_id: str) -> dict[str, str]:
        return {"url": "https://medios.invalid/audio", "mime_type": self.mime}

    def descargar_bytes(self, url: str) -> bytes:
        return self.contenido


# ¤canal-whatsapp
class AlmacenRoto(AlmacenamientoMedios):
    """Almacén cuyo borrado siempre falla; cuenta los intentos."""

    intentos = 0

    def eliminar(self, medio_ref: str) -> bool:
        self.intentos += 1
        raise OSError(f"almacen caido {medio_ref}")


# ¤canal-whatsapp
class RepositorioRoto(RepositorioCanal):
    """Repositorio cuyo borrado de la fila siempre falla; cuenta los intentos."""

    intentos = 0

    def eliminar_medio(self, medio_id: str) -> bool:
        self.intentos += 1
        raise OSError(f"tabla caida {medio_id}")


# ¤canal-whatsapp
class Usar:
    """Función ``usar`` espía."""

    def __init__(self, resultado: Any = "transcrito", error: BaseException | None = None) -> None:
        self.llamadas: list[tuple[bytes, str]] = []
        self.resultado = resultado
        self.error = error

    def __call__(self, contenido: bytes, mime: str) -> Any:
        self.llamadas.append((contenido, mime))
        if self.error is not None:
            raise self.error
        return self.resultado


_SIN = object()


# ¤canal-whatsapp
def _servicio(
    cliente: Any = _SIN,
    seguridad: Any = _SIN,
    observabilidad: Any = _SIN,
    almacen: AlmacenamientoMedios | None = None,
    repositorio: RepositorioCanal | None = None,
) -> CanalWhatsappService:
    return CanalWhatsappService(
        dict(cargar_config()),
        seguridad=DobleSeguridadService() if seguridad is _SIN else seguridad,
        observabilidad=DobleObservabilidadService() if observabilidad is _SIN else observabilidad,
        cliente_http=ApiEspia() if cliente is _SIN else cliente,
        almacenamiento=almacen or AlmacenamientoMedios(),
        repositorio=repositorio or RepositorioCanal(),
        sleep_fn=lambda _: None,
    )


# ¤canal-whatsapp
def _con_audio(
    servicio: CanalWhatsappService,
    medio_id: str,
    usar: Usar,
    remitente: str | None = REMITENTE,
    max_bytes: int = MAXIMO,
) -> Any:
    metodo = getattr(servicio, "con_audio", None)
    assert metodo is not None, "falta CanalWhatsappService.con_audio"
    assert getattr(AlmacenamientoMedios, "eliminar", None) is not None, "falta AlmacenamientoMedios.eliminar"
    return metodo(medio_id, remitente, None, usar, max_bytes)


# ¤canal-whatsapp
def _almacen_vacio(servicio: CanalWhatsappService) -> bool:
    return servicio._almacenamiento._almacen == {}


# ¤canal-whatsapp
def _sin_rastro_guardado(servicio: CanalWhatsappService, medio_id: str) -> None:
    assert _almacen_vacio(servicio), "el contenido sigue en el almacén"
    assert servicio.repositorio.obtener_medio(medio_id) is None, "la fila de canal.medios sigue"


# ¤canal-whatsapp
def _huella(medio_id: str) -> str:
    hexa = hashlib.sha256(medio_id.encode("utf-8")).hexdigest()[:16]
    return "m" + hexa.translate(str.maketrans("0123456789abcdef", "abcdefghijklmnop"))


# ¤canal-whatsapp
def _logs_no_eliminado(observabilidad: DobleObservabilidadService) -> list[dict[str, Any]]:
    return [r for r in observabilidad.logs if r["evento"] == "AUDIO_NO_ELIMINADO"]


# ¤canal-whatsapp
def _contiene(objeto: Any, marca: bytes, excluido: Any, vistos: set[int]) -> bool:
    """Busca ``marca`` en profundidad sin entrar en ``excluido`` (por identidad)."""
    if objeto is excluido or id(objeto) in vistos:
        return False
    vistos.add(id(objeto))
    if isinstance(objeto, (bytes, bytearray, memoryview)):
        return marca in bytes(objeto)
    if isinstance(objeto, str):
        return marca.decode("ascii") in objeto
    hijos: list[Any] = []
    if isinstance(objeto, dict):
        hijos = [*objeto.keys(), *objeto.values()]
    elif isinstance(objeto, (list, tuple, set, frozenset)) or type(objeto).__name__ == "deque":
        hijos = list(objeto)
    elif not isinstance(objeto, type) and not inspect.ismodule(objeto):
        hijos = list(getattr(objeto, "__dict__", {}).values())
        for clase in type(objeto).__mro__:
            ranuras = clase.__dict__.get("__slots__", ())
            for nombre in (ranuras,) if isinstance(ranuras, str) else ranuras:
                hijos.append(getattr(objeto, nombre, None))
        if isinstance(objeto, BaseException):
            hijos.extend(objeto.args)
        if inspect.isfunction(objeto):
            hijos.extend(celda.cell_contents for celda in objeto.__closure__ or ())
            hijos.extend(objeto.__defaults__ or ())
    return any(_contiene(h, marca, excluido, vistos) for h in hijos)


# ¤canal-whatsapp
def test_r2_entrega_bytes_y_mime() -> None:
    usar = Usar(resultado=object())
    assert _con_audio(_servicio(), "media_aud_1", usar) is usar.resultado
    assert usar.llamadas == [(AUDIO, "audio/ogg")]

    por_url = Usar()
    servicio = _servicio(cliente=ClientePorUrl("audio/ogg; codecs=opus"))
    assert _con_audio(servicio, "media_url_1", por_url) == "transcrito"
    assert por_url.llamadas == [(AUDIO, "audio/ogg")]

    normalizado = Usar()
    _con_audio(_servicio(cliente=ClientePorUrl("audio/OGG ; codecs=opus")), "media_url_2", normalizado)
    assert normalizado.llamadas == [(AUDIO, "audio/ogg")]

    tabla = {
        ".ogg": "audio/ogg", ".opus": "audio/ogg", ".mp3": "audio/mpeg", ".m4a": "audio/mp4",
        ".aac": "audio/aac", ".amr": "audio/amr", ".wav": "audio/wav", ".xyz": "application/octet-stream",
    }
    for extension, mime in tabla.items():
        api = ApiEspia()
        api.medios_almacenados["media_ext"] = (AUDIO, "audio", extension)
        recibido = Usar()
        _con_audio(_servicio(cliente=api), "media_ext", recibido)
        assert recibido.llamadas == [(AUDIO, mime)], extension


# ¤canal-whatsapp
def test_r3_se_elimina_con_exito() -> None:
    servicio = _servicio()
    visto: dict[str, Any] = {}

    def usar(contenido: bytes, mime: str) -> str:
        fila = servicio.repositorio.obtener_medio("media_aud_1")
        visto["fila"] = fila
        visto["existe"] = fila is not None and servicio._almacenamiento.existe(fila.medio_ref)
        return "ok"

    assert _con_audio(servicio, "media_aud_1", usar) == "ok"
    assert visto["fila"] is not None, "la fila debe existir antes de llamar a usar"
    assert visto["existe"] is True, "el contenido debe existir dentro de usar"
    assert visto["fila"].expira_en > datetime.now(timezone.utc) + timedelta(days=1)
    assert servicio._almacenamiento.existe(visto["fila"].medio_ref) is False
    _sin_rastro_guardado(servicio, "media_aud_1")


# ¤canal-whatsapp
def test_r3_se_elimina_si_usar_falla() -> None:
    servicio = _servicio()
    error = RuntimeError("fallo de usar")
    usar = Usar(error=error)
    with pytest.raises(RuntimeError) as capturado:
        _con_audio(servicio, "media_aud_1", usar)
    assert capturado.value is error
    assert len(usar.llamadas) == 1
    _sin_rastro_guardado(servicio, "media_aud_1")


# ¤canal-whatsapp
def test_r1_solo_audio_y_se_elimina() -> None:
    for medio_id in ("media_img_1", "media_doc_1"):
        servicio = _servicio()
        usar = Usar()
        with pytest.raises(MedioNoPermitido) as capturado:
            _con_audio(servicio, medio_id, usar)
        assert "no_es_audio" in capturado.value.mensaje_usuario
        assert usar.llamadas == []
        _sin_rastro_guardado(servicio, medio_id)


# ¤canal-whatsapp
def test_r1_demasiado_grande_se_elimina() -> None:
    api = ApiEspia()
    api.medios_almacenados["media_aud_grande"] = (b"x" * 11, "audio", ".ogg")
    api.medios_almacenados["media_aud_justo"] = (b"x" * 10, "audio", ".ogg")
    servicio = _servicio(cliente=api)
    usar = Usar()
    with pytest.raises(MedioNoPermitido) as capturado:
        _con_audio(servicio, "media_aud_grande", usar, max_bytes=10)
    assert "audio_demasiado_grande" in capturado.value.mensaje_usuario
    assert usar.llamadas == []
    _sin_rastro_guardado(servicio, "media_aud_grande")

    # El límite exacto no es "más de max_bytes".
    justo = Usar()
    _con_audio(servicio, "media_aud_justo", justo, max_bytes=10)
    assert len(justo.llamadas) == 1


# ¤canal-whatsapp
def test_r1_remitente_bloqueado() -> None:
    # El doble bloquea por las dos vías; el segundo, solo por es_remitente_bloqueado.
    class SoloLista(DobleSeguridadService):
        def identificar(self, remitente: str) -> Identidad:
            return Identidad(remitente_token="tok", rol=Rol.HUESPED_ACTIVO)

    for seguridad in (DobleSeguridadService(), SoloLista()):
        seguridad.bloquear(REMITENTE)
        api = ApiEspia()
        servicio = _servicio(cliente=api, seguridad=seguridad)
        usar = Usar()
        with pytest.raises(MedioNoPermitido):
            _con_audio(servicio, "media_aud_1", usar)
        assert usar.llamadas == []
        assert api.descargas == []
        _sin_rastro_guardado(servicio, "media_aud_1")


# ¤canal-whatsapp
def test_r3_los_dos_borrados_se_intentan() -> None:
    almacen = AlmacenRoto()
    servicio = _servicio(almacen=almacen)
    usar = Usar()
    try:
        _con_audio(servicio, "media_aud_1", usar)
    except (OSError, ErrorCanalWhatsapp):
        pass  # qué sale lo fija A8
    assert len(usar.llamadas) == 1
    assert almacen.intentos >= 1
    assert servicio.repositorio.obtener_medio("media_aud_1") is None, "no se borró la fila"

    repositorio = RepositorioRoto()
    servicio = _servicio(repositorio=repositorio)
    try:
        _con_audio(servicio, "media_aud_1", Usar())
    except (OSError, ErrorCanalWhatsapp):
        pass
    assert repositorio.intentos >= 1
    assert _almacen_vacio(servicio), "no se borró el contenido"


# ¤canal-whatsapp
def test_r4_borrado_fallido_no_es_silencioso(caplog: pytest.LogCaptureFixture) -> None:
    medio_id = "media_aud_1"
    mensajes: set[str] = set()
    for piezas in ({"almacen": AlmacenRoto()}, {"repositorio": RepositorioRoto()}):
        observabilidad = DobleObservabilidadService()
        servicio = _servicio(observabilidad=observabilidad, **piezas)
        usar = Usar()
        with pytest.raises(ErrorCanalWhatsapp) as capturado:
            _con_audio(servicio, medio_id, usar)
        assert len(usar.llamadas) == 1
        assert capturado.value.codigo == "audio_no_eliminado"
        mensaje = capturado.value.mensaje_usuario
        assert mensaje and "¤" not in mensaje and medio_id not in mensaje
        mensajes.add(mensaje)

        registros = _logs_no_eliminado(observabilidad)
        assert registros, "no hay log AUDIO_NO_ELIMINADO"
        for registro in registros:
            assert registro["nivel"] == "ERROR"
            assert registro["medio"] == _huella(medio_id)
            assert registro["error"] == "OSError"
            assert medio_id not in repr(registro)
            assert AUDIO.decode("ascii") not in repr(registro)
    assert mensajes == {"No se pudo completar el procesamiento del audio."}

    # Sin observabilidad, el registro va por logging.
    caplog.clear()
    servicio = _servicio(observabilidad=None, almacen=AlmacenRoto())
    with caplog.at_level(logging.DEBUG), pytest.raises(ErrorCanalWhatsapp):
        _con_audio(servicio, medio_id, Usar())
    errores = [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR]
    assert any("AUDIO_NO_ELIMINADO" in m for m in errores), "sin log de error por logging"
    assert all(medio_id not in m and AUDIO.decode("ascii") not in m for m in errores)


# ¤canal-whatsapp
def test_r3_la_excepcion_de_usar_no_se_oculta() -> None:
    for piezas in ({"almacen": AlmacenRoto()}, {"repositorio": RepositorioRoto()}):
        observabilidad = DobleObservabilidadService()
        servicio = _servicio(observabilidad=observabilidad, **piezas)
        error = RuntimeError("fallo de usar")
        try:
            _con_audio(servicio, "media_aud_1", Usar(error=error))
        except AssertionError:
            raise
        except Exception as exc:
            assert exc is error, f"salió {type(exc).__name__} en lugar de la excepción de usar"
        else:
            pytest.fail("la excepción de usar se perdió")
        assert _logs_no_eliminado(observabilidad), "el borrado fallido quedó sin log"


# ¤canal-whatsapp
def test_r6_audio_ya_guardado() -> None:
    api = ApiEspia()
    seguridad = DobleSeguridadService()
    servicio = _servicio(cliente=api, seguridad=seguridad)
    medio_ref = servicio.descargar_medio("media_aud_1", remitente=REMITENTE)
    # Si se volviera a descargar, llegarían otros bytes.
    api.medios_almacenados["media_aud_1"] = (b"OTROS_BYTES", "audio", ".ogg")
    api.descargas.clear()

    # La seguridad va primero también con un audio ya guardado.
    seguridad.bloquear(REMITENTE)
    bloqueado = Usar()
    with pytest.raises(MedioNoPermitido):
        _con_audio(servicio, "media_aud_1", bloqueado)
    assert bloqueado.llamadas == []
    seguridad.desbloquear(REMITENTE)

    usar = Usar()
    _con_audio(servicio, "media_aud_1", usar)
    assert usar.llamadas == [(AUDIO, "audio/ogg")]
    assert api.descargas == []
    assert servicio._almacenamiento.existe(medio_ref) is False
    _sin_rastro_guardado(servicio, "media_aud_1")

    sin_extension = servicio._almacenamiento.guardar("media_aud_sin_ext", AUDIO)
    servicio.repositorio.guardar_medio(
        medio_id="media_aud_sin_ext",
        mensaje_id=None,
        medio_ref=sin_extension,
        tipo="audio",
        bytes_len=len(AUDIO),
        expira_en=datetime.now(timezone.utc) + timedelta(days=90),
    )
    generico = Usar()
    _con_audio(servicio, "media_aud_sin_ext", generico)
    assert generico.llamadas == [(AUDIO, "application/octet-stream")]
    _sin_rastro_guardado(servicio, "media_aud_sin_ext")


# ¤canal-whatsapp
def test_r5_sin_rastro(caplog: pytest.LogCaptureFixture) -> None:
    marca = b"MARCA_DE_AUDIO_EFIMERO"
    api = ApiEspia()
    api.medios_almacenados["media_aud_marca"] = (marca, "audio", ".ogg")
    api.medios_almacenados["media_img_marca"] = (marca, "imagen", ".jpg")
    observabilidad = DobleObservabilidadService()
    servicio = _servicio(cliente=api, observabilidad=observabilidad)
    excepciones: list[BaseException] = []

    with caplog.at_level(logging.DEBUG):
        usar = Usar(resultado=None)
        _con_audio(servicio, "media_aud_marca", usar)
        assert usar.llamadas == [(marca, "audio/ogg")]
        assert not _contiene(vars(servicio), marca, api, set()), "los bytes quedan en el servicio"

        for medio_id, max_bytes in (("media_img_marca", MAXIMO), ("media_aud_marca", len(marca) - 1)):
            with pytest.raises(MedioNoPermitido) as capturado:
                _con_audio(servicio, medio_id, Usar(), max_bytes=max_bytes)
            excepciones.append(capturado.value)

    assert not _contiene(vars(servicio), marca, api, set()), "los bytes quedan en el servicio"
    texto_marca = marca.decode("ascii")
    for exc in excepciones:
        assert isinstance(exc, MedioNoPermitido)
        textos = f"{exc!s} {exc!r} {exc.args!r} {exc.mensaje_usuario} {exc.detalle_tecnico}"
        assert texto_marca not in textos

    registros = repr(observabilidad.logs) + " ".join(f"{r.getMessage()} {r.__dict__!r}" for r in caplog.records)
    assert texto_marca not in registros
    assert "MEDIO_DESCARGADO" not in registros
    # Ni el medio_id en claro ni el medio_ref en ningún registro.
    for prohibido in ("media_aud_marca", "media_img_marca", "s3://"):
        assert prohibido not in registros, prohibido


# ¤canal-whatsapp
def test_r7_descargar_medio_no_cambia() -> None:
    servicio = _servicio()
    medio_ref = servicio.descargar_medio("media_img_1", remitente=REMITENTE)
    assert medio_ref.startswith("s3://glamping-medios/whatsapp/media_img_1")
    assert servicio._almacenamiento.obtener(medio_ref) == b"JPEG_BINARY_DATA"
    fila = servicio.repositorio.obtener_medio("media_img_1")
    assert fila is not None and fila.medio_ref == medio_ref and fila.tipo == "imagen"
    assert servicio.descargar_medio("media_img_1", remitente=REMITENTE) == medio_ref


# ¤canal-whatsapp
def test_r8_sin_calificativos() -> None:
    funciones = {
        "CanalWhatsappService.con_audio": getattr(CanalWhatsappService, "con_audio", None),
        "AlmacenamientoMedios.eliminar": getattr(AlmacenamientoMedios, "eliminar", None),
        "RepositorioCanal.eliminar_medio": getattr(RepositorioCanal, "eliminar_medio", None),
    }
    textos: dict[str, str] = {}
    for nombre, funcion in funciones.items():
        assert funcion is not None, f"falta {nombre}"
        textos[nombre] = (inspect.getcomments(funcion) or "") + inspect.getsource(funcion)
    gestor = getattr(GestorMedios, "con_audio", None)
    if gestor is not None:
        textos["GestorMedios.con_audio"] = (inspect.getcomments(gestor) or "") + inspect.getsource(gestor)

    documento = (RAIZ / "docs" / "modulos" / "canal_whatsapp.md").read_text(encoding="utf-8")
    seccion = re.search(r"^## Audio efímero \(T-426\)[ \t]*$.*?(?=^## |\Z)", documento, re.M | re.S)
    assert seccion is not None, "falta la sección '## Audio efímero (T-426)'"
    textos["docs/modulos/canal_whatsapp.md"] = seccion.group(0)

    for nombre, texto in textos.items():
        for tronco in ("adecuad", "conforme", "garantiz"):
            assert tronco not in texto.lower(), f"{nombre} contiene «{tronco}»"


# ¤canal-whatsapp
def test_r1_seguridad_real_falla_cerrada() -> None:
    class SoloIdentificar:
        def identificar(self, remitente: str) -> Identidad:
            return Identidad(remitente_token="tok", rol=Rol.DESCONOCIDO)

    class IdentificarRoto:
        def identificar(self, remitente: str) -> Identidad:
            raise RuntimeError("seguridad caida")

    real = SeguridadService()
    admin = Identidad(remitente_token="tok_admin", rol=Rol.ADMINISTRADOR, sujeto_id=str(uuid.uuid4()))
    bloqueado = "593990000002"
    real.bloquear_numero(admin, bloqueado, "prueba")

    casos: list[tuple[str, Any, str | None, str]] = [
        ("rol desconocido", SoloIdentificar(), REMITENTE, ""),
        ("identificar lanza", IdentificarRoto(), REMITENTE, ""),
        ("sin ningun metodo", object(), REMITENTE, "seguridad_no_disponible"),
        ("sin remitente", DobleSeguridadService(), None, "seguridad_no_disponible"),
        ("sin seguridad", None, REMITENTE, "seguridad_no_disponible"),
        ("SeguridadService real bloqueado", real, bloqueado, ""),
    ]
    for nombre, seguridad, remitente, motivo in casos:
        api = ApiEspia()
        servicio = _servicio(cliente=api, seguridad=seguridad)
        usar = Usar()
        try:
            _con_audio(servicio, "media_aud_1", usar, remitente=remitente)
        except MedioNoPermitido as exc:
            assert motivo in exc.mensaje_usuario, nombre
        except AssertionError:
            raise
        except Exception as exc:
            pytest.fail(f"{nombre}: salió {type(exc).__name__}, no MedioNoPermitido")
        else:
            pytest.fail(f"{nombre}: no lanzó MedioNoPermitido")
        assert usar.llamadas == [], nombre
        assert api.descargas == [], nombre
        _sin_rastro_guardado(servicio, "media_aud_1")

    # Control: la seguridad real, sin bloqueo, deja pasar el audio.
    permitido = Usar()
    _con_audio(_servicio(seguridad=real), "media_aud_1", permitido)
    assert permitido.llamadas == [(AUDIO, "audio/ogg")]


# ¤canal-whatsapp
def test_r9_sin_cliente_no_hay_audio() -> None:
    class SoloUrl:
        def obtener_url_medio(self, medio_id: str) -> dict[str, str]:
            return {"url": "https://medios.invalid/audio", "mime_type": "audio/ogg"}

    class SoloBytes:
        def descargar_bytes(self, url: str) -> bytes:
            return AUDIO

    for cliente in (None, object(), SoloUrl(), SoloBytes()):
        servicio = _servicio(cliente=cliente)
        usar = Usar()
        try:
            _con_audio(servicio, "media_aud_1", usar)
        except MedioNoPermitido as exc:
            assert "cliente_no_configurado" in exc.mensaje_usuario, type(cliente).__name__
        except AssertionError:
            raise
        except Exception as exc:
            pytest.fail(f"{type(cliente).__name__}: salió {type(exc).__name__}, no MedioNoPermitido")
        else:
            pytest.fail(f"{type(cliente).__name__}: no lanzó MedioNoPermitido")
        assert usar.llamadas == []
        _sin_rastro_guardado(servicio, "media_aud_1")


# ¤canal-whatsapp
def test_r6_un_medio_guardado_que_no_es_audio_se_conserva() -> None:
    servicio = _servicio()
    medio_ref = servicio.descargar_medio("media_img_1", remitente=REMITENTE)
    usar = Usar()
    with pytest.raises(MedioNoPermitido) as capturado:
        _con_audio(servicio, "media_img_1", usar)
    assert "no_es_audio" in capturado.value.mensaje_usuario
    assert usar.llamadas == []
    assert servicio._almacenamiento.obtener(medio_ref) == b"JPEG_BINARY_DATA", "se eliminó el contenido"
    assert servicio.repositorio.obtener_medio("media_img_1") is not None, "se eliminó la fila"


# ¤canal-whatsapp
def test_r4_el_registro_no_se_rechaza_por_el_identificador() -> None:
    medio_id = "123456789000435"
    huella = "mnffcjhmahhhighie"
    assert _huella(medio_id) == huella
    api = ApiEspia()
    api.medios_almacenados[medio_id] = (AUDIO, "audio", ".ogg")
    observabilidad = ObservabilidadService(cargar_config_observabilidad())
    servicio = _servicio(cliente=api, observabilidad=observabilidad, almacen=AlmacenRoto())

    salida: BaseException | None = None
    try:
        _con_audio(servicio, medio_id, Usar())
    except AssertionError:
        raise
    except Exception as exc:
        salida = exc
    assert isinstance(salida, ErrorCanalWhatsapp), f"salió {type(salida).__name__}"
    assert salida.codigo == "audio_no_eliminado"
    lineas = [x for x in observabilidad._logger.lineas() if "AUDIO_NO_ELIMINADO" in x]
    assert lineas and huella in lineas[0], "el registro no llegó a la observabilidad real"
    assert medio_id not in lineas[0]
