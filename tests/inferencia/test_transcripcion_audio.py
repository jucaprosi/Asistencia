# ¤inferencia
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-425: ``InferenciaService.transcribir``, el audio se transcribe con Gemini en Vertex y se descarta.

El cliente de ``google-genai`` es un doble inyectado con ``inyectar_cliente_de_prueba``: ninguna prueba sale a la
red. ``transcribir`` y ``Transcripcion`` se obtienen con ``getattr`` para que el rojo falle por aserción.
"""
from __future__ import annotations

import ast
import base64
import dataclasses
import inspect
import logging
import math
import re
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable

import pytest

from features.inferencia import inferencia_service as modulo
from features.inferencia import tipos
from features.inferencia.inferencia_service import InferenciaService, cargar_config
from features.inferencia.tipos import (
    InferenciaNoDisponible,
    MensajeNeutro,
    PeticionInferencia,
    RespuestaNoUtilizable,
    TiempoAgotado,
    UsoTokens,
)

RAIZ = Path(__file__).resolve().parents[2]
ENTORNO = {"GOOGLE_CLOUD_PROJECT": "proyecto-de-prueba", "VERTEX_LOCATION": "us"}
INSTRUCCION = "Transcribe el audio al español, palabra por palabra. No respondas ni agregues nada."
AUDIO_ESPERADO = {
    "mimes_permitidos": ["audio/ogg", "audio/mpeg", "audio/mp4", "audio/aac", "audio/amr"],
    "max_bytes": 2097152,
    "bytes_por_token_estimado": 4,
    "instruccion": INSTRUCCION,
}
MARCA = b"VOZ-MARCA-T425"


def _audio(tamano: int = 1000) -> bytes:
    """Bytes de prueba con una marca reconocible; no es una voz real."""
    cuerpo = (b"OggS" + MARCA) * (tamano // (4 + len(MARCA)) + 1)
    return cuerpo[:tamano]


@pytest.fixture(autouse=True)
def _sin_claves(monkeypatch: pytest.MonkeyPatch) -> None:
    for clave in ("GOOGLE_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(clave, raising=False)


@pytest.fixture(autouse=True)
def _sin_espera_real(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(modulo.time, "sleep", lambda segundos: None)


# ¤inferencia
class ErrorProveedor(Exception):
    def __init__(self, code: int) -> None:
        super().__init__(f"error {code}")
        self.code = code


# ¤inferencia
def _respuesta(texto: str | None = "hola", final: str = "STOP", entrada: int = 10, salida: int = 5,
               sin_candidatos: bool = False) -> Any:
    uso = SimpleNamespace(prompt_token_count=entrada, candidates_token_count=salida, thoughts_token_count=0)
    if sin_candidatos:
        return SimpleNamespace(candidates=[], usage_metadata=uso)
    parte = SimpleNamespace(text=texto, function_call=None, thought_signature=None)
    candidato = SimpleNamespace(
        content=SimpleNamespace(role="model", parts=[parte] if texto is not None else []), finish_reason=final
    )
    return SimpleNamespace(candidates=[candidato], usage_metadata=uso)


# ¤inferencia
class Guion:
    """Doble de ``genai.Client``: registra los argumentos y consume una respuesta o excepción por llamada."""

    def __init__(self, *pasos: Any) -> None:
        self.pasos = list(pasos)
        self.llamadas: list[dict[str, Any]] = []
        self.models = SimpleNamespace(generate_content=self._generar)

    def _generar(self, *, model: str, contents: Any, config: Any = None) -> Any:
        self.llamadas.append({"model": model, "contents": list(contents), "config": config})
        paso = self.pasos.pop(0) if self.pasos else _respuesta()
        if isinstance(paso, BaseException):
            raise paso
        return paso


# ¤inferencia
class Cuota:
    """Cuota espía: registra reservas y conciliaciones."""

    def __init__(self, permitir: bool = True) -> None:
        self.permitir = permitir
        self.reservas: list[Decimal] = []
        self.conciliaciones: list[tuple[Decimal, Decimal]] = []

    def reservar(self, costo: Decimal) -> bool:
        self.reservas.append(costo)
        return self.permitir

    def conciliar(self, reservado: Decimal, real: Decimal) -> None:
        self.conciliaciones.append((reservado, real))


# ¤inferencia
class CuotaQueFallaAlConciliar(Cuota):
    def conciliar(self, reservado: Decimal, real: Decimal) -> None:
        raise RuntimeError("base caida")


# ¤inferencia
def _transcribir_de(servicio: InferenciaService) -> Callable[..., Any]:
    metodo = getattr(servicio, "transcribir", None)
    assert metodo is not None, "T-425: falta InferenciaService.transcribir"
    return metodo


# ¤inferencia
def _clase_transcripcion() -> type:
    clase = getattr(tipos, "Transcripcion", None)
    assert clase is not None, "T-425: falta Transcripcion en features/inferencia/tipos.py"
    return clase


# ¤inferencia
def _config_audio() -> dict[str, Any]:
    audio = cargar_config().get("audio")
    assert isinstance(audio, dict), "T-425: falta la clave audio en config_inferencia.yaml"
    return audio


# ¤inferencia
def _servicio(*pasos: Any, cuota: Any = None, entorno: dict[str, str] | None = None) -> tuple[InferenciaService, Guion, Any]:
    cuota = Cuota() if cuota is None else cuota
    guion = Guion(*pasos)
    servicio = InferenciaService(ENTORNO if entorno is None else entorno, cuota=cuota)
    servicio.inyectar_cliente_de_prueba(guion)
    return servicio, guion, cuota


# ¤inferencia
def _modelo_economico() -> str:
    return str(cargar_config()["modelos_permitidos"]["economico"])


# ¤inferencia
def test_r4_transcribe_y_cuesta() -> None:
    Transcripcion = _clase_transcripcion()
    servicio, guion, _ = _servicio(_respuesta(" hola, quiero reservar \n", entrada=120, salida=30))
    transcribir = _transcribir_de(servicio)
    parametros = list(inspect.signature(transcribir).parameters.values())
    assert [p.name for p in parametros] == ["audio", "mime", "plazo_s", "perfil"]
    assert parametros[-1].default == "economico"

    resultado = transcribir(_audio(1000), "audio/ogg; codecs=opus", 10.0)

    modelo = _modelo_economico()
    costo = servicio._costo(modelo, 120, 30)
    assert isinstance(resultado, Transcripcion)
    assert resultado.texto == "hola, quiero reservar"
    assert resultado.modelo == modelo
    assert guion.llamadas[0]["model"] == modelo
    assert costo > 0
    assert resultado.costo_usd == costo
    assert resultado.uso == UsoTokens(120, 30, costo)


# ¤inferencia
def test_r1_entrada_invalida_no_gasta() -> None:
    maximo = int(_config_audio()["max_bytes"])
    casos = [
        (_audio(1000), "video/mp4", "audio_formato_no_permitido"),
        (b"", "audio/ogg", "audio_tamano_invalido"),
        (_audio(maximo + 1), "audio/ogg", "audio_tamano_invalido"),
    ]
    for audio, mime, motivo in casos:
        servicio, guion, cuota = _servicio()
        transcribir = _transcribir_de(servicio)
        with pytest.raises(InferenciaNoDisponible) as info:
            transcribir(audio, mime, 10.0)
        assert not isinstance(info.value, (TiempoAgotado, RespuestaNoUtilizable)), mime
        assert str(info.value) == motivo, (len(audio), mime)
        assert cuota.reservas == [], f"{motivo}: reservó cuota"
        assert guion.llamadas == [], f"{motivo}: llamó al proveedor"

    # El borde superior se acepta.
    servicio, guion, _ = _servicio(_respuesta("listo"))
    assert _transcribir_de(servicio)(_audio(maximo), "audio/ogg", 10.0).texto == "listo"
    assert len(guion.llamadas) == 1


# ¤inferencia
def test_r1_mime_sin_parametros_ni_mayusculas() -> None:
    for mime in ("AUDIO/OGG; codecs=opus", "audio/ogg;codecs=opus", " Audio/MPEG ", "audio/amr"):
        servicio, guion, _ = _servicio(_respuesta("aceptado"))
        assert _transcribir_de(servicio)(_audio(), mime, 10.0).texto == "aceptado", mime
        assert len(guion.llamadas) == 1, mime


# ¤inferencia
def test_r2_tope_diario_y_reserva_por_tamano() -> None:
    servicio, guion, cuota = _servicio(cuota=Cuota(permitir=False))
    with pytest.raises(InferenciaNoDisponible) as info:
        _transcribir_de(servicio)(_audio(), "audio/ogg", 10.0)
    assert str(info.value) == "tope_diario_alcanzado"
    assert guion.llamadas == []

    config = cargar_config()
    por_token = int(_config_audio()["bytes_por_token_estimado"])
    maximo_salida = int(config["max_output_tokens"])
    modelo = _modelo_economico()
    reservas: list[Decimal] = []
    for tamano in (1001, 1_000_000):
        servicio, _, cuota = _servicio()
        _transcribir_de(servicio)(_audio(tamano), "audio/ogg", 10.0)
        assert cuota.reservas == [servicio._costo(modelo, math.ceil(tamano / por_token), maximo_salida)], tamano
        reservas.append(cuota.reservas[0])
    assert reservas[1] > reservas[0]


# ¤inferencia
def test_r2_falla_cerrada_y_lista_blanca(monkeypatch: pytest.MonkeyPatch) -> None:
    servicio, guion, cuota = _servicio(entorno={})
    with pytest.raises(InferenciaNoDisponible) as info:
        _transcribir_de(servicio)(_audio(), "audio/ogg", 10.0)
    assert str(info.value) == "proyecto_no_configurado"
    assert guion.llamadas == [] and cuota.reservas == []

    monkeypatch.setenv("GEMINI_API_KEY", "x")
    servicio, guion, cuota = _servicio()
    with pytest.raises(InferenciaNoDisponible) as info:
        _transcribir_de(servicio)(_audio(), "audio/ogg", 10.0)
    assert str(info.value) == "clave_api_presente"
    assert guion.llamadas == [] and cuota.reservas == []
    monkeypatch.delenv("GEMINI_API_KEY")

    servicio, guion, cuota = _servicio()
    with pytest.raises(InferenciaNoDisponible) as info:
        _transcribir_de(servicio)(_audio(), "audio/ogg", 10.0, perfil="otro")
    assert str(info.value) == "perfil_no_permitido"
    assert guion.llamadas == [] and cuota.reservas == []

    # El perfil principal también está en la lista blanca.
    servicio, guion, _ = _servicio()
    _transcribir_de(servicio)(_audio(), "audio/ogg", 10.0, perfil="principal")
    assert guion.llamadas[0]["model"] == cargar_config()["modelos_permitidos"]["principal"]


# ¤inferencia
def test_r2_un_solo_reintento(monkeypatch: pytest.MonkeyPatch) -> None:
    esperas: list[float] = []
    monkeypatch.setattr(modulo.time, "sleep", esperas.append)
    monkeypatch.setattr(modulo.random, "uniform", lambda minimo, maximo: 1.0)

    servicio, guion, cuota = _servicio(ErrorProveedor(429), _respuesta("segunda"))
    assert _transcribir_de(servicio)(_audio(), "audio/ogg", 10.0).texto == "segunda"
    assert len(guion.llamadas) == 2
    assert esperas == [1.0]
    assert len(cuota.reservas) == 2, "el reintento también reserva cuota"

    servicio, guion, _ = _servicio(ErrorProveedor(429), ErrorProveedor(503), _respuesta("tercera"))
    with pytest.raises(InferenciaNoDisponible) as info:
        _transcribir_de(servicio)(_audio(), "audio/ogg", 10.0)
    assert str(info.value).startswith("proveedor_no_disponible:")
    assert len(guion.llamadas) == 2

    servicio, guion, _ = _servicio(ErrorProveedor(400), _respuesta())
    with pytest.raises(InferenciaNoDisponible):
        _transcribir_de(servicio)(_audio(), "audio/ogg", 10.0)
    assert len(guion.llamadas) == 1, "un 4xx no se reintenta"


# ¤inferencia
def test_r2_plazo_agotado() -> None:
    for plazo in (0, 0.0, -1.0):
        servicio, guion, cuota = _servicio()
        with pytest.raises(TiempoAgotado):
            _transcribir_de(servicio)(_audio(), "audio/ogg", plazo)
        assert guion.llamadas == [] and cuota.reservas == [], plazo

    servicio, guion, _ = _servicio()
    _transcribir_de(servicio)(_audio(), "audio/ogg", 2.0)
    assert 0 < guion.llamadas[0]["config"]["http_options"]["timeout"] <= 2000


# ¤inferencia
def _valor(objeto: Any, nombre: str) -> Any:
    return objeto.get(nombre) if isinstance(objeto, dict) else getattr(objeto, nombre, None)


# ¤inferencia
def test_r3_peticion_de_transcripcion() -> None:
    audio = _audio(1000)
    servicio, guion, _ = _servicio()
    _transcribir_de(servicio)(audio, "AUDIO/OGG; codecs=opus", 10.0)

    llamada = guion.llamadas[0]
    configuracion = llamada["config"]
    assert _valor(configuracion, "system_instruction") == INSTRUCCION
    assert not _valor(configuracion, "tools"), "la transcripción no lleva herramientas"
    assert _valor(configuracion, "max_output_tokens") == int(cargar_config()["max_output_tokens"])

    contenidos = llamada["contents"]
    assert len(contenidos) == 1, "sin historial: un solo mensaje"
    assert _valor(contenidos[0], "role") == "user"
    partes = _valor(contenidos[0], "parts")
    assert len(partes) == 1, "una sola parte: el audio"
    datos = _valor(partes[0], "inline_data")
    assert datos is not None, "el audio viaja como inline_data"
    assert _valor(datos, "mime_type") == "audio/ogg"
    assert _valor(datos, "data") == audio
    assert not _valor(partes[0], "text")


# ¤inferencia
def test_r4_respuesta_no_utilizable() -> None:
    malas = [
        _respuesta(sin_candidatos=True),
        _respuesta(None),
        _respuesta("   \n ", final="STOP"),
        _respuesta("parcial", final="MAX_TOKENS"),
        _respuesta("parcial", final="SAFETY"),
    ]
    for respuesta in malas:
        servicio, _, _ = _servicio(respuesta)
        with pytest.raises(RespuestaNoUtilizable):
            _transcribir_de(servicio)(_audio(), "audio/ogg", 10.0)

    servicio, _, _ = _servicio(_respuesta(" buenas ", final="FINISH_REASON_UNSPECIFIED"))
    assert _transcribir_de(servicio)(_audio(), "audio/ogg", 10.0).texto == "buenas"


# ¤inferencia
def _rastros_del_audio(audio: bytes) -> tuple[Any, ...]:
    return (audio, MARCA, MARCA.decode("ascii"), base64.b64encode(MARCA).decode("ascii")[:12])


# ¤inferencia
def _contiene(valor: Any, audio: bytes) -> bool:
    if isinstance(valor, (bytes, bytearray, memoryview)):
        crudo = bytes(valor)
        return crudo == audio or MARCA in crudo
    if isinstance(valor, str):
        return any(r in valor for r in _rastros_del_audio(audio)[2:])
    return False


# ¤inferencia
def _recorrer(objeto: Any, audio: bytes, ruta: str, vistos: set[int], hallazgos: list[str]) -> None:
    if id(objeto) in vistos:
        return
    vistos.add(id(objeto))
    if _contiene(objeto, audio):
        hallazgos.append(ruta)
        return
    if isinstance(objeto, dict):
        for clave, valor in objeto.items():
            _recorrer(clave, audio, f"{ruta}[clave]", vistos, hallazgos)
            _recorrer(valor, audio, f"{ruta}[{clave!r}]", vistos, hallazgos)
    elif isinstance(objeto, (list, tuple, set, frozenset)):
        for indice, valor in enumerate(objeto):
            _recorrer(valor, audio, f"{ruta}[{indice}]", vistos, hallazgos)
    elif hasattr(objeto, "__dict__") and not isinstance(objeto, type):
        for clave, valor in vars(objeto).items():
            _recorrer(valor, audio, f"{ruta}.{clave}", vistos, hallazgos)


# ¤inferencia
def _registros(caplog: pytest.LogCaptureFixture) -> str:
    return " ".join(f"{r.getMessage()} {r.args!r} {r.__dict__!r}" for r in caplog.records)


# ¤inferencia
def test_r5_se_procesa_y_se_descarta(caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch) -> None:
    caplog.set_level(logging.DEBUG)
    audio = _audio(1000)
    servicio, guion, _ = _servicio(_respuesta("hola"))
    _transcribir_de(servicio)(audio, "audio/ogg", 10.0)
    assert _valor(guion.llamadas[0]["contents"][0], "parts"), "control: el doble sí recibió el audio"

    hallazgos: list[str] = []
    atributos = {k: v for k, v in vars(servicio).items() if k != "_cliente"}
    _recorrer(atributos, audio, "servicio", set(), hallazgos)
    assert hallazgos == [], f"el servicio conserva el audio en {hallazgos}"
    registros = _registros(caplog)
    assert not any(str(r) in registros for r in _rastros_del_audio(audio)[1:]), "el audio llegó a los logs"
    assert repr(audio[:16]) not in registros

    # Mensajes de las excepciones de A2, A5 y A9.
    excepciones: list[BaseException] = []
    for entorno, mime, contenido, perfil, respuesta in (
        (ENTORNO, "video/mp4", audio, "economico", None),
        (ENTORNO, "audio/ogg", audio + b"x" * int(_config_audio()["max_bytes"]), "economico", None),
        ({}, "audio/ogg", audio, "economico", None),
        (ENTORNO, "audio/ogg", audio, "otro", None),
        (ENTORNO, "audio/ogg", audio, "economico", _respuesta("x", final="SAFETY")),
        (ENTORNO, "audio/ogg", audio, "economico", _respuesta("  ")),
    ):
        servicio, _, _ = _servicio(*([respuesta] if respuesta is not None else []), entorno=entorno)
        with pytest.raises(InferenciaNoDisponible) as info:
            _transcribir_de(servicio)(contenido, mime, 10.0, perfil=perfil)
        excepciones.append(info.value)
        hallazgos = []
        _recorrer({k: v for k, v in vars(servicio).items() if k != "_cliente"}, audio, "servicio", set(), hallazgos)
        assert hallazgos == [], f"tras fallar, el servicio conserva el audio en {hallazgos}"
    for exc in excepciones:
        texto = f"{exc} {exc.args!r}"
        assert not any(_contiene(a, audio) for a in exc.args), type(exc).__name__
        assert MARCA.decode("ascii") not in texto and repr(audio[:16]) not in texto
    assert MARCA.decode("ascii") not in _registros(caplog)


# ¤inferencia
def test_r6_el_texto_no_va_a_los_logs(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    telefono = "0991234567"
    texto = f"Hola, soy Marta, mi numero es {telefono} y quiero reservar"
    for cuota in (Cuota(), CuotaQueFallaAlConciliar()):
        servicio, _, _ = _servicio(_respuesta(texto), cuota=cuota)
        assert _transcribir_de(servicio)(_audio(), "audio/ogg", 10.0).texto == texto
    registros = _registros(caplog)
    assert texto not in registros
    assert telefono not in registros
    assert "Marta" not in registros


# ¤inferencia
def _importa_genai(ruta: Path) -> bool:
    for nodo in ast.walk(ast.parse(ruta.read_text(encoding="utf-8"))):
        if isinstance(nodo, ast.Import) and any(a.name.startswith("google.genai") for a in nodo.names):
            return True
        if isinstance(nodo, ast.ImportFrom):
            modulo_origen = nodo.module or ""
            if modulo_origen.startswith("google.genai"):
                return True
            if modulo_origen == "google" and any(a.name == "genai" for a in nodo.names):
                return True
    return False


# ¤inferencia
def test_r7_firmas_y_frontera() -> None:
    firmas = {
        "generar": ["self", "peticion"],
        "estado": ["self"],
        "inyectar_cliente_de_prueba": ["self", "cliente"],
    }
    for nombre, esperados in firmas.items():
        parametros = inspect.signature(getattr(InferenciaService, nombre)).parameters
        assert list(parametros) == esperados, nombre

    servicio, guion, cuota = _servicio(_respuesta("de generar", entrada=10, salida=5))
    respuesta = servicio.generar(PeticionInferencia(
        system="s" * 40, mensajes=(MensajeNeutro("usuario", "h" * 40),), perfil="principal", plazo_s=10.0
    ))
    assert respuesta.texto == "de generar"
    modelo = cargar_config()["modelos_permitidos"]["principal"]
    maximo = int(cargar_config()["max_output_tokens"])
    assert cuota.reservas == [servicio._costo(modelo, 80 // 4, maximo)]
    assert cuota.conciliaciones == [(cuota.reservas[0], servicio._costo(modelo, 10, 5))]
    assert guion.llamadas[0]["contents"] == [{"role": "user", "parts": [{"text": "h" * 40}]}]
    assert servicio.estado().disponible is True

    infractores = []
    for carpeta in ("features", "app_core", "scripts"):
        for ruta in sorted((RAIZ / carpeta).rglob("*.py")):
            relativa = ruta.relative_to(RAIZ).as_posix()
            if relativa.startswith("features/inferencia/"):
                continue
            if _importa_genai(ruta):
                infractores.append(relativa)
    assert infractores == []


# ¤inferencia
def test_r8_sin_calificativos() -> None:
    clase = _clase_transcripcion()
    metodo = getattr(InferenciaService, "transcribir", None)
    assert metodo is not None, "T-425: falta InferenciaService.transcribir"
    textos = {
        "InferenciaService.transcribir": (inspect.getcomments(metodo) or "") + inspect.getsource(metodo),
        "Transcripcion": (inspect.getcomments(clase) or "") + inspect.getsource(clase),
    }
    ruta = RAIZ / "docs" / "modulos" / "inferencia.md"
    assert ruta.is_file(), "falta docs/modulos/inferencia.md"
    documento = ruta.read_text(encoding="utf-8")
    seccion = re.search(r"^## Transcripción de audio \(T-425\)[ \t]*$.*?(?=^## |\Z)", documento, re.M | re.S)
    assert seccion is not None, "falta la sección '## Transcripción de audio (T-425)'"
    textos["docs/modulos/inferencia.md"] = seccion.group(0)
    for nombre, texto in textos.items():
        for tronco in ("adecuad", "conforme", "garantiz"):
            assert tronco not in texto.lower(), f"{nombre} contiene «{tronco}»"


# ¤inferencia
def test_r2_la_reserva_se_concilia() -> None:
    modelo = _modelo_economico()
    servicio, _, cuota = _servicio(_respuesta("hola", entrada=120, salida=30))
    _transcribir_de(servicio)(_audio(1000), "audio/ogg", 10.0)
    assert len(cuota.reservas) == 1
    assert cuota.conciliaciones == [(cuota.reservas[0], servicio._costo(modelo, 120, 30))]

    servicio, _, cuota = _servicio(ErrorProveedor(400))
    with pytest.raises(InferenciaNoDisponible):
        _transcribir_de(servicio)(_audio(1000), "audio/ogg", 10.0)
    assert len(cuota.reservas) == 1, "la reserva se conserva: el proveedor pudo cobrarla"
    assert cuota.conciliaciones == []

    servicio, _, _ = _servicio(_respuesta("pagada", entrada=120, salida=30), cuota=CuotaQueFallaAlConciliar())
    assert _transcribir_de(servicio)(_audio(1000), "audio/ogg", 10.0).texto == "pagada"


# ¤inferencia
def test_r9_sin_identificacion() -> None:
    clase = _clase_transcripcion()
    assert dataclasses.is_dataclass(clase)
    assert [c.name for c in dataclasses.fields(clase)] == ["texto", "uso", "costo_usd", "modelo"]
    assert clase.__dataclass_params__.frozen is True  # type: ignore[attr-defined]
    assert _config_audio() == AUDIO_ESPERADO
    assert _config_audio()["instruccion"] == INSTRUCCION
