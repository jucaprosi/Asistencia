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
import gc
import inspect
import logging
import math
import os
import re
import sys
from decimal import Decimal
from pathlib import Path
from types import CellType, FrameType, FunctionType, ModuleType, SimpleNamespace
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
def _recorrer(
    objeto: Any,
    audio: bytes,
    ruta: str,
    vistos: set[int],
    hallazgos: list[str],
    excepciones: list[tuple[BaseException | None, str]] | None = None,
) -> None:
    """Busca el audio en profundidad. Las excepciones halladas van a ``excepciones`` para recorrer su cadena y marcos."""
    if id(objeto) in vistos:
        return
    vistos.add(id(objeto))
    if _contiene(objeto, audio):
        hallazgos.append(ruta)
        return
    if excepciones is not None and isinstance(objeto, BaseException):
        excepciones.append((objeto, ruta))
    if isinstance(objeto, dict):
        for clave, valor in objeto.items():
            _recorrer(clave, audio, f"{ruta}[clave]", vistos, hallazgos, excepciones)
            _recorrer(valor, audio, f"{ruta}[{clave!r}]", vistos, hallazgos, excepciones)
    elif isinstance(objeto, (list, tuple, set, frozenset)):
        for indice, valor in enumerate(objeto):
            _recorrer(valor, audio, f"{ruta}[{indice}]", vistos, hallazgos, excepciones)
    elif hasattr(objeto, "__dict__") and not isinstance(objeto, type):
        for clave, valor in vars(objeto).items():
            _recorrer(valor, audio, f"{ruta}.{clave}", vistos, hallazgos, excepciones)


# ¤inferencia
def _audio_unico(tamano: int = 4096) -> bytes:
    """Audio con una marca aleatoria, construido en tiempo de ejecución: su identidad es única para ``gc``."""
    return os.urandom(16) + _audio(tamano)


# ¤inferencia
def _describir_referente(referente: Any, audio: bytes) -> str:
    """Tipo del referente y, si se puede, su dueño (módulo, clase o instancia) y la clave que guarda el audio."""
    tipo = f"{type(referente).__module__}.{type(referente).__qualname__}"
    if isinstance(referente, FrameType):
        return f"{tipo} {referente.f_code.co_qualname} ({referente.f_code.co_filename})"
    if isinstance(referente, dict):
        claves = [repr(k) for k, v in referente.items() if v is audio]
        duenos = []
        for dueno in gc.get_referrers(referente):
            if isinstance(dueno, ModuleType):
                duenos.append(f"módulo {dueno.__name__}")
            elif isinstance(dueno, type):
                duenos.append(f"clase {dueno.__module__}.{dueno.__qualname__}")
            elif getattr(dueno, "__dict__", None) is referente:
                duenos.append(f"instancia de {type(dueno).__module__}.{type(dueno).__qualname__}")
        return f"{tipo} claves={claves} dueños={duenos}"
    if isinstance(referente, CellType):
        funciones = [
            f.__qualname__
            for tupla in gc.get_referrers(referente) if isinstance(tupla, tuple)
            for f in gc.get_referrers(tupla) if isinstance(f, FunctionType)
        ]
        return f"{tipo} cierre de {funciones}"
    nombre = getattr(referente, "__qualname__", None) or getattr(getattr(referente, "func", None), "__qualname__", "")
    return f"{tipo} {nombre}".strip()


# ¤inferencia
def _apariciones_en_el_doble(audio: bytes, cliente: Any) -> int:
    """Cuántas referencias directas al objeto ``audio`` tienen el doble y sus estructuras (por identidad)."""
    total = 0
    for contenedor in _contenedores_del_doble(cliente):
        if isinstance(contenedor, dict):
            total += sum(1 for k in contenedor if k is audio) + sum(1 for v in contenedor.values() if v is audio)
        else:
            total += sum(1 for v in contenedor if v is audio)
    return total


# ¤inferencia
def _contenedores_del_doble(cliente: Any) -> list[Any]:
    """Diccionarios, listas y tuplas que cuelgan del doble, cada uno una vez (incluye el ``__dict__`` de sus objetos)."""
    vistos: set[int] = set()
    contenedores: list[Any] = []
    pendientes: list[Any] = [cliente]
    while pendientes:
        actual = pendientes.pop()
        if isinstance(actual, (bytes, bytearray, str, int, float, type(None))) or id(actual) in vistos:
            continue
        vistos.add(id(actual))
        if isinstance(actual, (dict, list, tuple, set, frozenset)):
            contenedores.append(actual)
            if isinstance(actual, dict):
                pendientes.extend(actual.keys())
                pendientes.extend(actual.values())
            else:
                pendientes.extend(actual)
        elif hasattr(actual, "__dict__") and not isinstance(actual, type):
            pendientes.append(vars(actual))
    return contenedores


# ¤inferencia
def _referentes_del_audio(audio: bytes, cliente: Any, testigo: bytes) -> list[str]:
    """R5 por identidad: tras ``gc.collect()``, quién sigue apuntando al objeto ``audio``.

    Dos medidas que no dependen de enumerar tipos de contenedor:
    - ``gc.get_referrers(audio)``, permitiendo por ``id()`` solo los marcos de esta prueba y el doble con sus
      estructuras; caza deque, global, atributo, cierre. Da el tipo y el dueño del referente.
    - el conteo de referencias: ``gc`` deja de rastrear las tuplas de solo atómicos (``functools.partial.args``),
      así que se exige ``getrefcount(audio) - apariciones en el doble == getrefcount(testigo)``. El testigo es otro
      audio único que la prueba guarda y pasa igual que ``audio`` pero no entrega a la sala.
    Las copias (slices, base64) las busca aparte el recorrido por la marca.
    """
    gc.collect()
    permitidos = {id(c) for c in _contenedores_del_doble(cliente)}
    marco: FrameType | None = sys._getframe()
    while marco is not None:
        if _es_de_esta_prueba(marco):
            permitidos.add(id(marco))
        marco = marco.f_back
    del marco
    hallazgos = [_describir_referente(r, audio) for r in gc.get_referrers(audio) if id(r) not in permitidos]
    del permitidos
    en_el_doble = _apariciones_en_el_doble(audio, cliente)
    sobrantes = sys.getrefcount(audio) - en_el_doble - sys.getrefcount(testigo)
    if sobrantes:
        hallazgos.append(f"{sobrantes} referencia(s) de más según getrefcount (si gc no las lista: tupla o partial)")
    return hallazgos


# ¤inferencia
def _registros(caplog: pytest.LogCaptureFixture) -> str:
    return " ".join(f"{r.getMessage()} {r.args!r} {r.__dict__!r}" for r in caplog.records)


# ¤inferencia
def test_r5_se_procesa_y_se_descarta(caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch) -> None:
    caplog.set_level(logging.DEBUG)
    audio, testigo = _audio_unico(), _audio_unico()
    servicio, guion, _ = _servicio(_respuesta("hola"))
    _transcribir_de(servicio)(audio, "audio/ogg", 10.0)
    assert _valor(guion.llamadas[0]["contents"][0], "parts"), "control: el doble sí recibió el audio"

    hallazgos: list[str] = []
    atributos = {k: v for k, v in vars(servicio).items() if k != "_cliente"}
    _recorrer(atributos, audio, "servicio", set(), hallazgos)
    del atributos
    assert hallazgos == [], f"el servicio conserva el audio en {hallazgos}"
    # R5 por identidad: fuera de esta prueba y del doble, nada apunta al objeto audio.
    referentes = _referentes_del_audio(audio, guion, testigo)
    assert referentes == [], f"la sala conserva una referencia al audio: {referentes}"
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
        # Comprensión de lista y no generador: un generador capturaría ``audio`` en una celda de la prueba.
        assert [a for a in exc.args if _contiene(a, audio)] == [], type(exc).__name__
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


# ¤inferencia
class ErrorConAudio(Exception):
    """Falla del proveedor que repite la petición en su mensaje y en un atributo, como hacen algunos SDK."""

    def __init__(self, code: int, audio: bytes) -> None:
        super().__init__(f"error {code}: {audio!r}")
        self.code = code
        self.request_content = audio


# ¤inferencia
class RespuestaQueLanza:
    """Respuesta cuyo ``candidates`` lanza una excepción no tipada que menciona el audio."""

    def __init__(self, audio: bytes) -> None:
        self.usage_metadata = SimpleNamespace(prompt_token_count=10, candidates_token_count=5, thoughts_token_count=0)
        self._audio = audio

    @property
    def candidates(self) -> Any:
        raise ValueError(f"no se pudo leer {self._audio!r}")


# ¤inferencia
def _es_de_esta_prueba(marco: Any) -> bool:
    return Path(marco.f_code.co_filename).resolve() == Path(__file__).resolve()


# ¤inferencia
def _fugas(raices: list[tuple[Any, str]], audio: bytes, cliente: Any) -> list[str]:
    """Rutas desde las raíces hasta el audio, sin entrar en ``_cliente``.

    Toda excepción, sea raíz o hallada dentro de un atributo, un argumento o una variable local, entra en la cola:
    de ella se recorren su texto, ``args``, ``vars``, ``__cause__``, ``__context__`` y las variables locales de cada
    marco de su ``__traceback__``.
    """
    hallazgos: list[str] = []
    vistos: set[int] = {id(cliente)}
    revisadas: set[int] = set()
    pendientes: list[tuple[BaseException | None, str]] = []
    for raiz, ruta in raices:
        if isinstance(raiz, BaseException):
            pendientes.append((raiz, ruta))
        else:
            _recorrer(raiz, audio, ruta, vistos, hallazgos, pendientes)
    while pendientes:
        actual, ruta = pendientes.pop()
        if actual is None or id(actual) in revisadas:
            continue
        revisadas.add(id(actual))
        if _contiene(str(actual), audio):
            hallazgos.append(f"{ruta}.str")
        _recorrer(list(actual.args), audio, f"{ruta}.args", vistos, hallazgos, pendientes)
        _recorrer(dict(vars(actual)), audio, f"{ruta}.vars", vistos, hallazgos, pendientes)
        enlace = actual.__traceback__
        while enlace is not None:
            marco = enlace.tb_frame
            # El marco de la propia prueba y los del doble (el ``_cliente``) tienen el audio por diseño.
            if not _es_de_esta_prueba(marco):
                _recorrer(dict(marco.f_locals), audio, f"{ruta}@{marco.f_code.co_name}", vistos, hallazgos, pendientes)
            enlace = enlace.tb_next
        pendientes.append((actual.__cause__, f"{ruta}.__cause__"))
        pendientes.append((actual.__context__, f"{ruta}.__context__"))
    return hallazgos


# ¤inferencia
def _fugas_de_excepcion(exc: BaseException, audio: bytes, cliente: Any) -> list[str]:
    """Rutas donde la excepción llega al audio: args, atributos, cadena y locales de cada marco (sin ``_cliente``)."""
    return _fugas([(exc, "exc")], audio, cliente)


# ¤inferencia
def _globales_del_modulo() -> list[tuple[Any, str]]:
    """Estado de nivel de módulo de ``inferencia_service``, sin seguir a otros módulos.

    Se toman sus globales y el ``__dict__`` de las clases definidas en él. Se saltan los módulos importados y los
    objetos de tipos de otros módulos (``_LOG``, ``Decimal``, ``Path``), salvo las excepciones.
    """
    nombre = InferenciaService.__module__
    raices: list[tuple[Any, str]] = []
    for clave, valor in vars(sys.modules[nombre]).items():
        if isinstance(valor, ModuleType):
            continue
        if isinstance(valor, type):
            if valor.__module__ == nombre:
                raices.append((dict(vars(valor)), f"{nombre}.{clave}"))
            continue
        if isinstance(valor, BaseException) or type(valor).__module__ in ("builtins", nombre):
            raices.append((valor, f"{nombre}.{clave}"))
    return raices


# ¤inferencia
def test_r10_la_excepcion_no_lleva_el_audio(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(modulo.random, "uniform", lambda minimo, maximo: 1.0)
    # Los pasos reciben el audio como argumento: ningún cierre de la prueba lo captura.
    casos: list[tuple[str, Callable[[bytes], tuple[Any, ...]], str, type, str]] = [
        ("proveedor", lambda a: (ErrorConAudio(503, a), ErrorConAudio(503, a)), "audio/ogg",
         InferenciaNoDisponible, "proveedor_no_disponible:ErrorConAudio"),
        ("entrada_invalida", lambda a: (), "video/mp4", InferenciaNoDisponible, "audio_formato_no_permitido"),
        ("respuesta_no_utilizable", lambda a: (_respuesta("x", final="SAFETY"),), "audio/ogg",
         RespuestaNoUtilizable, "safety"),
        ("no_tipada", lambda a: (RespuestaQueLanza(a),), "audio/ogg",
         InferenciaNoDisponible, "error_interno:ValueError"),
    ]
    for nombre, pasos, mime, clase, motivo in casos:
        audio, testigo = _audio_unico(), _audio_unico()
        servicio, guion, _ = _servicio(*pasos(audio))
        transcribir = _transcribir_de(servicio)
        obtenida: BaseException | None = None
        try:
            transcribir(audio, mime, 10.0)
        except Exception as exc:  # noqa: BLE001 - la prueba mira cualquier excepción que salga
            obtenida = exc
        assert obtenida is not None, f"{nombre}: no lanzó"
        assert type(obtenida) is clase, f"{nombre}: {type(obtenida).__name__}"
        assert str(obtenida) == motivo, nombre
        if nombre == "proveedor":
            assert len(guion.llamadas) == 2, "dos fallas seguidas"
        fugas = _fugas_de_excepcion(obtenida, audio, guion)
        assert fugas == [], f"{nombre}: la excepción llega al audio en {fugas}"
        assert obtenida.__cause__ is None and obtenida.__context__ is None, f"{nombre}: la cadena sigue viva"
        # R5: tras la falla, ninguna global del módulo de inferencia guarda el audio ni la excepción interna.
        fugas = _fugas(_globales_del_modulo(), audio, guion)
        assert fugas == [], f"{nombre}: el módulo conserva el audio en {fugas}"
        # R5 por identidad: soltada la excepción, nada fuera de esta prueba y del doble apunta al objeto audio.
        del obtenida
        referentes = _referentes_del_audio(audio, guion, testigo)
        assert referentes == [], f"{nombre}: la sala conserva una referencia al audio: {referentes}"


# ¤inferencia
def _config_sin_audio_valido(cambio: Callable[[dict[str, Any]], None]) -> dict[str, Any]:
    config = cargar_config()
    config["audio"] = dict(config["audio"])
    cambio(config)
    return config


# ¤inferencia
def test_r1_configuracion_de_audio_invalida() -> None:
    cambios: dict[str, Callable[[dict[str, Any]], None]] = {
        "sin audio": lambda c: c.pop("audio"),
        "audio como lista": lambda c: c.__setitem__("audio", list(AUDIO_ESPERADO.items())),
    }
    for clave in ("mimes_permitidos", "max_bytes", "bytes_por_token_estimado", "instruccion"):
        cambios[f"sin {clave}"] = lambda c, clave=clave: c["audio"].pop(clave)
    for clave, valor in (
        ("mimes_permitidos", []),
        ("mimes_permitidos", "audio/ogg"),
        ("max_bytes", "2097152"),
        ("max_bytes", 0),
        ("bytes_por_token_estimado", 0),
        ("instruccion", ""),
    ):
        cambios[f"{clave}={valor!r}"] = lambda c, clave=clave, valor=valor: c["audio"].__setitem__(clave, valor)

    for nombre, cambio in cambios.items():
        cuota = Cuota()
        guion = Guion()
        servicio = InferenciaService(ENTORNO, cuota=cuota, config=_config_sin_audio_valido(cambio))
        servicio.inyectar_cliente_de_prueba(guion)
        transcribir = _transcribir_de(servicio)
        obtenida: BaseException | None = None
        try:
            transcribir(_audio(), "audio/ogg", 10.0)
        except Exception as exc:  # noqa: BLE001 - un KeyError también es falla de la prueba
            obtenida = exc
        assert type(obtenida) is InferenciaNoDisponible, f"{nombre}: {type(obtenida).__name__}"
        assert str(obtenida) == "configuracion_invalida", f"{nombre}: {obtenida}"
        assert cuota.reservas == [], f"{nombre}: reservó cuota"
        assert guion.llamadas == [], f"{nombre}: llamó al proveedor"


# ¤inferencia
def test_r2_orden_de_las_comprobaciones() -> None:
    sin_max_bytes = _config_sin_audio_valido(lambda c: c["audio"].pop("max_bytes"))
    casos: list[tuple[str, dict[str, Any], bytes, str, float, str, type, str]] = [
        ("falla cerrada antes que MIME", {"entorno": {}}, _audio(), "video/mp4", 10.0, "economico",
         InferenciaNoDisponible, "proyecto_no_configurado"),
        ("perfil antes que plazo", {}, _audio(), "audio/ogg", 0.0, "otro", InferenciaNoDisponible,
         "perfil_no_permitido"),
        ("plazo antes que MIME", {}, _audio(), "video/mp4", 0.0, "economico", TiempoAgotado, "plazo_agotado"),
        ("configuracion antes que MIME", {"config": sin_max_bytes}, _audio(), "video/mp4", 10.0, "economico",
         InferenciaNoDisponible, "configuracion_invalida"),
        ("MIME antes que tamano", {}, b"", "video/mp4", 10.0, "economico", InferenciaNoDisponible,
         "audio_formato_no_permitido"),
        ("tamano antes que cuota", {"cuota": Cuota(permitir=False)}, b"", "audio/ogg", 10.0, "economico",
         InferenciaNoDisponible, "audio_tamano_invalido"),
    ]
    for nombre, opciones, audio, mime, plazo, perfil, clase, motivo in casos:
        cuota = opciones.get("cuota") or Cuota()
        guion = Guion()
        servicio = InferenciaService(opciones.get("entorno", ENTORNO), cuota=cuota, config=opciones.get("config"))
        servicio.inyectar_cliente_de_prueba(guion)
        transcribir = _transcribir_de(servicio)
        obtenida: BaseException | None = None
        try:
            transcribir(audio, mime, plazo, perfil=perfil)
        except Exception as exc:  # noqa: BLE001 - cualquier otra salida es falla de la prueba
            obtenida = exc
        assert type(obtenida) is clase, f"{nombre}: {type(obtenida).__name__}"
        assert str(obtenida) == motivo, f"{nombre}: {obtenida}"
        assert cuota.reservas == [] and guion.llamadas == [], nombre
