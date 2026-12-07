# ¤inferencia
# ¤¤machine-learning-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Compuerta de la sala inferencia (ADR-0021): Gemini en Vertex AI, multirregión ``us``, falla cerrada.

Contrato:
- ``InferenciaService(entorno, cliente=None, cuota=None, config=None)``: ``entorno`` trae
  ``GOOGLE_CLOUD_PROJECT`` y ``VERTEX_LOCATION`` sin valores por defecto. En producción ``app_core`` inyecta
  ``os.environ``; el valor vacío por defecto es solo para pruebas. Aunque el entorno inyectado venga limpio,
  ``GOOGLE_API_KEY`` o ``GEMINI_API_KEY`` presentes en ``os.environ`` (que ``google-genai`` lee por su
  cuenta) hacen fallar cerrado. ``config`` sustituye a ``config_inferencia.yaml`` en pruebas;
  ``cliente`` sustituye al de ``google-genai`` en pruebas;
  ``cuota`` es el tope diario atómico de observabilidad: ``reservar(costo) -> bool`` y
  ``conciliar(reservado, real)``. Sin cuota la sala no está disponible (``sin_tope_diario``), salvo con un
  cliente de prueba inyectado.
- ``generar(peticion) -> RespuestaInferencia``; falla cerrada con ``InferenciaNoDisponible``. Se reserva la
  entrada estimada más ``max_output_tokens`` y se concilia con el costo real. ``plazo_s`` es lo que queda del
  turno: un único reintento ante 5xx o 429 cabe dentro de ese mismo plazo y vuelve a reservar cuota.
- ``transcribir(audio, mime, plazo_s, perfil="economico") -> Transcripcion`` (T-425): valida el MIME y el tamaño
  antes de gastar y luego aplica la misma reserva, plazo y reintento que ``generar``. El audio no se guarda.
- ``estado() -> EstadoInferencia``.

``MODELOS_PERMITIDOS`` es la lista blanca en código; ``config_inferencia.yaml`` solo selecciona dentro de ella.
Ningún tipo de ``google-genai`` sale de esta compuerta: se le envían dicts y se devuelven tipos propios.
"""
from __future__ import annotations

import base64
import importlib.util
import logging
import math
import os
import random
import time
import traceback
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Literal, Mapping

import yaml

from features.inferencia.tipos import (
    EsquemaHerramienta,
    EstadoInferencia,
    InferenciaNoDisponible,
    LlamadaNeutra,
    MensajeNeutro,
    PeticionInferencia,
    RespuestaInferencia,
    RespuestaNoUtilizable,
    ResultadoNeutro,
    TiempoAgotado,
    Transcripcion,
    UsoTokens,
)

__all__ = [
    "MODELOS_PERMITIDOS",
    "EsquemaHerramienta",
    "EstadoInferencia",
    "InferenciaNoDisponible",
    "InferenciaService",
    "LlamadaNeutra",
    "MensajeNeutro",
    "PeticionInferencia",
    "RespuestaInferencia",
    "RespuestaNoUtilizable",
    "ResultadoNeutro",
    "TiempoAgotado",
    "Transcripcion",
    "UsoTokens",
    "cargar_config",
]

RUTA_CONFIG = Path(__file__).with_name("config_inferencia.yaml")
_LOG = logging.getLogger(__name__)
MODELOS_PERMITIDOS = frozenset({"gemini-3.8-flash", "gemini-3.5-flash-lite"})
PERFILES = ("principal", "economico")
CLAVES_PROHIBIDAS = ("GOOGLE_API_KEY", "GEMINI_API_KEY")
_FINALES_UTILIZABLES = {"STOP", "FINISH_REASON_UNSPECIFIED", ""}
_TIPOS_TIMEOUT = frozenset({"TimeoutError", "TimeoutException", "DeadlineExceeded"})


# ¤inferencia
def _sdk_instalado() -> bool:
    try:
        return importlib.util.find_spec("google.genai") is not None
    except (ImportError, ValueError):
        return False


# ¤inferencia
def _es_timeout(exc: BaseException) -> bool:
    """Por tipo, nunca por el texto del mensaje (m2): TimeoutError, httpx.TimeoutException, DeadlineExceeded."""
    return isinstance(exc, TimeoutError) or any(c.__name__ in _TIPOS_TIMEOUT for c in type(exc).__mro__)


# ¤inferencia
def _codigo_http(exc: BaseException) -> int | None:
    for nombre in ("code", "status_code"):
        valor = getattr(exc, nombre, None)
        if isinstance(valor, int):
            return valor
    return None


# ¤inferencia
def _reintentable(exc: BaseException) -> bool:
    codigo = _codigo_http(exc)
    return codigo is not None and (codigo == 429 or 500 <= codigo <= 599)


# ¤inferencia
def _retry_after_s(exc: BaseException) -> float | None:
    """Segundos de ``Retry-After`` si vienen como número >= 0; None si no hay cabecera o es ilegible (T-409)."""
    cabeceras = getattr(getattr(exc, "response", None), "headers", None)
    if cabeceras is None:
        return None
    try:
        crudo = cabeceras.get("Retry-After")
        if crudo is None:
            crudo = cabeceras.get("retry-after")
        segundos = float(str(crudo).strip())
    except (AttributeError, TypeError, ValueError):
        return None
    return segundos if math.isfinite(segundos) and segundos >= 0 else None


# ¤inferencia
def _espera_reintento(
    exc: BaseException, base_s: float, aleatorio: Callable[[float, float], float] = random.uniform
) -> float:
    """``max(Retry-After, base con jitter de 0,5x a 1,5x)``; la fecha HTTP o el texto se ignoran (T-409, R1 y R2)."""
    espera = base_s * aleatorio(0.5, 1.5)
    retry_after = _retry_after_s(exc)
    return espera if retry_after is None else max(retry_after, espera)


# ¤inferencia
def cargar_config(ruta: Path = RUTA_CONFIG) -> dict[str, Any]:
    return yaml.safe_load(ruta.read_text(encoding="utf-8"))


# ¤inferencia
def _campo(objeto: Any, nombre: str, defecto: Any = None) -> Any:
    if objeto is None:
        return defecto
    if isinstance(objeto, Mapping):
        return objeto.get(nombre, defecto)
    return getattr(objeto, nombre, defecto)


# ¤inferencia
def _validar_config(config: Mapping[str, Any]) -> str | None:
    modelos = config.get("modelos_permitidos") or {}
    if set(modelos) != set(PERFILES):
        return "configuracion_invalida"
    if not set(modelos.values()) <= MODELOS_PERMITIDOS:
        return "modelo_fuera_de_lista_blanca"
    precios = config.get("precios_por_millon") or {}
    if not set(modelos.values()) <= set(precios):
        return "configuracion_invalida"
    if int(config.get("max_output_tokens") or 0) <= 0:
        return "configuracion_invalida"
    if float(config.get("espera_maxima_s", 5.0)) <= float(config.get("espera_reintento_s", 1.0)):
        return "configuracion_invalida"
    return None


# ¤inferencia
class InferenciaService:
    def __init__(
        self,
        entorno: Mapping[str, str] | None = None,
        cliente: Any = None,
        cuota: Any = None,
        config: Mapping[str, Any] | None = None,
    ) -> None:
        self._entorno = dict(entorno or {})
        self._cliente = cliente
        self._cuota = cuota
        self._config = dict(config) if config is not None else cargar_config()
        # Validación al construir: un yaml inválido deja la sala no disponible desde el arranque.
        self._error_config = _validar_config(self._config)

    # ¤inferencia
    def inyectar_cliente_de_prueba(self, cliente: Any) -> None:
        self._cliente = cliente

    # ¤inferencia
    def _motivo_no_disponible(self) -> str | None:
        if self._error_config:
            return self._error_config
        if any(self._entorno.get(c) or os.environ.get(c) for c in CLAVES_PROHIBIDAS):
            return "clave_api_presente"
        if not self._entorno.get("GOOGLE_CLOUD_PROJECT"):
            return "proyecto_no_configurado"
        if self._entorno.get("VERTEX_LOCATION") not in (self._config.get("ubicaciones") or {}):
            return "region_no_permitida"
        if self._cliente is None:
            # Un cliente inyectado es un doble de pruebas: no necesita el SDK ni el tope real.
            if not _sdk_instalado():
                return "sdk_no_instalado"
            if self._cuota is None:
                return "sin_tope_diario"
        return None

    # ¤inferencia
    def estado(self) -> EstadoInferencia:
        motivo = self._motivo_no_disponible()
        region = self._entorno.get("VERTEX_LOCATION", "")
        ubicacion = (self._config.get("ubicaciones") or {}).get(region) or {}
        return EstadoInferencia(
            disponible=motivo is None,
            motivo=motivo or "",
            region=region,
            ubicacion=str(ubicacion.get("endpoint", "")),
            pais=str(ubicacion.get("pais", "")),
            con_tope_diario=self._cuota is not None,
        )

    # ¤inferencia
    def _modelo_de(self, perfil: str) -> str:
        modelo = (self._config.get("modelos_permitidos") or {}).get(perfil)
        if perfil not in PERFILES or modelo not in MODELOS_PERMITIDOS:
            raise InferenciaNoDisponible("perfil_no_permitido")
        return str(modelo)

    # ¤inferencia
    def _costo(self, modelo: str, entrada: int, salida: int) -> Decimal:
        precio_in, precio_out = (Decimal(str(p)) for p in self._config["precios_por_millon"][modelo])
        millon = Decimal("1000000")
        return ((Decimal(entrada) / millon) * precio_in + (Decimal(salida) / millon) * precio_out).quantize(
            Decimal("0.000001")
        )

    # ¤inferencia
    def _cliente_real(self) -> Any:
        if self._cliente is None:
            from google import genai  # import perezoso: el SDK solo vive en esta sala

            region = self._entorno["VERTEX_LOCATION"]
            endpoint = self._config["ubicaciones"][region]["endpoint"]
            self._cliente = genai.Client(
                vertexai=True,
                project=self._entorno["GOOGLE_CLOUD_PROJECT"],
                location=region,
                http_options={"base_url": f"https://{endpoint}/"},
            )
        return self._cliente

    # ¤inferencia
    def generar(self, peticion: PeticionInferencia) -> RespuestaInferencia:
        limite = time.monotonic() + peticion.plazo_s
        motivo = self._motivo_no_disponible()
        if motivo:
            raise InferenciaNoDisponible(motivo)
        modelo = self._modelo_de(peticion.perfil)
        if peticion.plazo_s <= 0:
            raise TiempoAgotado("plazo_agotado")
        contenidos = [_contenido(m) for m in peticion.mensajes]
        respuesta, real = self._llamar_con_reintento(
            modelo,
            contenidos,
            _estimar_tokens(peticion),
            limite,
            lambda restante, max_salida: self._configuracion(peticion, restante, max_salida),
        )
        return _a_respuesta(respuesta, modelo, real)

    # ¤inferencia
    def transcribir(
        self, audio: bytes, mime: str, plazo_s: float, perfil: Literal["principal", "economico"] = "economico"
    ) -> Transcripcion:
        """Texto de un audio con Gemini en Vertex (T-425). El audio se procesa y se descarta: no se guarda ni se registra.

        R10: si algo falla, la excepción que sale es nueva, sin cadena y sin marcos que lleguen a los bytes.
        """
        clase: type[InferenciaNoDisponible] = InferenciaNoDisponible
        motivo = ""
        try:
            return self._transcribir(audio, mime, plazo_s, perfil)
        except Exception as exc:  # noqa: BLE001 - R10: ninguna excepción sale con el audio
            if type(exc) in (InferenciaNoDisponible, TiempoAgotado, RespuestaNoUtilizable):
                clase, motivo = type(exc), str(exc)
            else:
                motivo = f"error_interno:{type(exc).__name__}"
            traceback.clear_frames(exc.__traceback__)
        del audio
        # Fuera del except: sin __context__ ni __cause__ que apunten a la excepción original.
        raise clase(motivo)

    # ¤inferencia
    def _transcribir(self, audio: bytes, mime: str, plazo_s: float, perfil: str) -> Transcripcion:
        """Trabajo de ``transcribir``. Orden (R2): falla cerrada, perfil, plazo, configuración, MIME, tamaño, cuota."""
        limite = time.monotonic() + plazo_s
        motivo = self._motivo_no_disponible()
        if motivo:
            raise InferenciaNoDisponible(motivo)
        modelo = self._modelo_de(perfil)
        if plazo_s <= 0:
            raise TiempoAgotado("plazo_agotado")
        ajustes = self._config.get("audio")
        if not isinstance(ajustes, Mapping):
            raise InferenciaNoDisponible("configuracion_invalida")
        mimes = ajustes.get("mimes_permitidos")
        max_bytes = ajustes.get("max_bytes")
        por_token = ajustes.get("bytes_por_token_estimado")
        instruccion = ajustes.get("instruccion")
        if not (
            isinstance(mimes, list)
            and mimes
            and all(isinstance(m, str) for m in mimes)
            and all(isinstance(n, int) and not isinstance(n, bool) and n > 0 for n in (max_bytes, por_token))
            and isinstance(instruccion, str)
            and instruccion.strip()
        ):
            raise InferenciaNoDisponible("configuracion_invalida")
        # R1: la entrada se valida antes de reservar cuota o llamar al proveedor.
        tipo = str(mime).split(";", 1)[0].strip().lower()
        if tipo not in mimes:
            raise InferenciaNoDisponible("audio_formato_no_permitido")
        if not 0 < len(audio) <= max_bytes:
            raise InferenciaNoDisponible("audio_tamano_invalido")
        respuesta, real = self._llamar_con_reintento(
            modelo,
            [{"role": "user", "parts": [{"inline_data": {"mime_type": tipo, "data": audio}}]}],
            math.ceil(len(audio) / por_token),
            limite,
            lambda restante, max_salida: {
                "system_instruction": instruccion,
                "automatic_function_calling": {"disable": True},
                "max_output_tokens": max_salida,
                "http_options": {"timeout": max(1, int(restante * 1000))},
            },
        )
        texto = _texto_transcrito(respuesta)
        entrada, salida = _tokens_de(respuesta)
        # R6: solo modelo, tokens y costo; nunca el texto ni el audio.
        _LOG.debug("transcripcion modelo=%s entrada=%s salida=%s costo=%s", modelo, entrada, salida, real)
        return Transcripcion(texto=texto, uso=UsoTokens(entrada, salida, real), costo_usd=real, modelo=modelo)

    # ¤inferencia
    def _llamar_con_reintento(
        self,
        modelo: str,
        contenidos: list[dict[str, Any]],
        entrada_estimada: int,
        limite: float,
        configurar: Callable[[float, int], dict[str, Any]],
    ) -> tuple[Any, Decimal]:
        """Reserva el peor caso, llama al proveedor con un único reintento ante 5xx o 429 y concilia con el real."""
        max_salida = int(self._config["max_output_tokens"])
        reintentos = int(self._config.get("reintentos", 1))
        espera_base = float(self._config.get("espera_reintento_s", 1.0))
        espera_maxima = float(self._config.get("espera_maxima_s", 5.0))
        for intento in range(reintentos + 1):
            restante = limite - time.monotonic()
            if restante <= 0:
                raise TiempoAgotado("plazo_agotado")
            # La cuota se consulta después de la falla cerrada y antes del proveedor: una petición inválida no gasta.
            # Se reserva el peor caso (entrada estimada + salida máxima) y luego se concilia con el real (C3).
            reservado = self._costo(modelo, entrada_estimada, max_salida)
            if self._cuota is not None and not self._cuota.reservar(reservado):
                raise InferenciaNoDisponible("tope_diario_alcanzado")
            try:
                respuesta = self._cliente_real().models.generate_content(
                    model=modelo, contents=contenidos, config=configurar(restante, max_salida)
                )
            except Exception as exc:  # noqa: BLE001 - el SDK y httpx tienen varias jerarquías
                # La reserva se conserva: el proveedor pudo haber cobrado la llamada fallida.
                if _es_timeout(exc):
                    raise TiempoAgotado(f"tiempo_agotado:{type(exc).__name__}") from exc
                if intento >= reintentos or not _reintentable(exc):
                    raise InferenciaNoDisponible(f"proveedor_no_disponible:{type(exc).__name__}") from exc
                espera = _espera_reintento(exc, espera_base, lambda minimo, maximo: random.uniform(minimo, maximo))
                # R3: tope de espera; R4: tras esperar debe quedar al menos la base para la segunda llamada.
                if espera <= espera_maxima and limite - time.monotonic() - espera >= espera_base:
                    time.sleep(espera)
                    continue
                raise InferenciaNoDisponible(f"proveedor_no_disponible:{type(exc).__name__}") from exc
            real = self._costo(modelo, *_tokens_de(respuesta))
            if self._cuota is not None:
                try:
                    self._cuota.conciliar(reservado, real)
                except Exception as exc:  # noqa: BLE001 - K3: la respuesta ya está pagada
                    # Queda la reserva del peor caso: el tope sobrestima, nunca subestima.
                    _LOG.warning("conciliacion_fallida tipo=%s reservado=%s real=%s", type(exc).__name__, reservado, real)
            return respuesta, real
        raise InferenciaNoDisponible("proveedor_no_disponible")  # pragma: no cover

    # ¤inferencia
    def _configuracion(self, peticion: PeticionInferencia, restante_s: float, max_salida: int) -> dict[str, Any]:
        configuracion: dict[str, Any] = {
            "system_instruction": peticion.system,
            "automatic_function_calling": {"disable": True},
            "max_output_tokens": max_salida,
            "http_options": {"timeout": max(1, int(restante_s * 1000))},
        }
        if peticion.herramientas:
            configuracion["tools"] = [{"function_declarations": [
                {"name": h.nombre, "description": h.descripcion, "parameters_json_schema": dict(h.esquema_json)}
                for h in peticion.herramientas
            ]}]
        return configuracion


# ¤inferencia
def _tokens_de(respuesta: Any) -> tuple[int, int]:
    """Entrada y salida desde usage_metadata; los tokens de pensamiento se cobran como salida (D9)."""
    uso = _campo(respuesta, "usage_metadata")
    entrada = int(_campo(uso, "prompt_token_count") or 0)
    salida = int(_campo(uso, "candidates_token_count") or 0) + int(_campo(uso, "thoughts_token_count") or 0)
    return entrada, salida


# ¤inferencia
def _estimar_tokens(peticion: PeticionInferencia) -> int:
    caracteres = len(peticion.system) + sum(len(m.texto) for m in peticion.mensajes)
    return max(1, caracteres // 4)


# ¤inferencia
def _contenido(mensaje: MensajeNeutro) -> dict[str, Any]:
    if mensaje.rol == "resultados":
        return {"role": "user", "parts": [
            {"function_response": {"id": r.id, "name": r.nombre, "response": dict(r.contenido)}}
            for r in mensaje.resultados
        ]}
    if mensaje.rol == "modelo":
        partes = [_parte_desde_contexto(p) for p in (mensaje.contexto_turno or {}).get("partes", [])]
        return {"role": "model", "parts": partes or [{"text": mensaje.texto}]}
    return {"role": "user", "parts": [{"text": mensaje.texto}]}


# ¤inferencia
def _parte_desde_contexto(parte: Mapping[str, Any]) -> dict[str, Any]:
    salida: dict[str, Any] = {}
    if parte.get("texto") is not None:
        salida["text"] = parte["texto"]
    if parte.get("llamada"):
        llamada = parte["llamada"]
        salida["function_call"] = {"id": llamada["id"], "name": llamada["nombre"], "args": llamada["argumentos"]}
    if parte.get("firma"):
        salida["thought_signature"] = base64.b64decode(parte["firma"])
    return salida


# ¤inferencia
def _texto_transcrito(respuesta: Any) -> str:
    """Texto recortado de la transcripción; vacío o con un final fuera de ``_FINALES_UTILIZABLES`` no se usa (R4)."""
    candidatos = _campo(respuesta, "candidates") or []
    if not candidatos:
        raise RespuestaNoUtilizable("respuesta_vacia")
    candidato = candidatos[0]
    final = _campo(candidato, "finish_reason")
    final = str(getattr(final, "name", final) or "")
    if final not in _FINALES_UTILIZABLES:
        raise RespuestaNoUtilizable(final.lower())
    partes = _campo(_campo(candidato, "content"), "parts") or []
    texto = "".join(t for t in (_campo(parte, "text") for parte in partes) if isinstance(t, str)).strip()
    if not texto:
        raise RespuestaNoUtilizable("respuesta_vacia")
    return texto


# ¤inferencia
def _a_respuesta(respuesta: Any, modelo: str, costo: Decimal) -> RespuestaInferencia:
    candidatos = _campo(respuesta, "candidates") or []
    if not candidatos:
        raise RespuestaNoUtilizable("respuesta_vacia")
    candidato = candidatos[0]
    final = _campo(candidato, "finish_reason")
    final = str(getattr(final, "name", final) or "")
    if final not in _FINALES_UTILIZABLES:
        raise RespuestaNoUtilizable(final.lower())
    textos: list[str] = []
    llamadas: list[LlamadaNeutra] = []
    partes_contexto: list[dict[str, Any]] = []
    for indice, parte in enumerate(_campo(_campo(candidato, "content"), "parts") or []):
        entrada: dict[str, Any] = {}
        texto = _campo(parte, "text")
        if texto:
            textos.append(texto)
            entrada["texto"] = texto
        funcion = _campo(parte, "function_call")
        if funcion is not None:
            llamada = LlamadaNeutra(
                id=str(_campo(funcion, "id") or f"llamada-{indice}"),
                nombre=str(_campo(funcion, "name")),
                argumentos=dict(_campo(funcion, "args") or {}),
            )
            llamadas.append(llamada)
            entrada["llamada"] = {"id": llamada.id, "nombre": llamada.nombre, "argumentos": dict(llamada.argumentos)}
        firma = _campo(parte, "thought_signature")
        if firma:
            entrada["firma"] = base64.b64encode(firma).decode("ascii")
        if entrada:
            partes_contexto.append(entrada)
    if not textos and not llamadas:
        raise RespuestaNoUtilizable("respuesta_vacia")
    entrada_tokens, salida_tokens = _tokens_de(respuesta)
    return RespuestaInferencia(
        texto="".join(textos),
        llamadas=tuple(llamadas),
        uso=UsoTokens(entrada_tokens, salida_tokens, costo),
        modelo=modelo,
        contexto_turno={"partes": partes_contexto},
    )
