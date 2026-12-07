# ¤arm-jarvis
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-507 (docs/spec/tareas/T-507.md): el ARM extrae las ventas con el modelo a través de la compuerta ``inferencia``.

La sala inferencia es real (``InferenciaService``) con su cliente de prueba inyectado: sin red, sin ``DATABASE_URL``
ni ``PII_VAULT_KEY``. Todas las pruebas, salvo A14 (guarda), afirman con ``inspect.signature`` que existe el
parámetro ``inferencia`` antes de construir: el rojo cae por ``AssertionError`` y no por ``TypeError``.
"""
from __future__ import annotations

import inspect
import math
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from features.arm_jarvis.arm_jarvis_service import ArmJarvisService, cargar_config
from features.arm_jarvis.dobles_internal import DobleSeguridad
from features.inferencia.inferencia_service import (
    MODELOS_PERMITIDOS,
    EstadoInferencia,
    InferenciaService,
    LlamadaNeutra,
    RespuestaInferencia,
    UsoTokens,
)
from features.inferencia.inferencia_service import cargar_config as config_inferencia
from features.observabilidad.tipos import LogConPII
from features.seguridad.seguridad_service import SeguridadService

RAIZ = Path(__file__).resolve().parents[2]
ENTORNO = {"GOOGLE_CLOUD_PROJECT": "proyecto-de-prueba", "VERTEX_LOCATION": "us"}
VENDEDOR = "tel_vendedora_t507"
TEXTO_FALLA = "No pude procesar tu mensaje en este momento. Vuelve a enviarlo en unos minutos."
PREGUNTA_PRODUCTO = "¿Qué producto o unidad se vendió?"
PREGUNTA_MONTO = "¿Cuál fue el monto de la venta?"
SALUDO = "Hola, soy el asistente de ventas."
TEXTO_REGLAS = "vendí Domo Lago 2 noches a Juan Perez por 240 USD"
TELEFONO = "0991234567"
CORREO = "ana@x.com"
VENTA = {"producto": "Domo Lago", "monto": 240, "noches": 2, "fecha_llegada": "2027-01-15", "cliente": "Juan Perez"}
PREVIOS = ["config", "seguridad", "comisiones", "crm", "canal", "observabilidad", "conexion", "reloj"]


@pytest.fixture(autouse=True)
def _sin_entorno_real(monkeypatch: pytest.MonkeyPatch) -> None:
    for nombre in ("GOOGLE_API_KEY", "GEMINI_API_KEY", "DATABASE_URL", "PII_VAULT_KEY"):
        monkeypatch.delenv(nombre, raising=False)


def _parametros() -> Any:
    parametros = inspect.signature(ArmJarvisService.__init__).parameters
    assert "inferencia" in parametros, "T-507: ArmJarvisService.__init__ no acepta inferencia"
    return parametros


# --- Dobles ---------------------------------------------------------------------------------------------


def _parte(texto: str | None = None, llamada: tuple[str, str, Any] | None = None) -> Any:
    funcion = SimpleNamespace(id=llamada[0], name=llamada[1], args=llamada[2]) if llamada else None
    return SimpleNamespace(text=texto, function_call=funcion, thought_signature=None)


def _respuesta(*partes: Any) -> Any:
    candidato = SimpleNamespace(content=SimpleNamespace(role="model", parts=list(partes)), finish_reason="STOP")
    uso = SimpleNamespace(prompt_token_count=120, candidates_token_count=40, thoughts_token_count=0)
    return SimpleNamespace(candidates=[candidato], usage_metadata=uso, text=None)


def _ventas(*ventas: Any) -> Any:
    return _respuesta(_parte(llamada=("c1", "registrar_ventas", {"ventas": list(ventas)})))


class ErrorProveedor(Exception):
    def __init__(self, code: int) -> None:
        super().__init__(f"HTTP {code}")
        self.code = code


class DobleGenai:
    """Mismo contrato que ``genai.Client``: guarda lo que recibe y contesta lo programado."""

    def __init__(self, *respuestas: Any) -> None:
        self._respuestas = list(respuestas)
        self.llamadas: list[dict[str, Any]] = []
        self.models = SimpleNamespace(generate_content=self._generar)

    def _generar(self, *, model: str, contents: Any, config: Any = None) -> Any:
        self.llamadas.append({"model": model, "contents": list(contents), "config": config})
        respuesta = self._respuestas.pop(0) if self._respuestas else _respuesta(_parte(texto="ok"))
        if isinstance(respuesta, BaseException):
            raise respuesta
        return respuesta


class CuotaContada:
    def __init__(self, agotada: bool = False) -> None:
        self.agotada = agotada
        self.reservas: list[Decimal] = []
        self.conciliaciones: list[tuple[Decimal, Decimal]] = []

    def reservar(self, costo: Decimal) -> bool:
        self.reservas.append(costo)
        return not self.agotada

    def conciliar(self, reservado: Decimal, real: Decimal) -> None:
        self.conciliaciones.append((reservado, real))


_SEGURIDAD_REAL: list[SeguridadService] = []


def _seguridad_real() -> SeguridadService:
    if not _SEGURIDAD_REAL:
        _SEGURIDAD_REAL.append(SeguridadService())
    return _SEGURIDAD_REAL[0]


class SeguridadQueTokeniza:
    """Audita como el doble del ARM y delega la tokenización en un ``SeguridadService`` real."""

    def __init__(self) -> None:
        self.auditados: list[Any] = []

    def auditar(self, evento: Any) -> None:
        self.auditados.append(evento)

    def rehidratar(self, texto: str, conversacion_id: str = "") -> str:
        return texto

    def tokenizar_estructura(self, valor: Any, conversacion_id: str, **opciones: Any) -> Any:
        return _seguridad_real().tokenizar_estructura(valor, conversacion_id, **opciones)


class SeguridadQueLanza(SeguridadQueTokeniza):
    def tokenizar_estructura(self, valor: Any, conversacion_id: str, **opciones: Any) -> Any:
        raise RuntimeError("bóveda no disponible")


class ObservabilidadEspia:
    def __init__(self, falla: BaseException | None = None) -> None:
        self.falla = falla
        self.logs: list[tuple[str, str, dict[str, Any]]] = []

    def log(self, nivel: str, evento: str, **campos: Any) -> None:
        self.logs.append((nivel, evento, campos))
        if self.falla is not None:
            raise self.falla

    def alertar(self, *args: Any, **kwargs: Any) -> None:
        pass


class EspiaInferencia:
    def __init__(self, *ventas: Any) -> None:
        self._ventas = list(ventas)
        self.peticiones: list[Any] = []

    def estado(self) -> EstadoInferencia:
        return EstadoInferencia(disponible=True, motivo="", region="us", ubicacion="")

    def generar(self, peticion: Any) -> RespuestaInferencia:
        self.peticiones.append(peticion)
        llamada = LlamadaNeutra(id="c1", nombre="registrar_ventas", argumentos={"ventas": list(self._ventas)})
        return RespuestaInferencia(texto="", llamadas=(llamada,), uso=UsoTokens(), modelo="espia")


class Mensaje:
    def __init__(self, remitente: str, texto: str, mensaje_id: str) -> None:
        self.remitente = remitente
        self.texto = texto
        self.mensaje_id = mensaje_id


def _arm(
    *respuestas: Any,
    seguridad: Any = None,
    cuota: CuotaContada | None = None,
    observabilidad: Any = None,
    config: Any = None,
    reloj: Any = None,
    inferencia: Any = None,
) -> SimpleNamespace:
    _parametros()
    doble = DobleGenai(*respuestas)
    cuota = cuota if cuota is not None else CuotaContada()
    if inferencia is None:
        inferencia = InferenciaService(ENTORNO, cuota=cuota)
        inferencia.inyectar_cliente_de_prueba(doble)
    opciones: dict[str, Any] = {"seguridad": seguridad or SeguridadQueTokeniza(), "inferencia": inferencia}
    if observabilidad is not None:
        opciones["observabilidad"] = observabilidad
    if reloj is not None:
        opciones["reloj"] = reloj
    servicio = ArmJarvisService(config, **opciones)
    vendedor = servicio.registrar_vendedor(telefono_token=VENDEDOR, nombre="Vendedora T507")
    return SimpleNamespace(servicio=servicio, doble=doble, cuota=cuota, vendedor=vendedor)


def _procesar(arm: SimpleNamespace, texto: str, mensaje_id: str = "m507", remitente: str = VENDEDOR) -> str:
    return arm.servicio.procesar(Mensaje(remitente, texto, mensaje_id))


def _ventas_de(arm: SimpleNamespace) -> tuple[Any, ...]:
    return tuple(arm.servicio.listar(vendedor_id=arm.vendedor.vendedor_id))


# --- R1 -------------------------------------------------------------------------------------------------


def test_r1_firma_solo_crece() -> None:
    parametros = _parametros()
    assert list(parametros)[1:] == [*PREVIOS, "inferencia"]
    inferencia = parametros["inferencia"]
    assert inferencia.kind is inspect.Parameter.KEYWORD_ONLY
    assert inferencia.default is None


# --- R2, R3: el modelo extrae, una llamada por mensaje -----------------------------------------------------


def test_r2_extrae_con_el_modelo() -> None:
    arm = _arm(_ventas(VENTA))
    respuesta = _procesar(arm, "dos noches, el domo del lago, doscientos cuarenta", "m507_a2")
    assert "Ticket: V-" in respuesta
    (venta,) = _ventas_de(arm)
    extraida = venta.extraida
    assert (extraida.producto, extraida.propiedad_id, extraida.monto) == ("Domo Lago", "glamping", Decimal("240.00"))
    assert (extraida.noches, extraida.fecha_llegada, extraida.cliente_token) == (2, date(2027, 1, 15), "Juan Perez")
    assert len(arm.doble.llamadas) == 1
    perfil = cargar_config()["extraccion"]["perfil"]
    assert arm.doble.llamadas[0]["model"] == config_inferencia()["modelos_permitidos"][perfil]


def test_r3_un_mensaje_es_una_llamada() -> None:
    segunda = {"producto": "Domo Montaña", "monto": 150, "noches": 1, "cliente": "Ana Gomez"}
    arm = _arm(_ventas(VENTA, segunda), _ventas(segunda))
    texto = "1) Domo Lago 2 noches a Juan Perez por 240 USD. 2) Domo Montaña 1 noche a Ana Gomez por 150 USD."
    respuesta = _procesar(arm, texto, "m507_a3")
    assert respuesta.count("Ticket: V-") == 2
    assert len(_ventas_de(arm)) == 2
    assert len(arm.doble.llamadas) == 1
    assert (len(arm.cuota.reservas), len(arm.cuota.conciliaciones)) == (1, 1)


# --- R4, R5: falla cerrada ------------------------------------------------------------------------------


@pytest.mark.parametrize("falla", ["proveedor_403", "cuota_rechaza"])
def test_r4_inferencia_falla_cerrada(falla: str) -> None:
    if falla == "proveedor_403":
        arm = _arm(ErrorProveedor(403))
    else:
        arm = _arm(_ventas(VENTA), cuota=CuotaContada(agotada=True))
    respuesta = _procesar(arm, TEXTO_REGLAS, f"m507_a4_{falla}")
    assert respuesta == TEXTO_FALLA
    assert "¤" not in respuesta and "\u00a6" not in respuesta
    assert _ventas_de(arm) == ()


SALIDAS_INVALIDAS = {
    "solo_texto_json": _respuesta(_parte(texto='{"ventas": [{"producto": "Domo Lago", "monto": 240}]}')),
    "otra_herramienta": _respuesta(_parte(llamada=("c1", "consultar_disponibilidad", {"ventas": [VENTA]}))),
    "dos_llamadas": _respuesta(
        _parte(llamada=("c1", "registrar_ventas", {"ventas": [VENTA]})),
        _parte(llamada=("c2", "registrar_ventas", {"ventas": [VENTA]})),
    ),
    "ventas_no_lista": _respuesta(_parte(llamada=("c1", "registrar_ventas", {"ventas": "Domo Lago 240"}))),
    "elemento_no_objeto": _respuesta(_parte(llamada=("c1", "registrar_ventas", {"ventas": ["Domo Lago 240"]}))),
    "sin_ventas": _respuesta(_parte(llamada=("c1", "registrar_ventas", {"resumen": "Domo Lago 240"}))),
}


@pytest.mark.parametrize("salida", list(SALIDAS_INVALIDAS))
def test_r5_salida_invalida_no_crea_venta(salida: str) -> None:
    arm = _arm(SALIDAS_INVALIDAS[salida])
    respuesta = _procesar(arm, TEXTO_REGLAS, f"m507_a5_{salida}")
    assert respuesta == TEXTO_FALLA
    assert _ventas_de(arm) == ()
    assert len(arm.doble.llamadas) == 1


# --- R6, R7, R8: lo que el modelo devuelve se valida --------------------------------------------------------


@pytest.mark.parametrize("producto", ["Castillo Medieval", "Domo Fantasma", "Suite Presidencial", None])
def test_r6_producto_fuera_del_catalogo_se_pregunta(producto: str | None) -> None:
    venta = {"monto": 240, "cliente": "Juan Perez"}
    if producto is not None:
        venta["producto"] = producto
    arm = _arm(_ventas(venta))
    respuesta = _procesar(arm, f"vendí {producto or 'algo'} por 240 USD", "m507_a6")
    assert respuesta == PREGUNTA_PRODUCTO
    assert _ventas_de(arm) == ()


@pytest.mark.parametrize("monto", [-5, 0, "abc", True, None], ids=["negativo", "cero", "texto", "booleano", "ausente"])
def test_r7_monto_invalido_se_pregunta(monto: Any) -> None:
    venta: dict[str, Any] = {"producto": "Domo Lago", "cliente": "Juan Perez"}
    if monto is not None:
        venta["monto"] = monto
    arm = _arm(_ventas(venta))
    respuesta = _procesar(arm, "vendí Domo Lago a Juan Perez", "m507_a7")
    assert respuesta == PREGUNTA_MONTO
    assert _ventas_de(arm) == ()


def test_r8_lista_vacia_es_no_es_venta() -> None:
    arm = _arm(_ventas())
    respuesta = _procesar(arm, "Hola, buenas tardes", "m507_a8")
    assert respuesta.startswith(SALUDO)
    assert _ventas_de(arm) == ()
    assert len(arm.doble.llamadas) == 1


# --- R9: nada sin tokenizar sale del ARM --------------------------------------------------------------------


def test_r9_el_modelo_recibe_texto_tokenizado() -> None:
    arm = _arm(_ventas(VENTA))
    _procesar(arm, f"vendí Domo Lago a Juan Perez tel {TELEFONO}, correo {CORREO} por 240 USD", "m507_a9")
    assert len(arm.doble.llamadas) == 1
    enviado = repr(arm.doble.llamadas[0])
    assert TELEFONO not in enviado and CORREO not in enviado
    assert "[TELEFONO_1]" in enviado and "[CORREO_1]" in enviado


def test_r9_la_venta_guarda_el_texto_tokenizado() -> None:
    arm = _arm(_ventas(VENTA))
    _procesar(arm, f"vendí Domo Lago a Juan Perez tel {TELEFONO} por 240 USD", "m507_a10")
    (venta,) = _ventas_de(arm)
    assert "[TELEFONO_1]" in venta.texto_original_token
    assert TELEFONO not in venta.texto_original_token


@pytest.mark.parametrize("seguridad", ["sin_tokenizador", "tokenizacion_fallida"])
def test_r9_sin_tokenizar_no_se_llama_al_modelo(seguridad: str) -> None:
    doble_seguridad = DobleSeguridad() if seguridad == "sin_tokenizador" else SeguridadQueLanza()
    arm = _arm(_ventas(VENTA), seguridad=doble_seguridad)
    respuesta = _procesar(arm, f"vendí Domo Lago a Juan Perez tel {TELEFONO} por 240 USD", f"m507_a11_{seguridad}")
    assert arm.doble.llamadas == []
    assert respuesta == TEXTO_FALLA
    assert _ventas_de(arm) == ()


# --- R10: prompt y esquema del ARM ------------------------------------------------------------------------


def test_r10_peticion_con_prompt_y_esquema_propios_del_arm() -> None:
    _parametros()
    config = {**cargar_config(), "extraccion": {"perfil": "principal", "plazo_s": 7.5}}
    espia = EspiaInferencia(VENTA)
    arm = _arm(config=config, inferencia=espia)
    _procesar(arm, f"vendí Domo Lago a Juan Perez tel {TELEFONO} por 240 USD", "m507_a12")
    assert len(espia.peticiones) == 1
    peticion = espia.peticiones[0]
    assert (peticion.perfil, peticion.plazo_s) == ("principal", 7.5)
    assert isinstance(peticion.system, str) and peticion.system.strip()
    assert len(peticion.mensajes) == 1
    assert peticion.mensajes[0].rol == "usuario"
    assert TELEFONO not in peticion.mensajes[0].texto
    assert [h.nombre for h in peticion.herramientas] == ["registrar_ventas"]
    esquema = peticion.herramientas[0].esquema_json
    assert "ventas" in esquema["required"]
    assert esquema["properties"]["ventas"]["type"] == "array"

    extraccion = cargar_config()["extraccion"]
    assert extraccion["perfil"] in ("principal", "economico")
    assert float(extraccion["plazo_s"]) > 0
    yaml_sala = (RAIZ / "features/arm_jarvis/config_arm_jarvis.yaml").read_text(encoding="utf-8")
    assert not [m for m in MODELOS_PERMITIDOS if m in yaml_sala]
    assert "gemini" not in yaml_sala.lower()


# --- R11 a R14 ------------------------------------------------------------------------------------------


def test_r11_reentrega_no_vuelve_al_modelo() -> None:
    arm = _arm(_ventas(VENTA), _ventas(VENTA))
    primera = _procesar(arm, TEXTO_REGLAS, "m507_a13")
    assert "Ticket: V-" in primera, "premisa: la primera entrega registra la venta"
    segunda = _procesar(arm, TEXTO_REGLAS, "m507_a13")
    assert "Venta ya registrada previamente" in segunda
    assert len(_ventas_de(arm)) == 1
    assert len(arm.doble.llamadas) == 1


def test_r12_sin_inferencia_sigue_el_extractor_de_reglas() -> None:
    servicio = ArmJarvisService(seguridad=DobleSeguridad())
    vendedor = servicio.registrar_vendedor(telefono_token=VENDEDOR, nombre="Vendedora T507")
    respuesta = servicio.procesar(Mensaje(VENDEDOR, TEXTO_REGLAS, "m507_a14"))
    assert "Ticket: V-" in respuesta
    assert "240.00 USD" in respuesta
    assert len(servicio.listar(vendedor_id=vendedor.vendedor_id)) == 1


def test_r13_inferencia_no_disponible_por_configuracion_usa_las_reglas() -> None:
    _parametros()
    inferencia = InferenciaService(ENTORNO)
    assert inferencia.estado().disponible is False, "premisa: sin cliente ni tope la sala no está disponible"
    arm = _arm(inferencia=inferencia)
    respuesta = _procesar(arm, TEXTO_REGLAS, "m507_a15")
    assert "Ticket: V-" in respuesta
    assert "240.00 USD" in respuesta
    assert len(_ventas_de(arm)) == 1


def test_r14_el_modelo_va_despues_de_las_guardas() -> None:
    arm = _arm(_ventas(VENTA), _ventas(VENTA))
    assert _procesar(arm, TEXTO_REGLAS, "m507_a16_1", remitente="tel_desconocido") == ""
    assert _procesar(arm, "¿Cuánto llevo este mes?", "m507_a16_2").startswith("Resumen de comisiones")
    assert arm.doble.llamadas == []


# --- R15, R16: cuota y observabilidad ------------------------------------------------------------------------


def test_r15_cuota_reserva_y_concilia_sin_reintento_propio() -> None:
    arm = _arm(_ventas(VENTA))
    assert "Ticket: V-" in _procesar(arm, TEXTO_REGLAS, "m507_a17_1")
    assert (len(arm.cuota.reservas), len(arm.cuota.conciliaciones)) == (1, 1)
    reservado, real = arm.cuota.conciliaciones[0]
    assert real <= reservado

    agotado = _arm(_ventas(VENTA), _ventas(VENTA), cuota=CuotaContada(agotada=True))
    assert _procesar(agotado, TEXTO_REGLAS, "m507_a17_2") == TEXTO_FALLA
    assert len(agotado.cuota.reservas) == 1
    assert agotado.doble.llamadas == []


def test_r16_el_log_de_la_falla_no_lleva_datos_del_mensaje() -> None:
    observabilidad = ObservabilidadEspia()
    arm = _arm(_ventas(VENTA), cuota=CuotaContada(agotada=True), observabilidad=observabilidad)
    respuesta = _procesar(arm, f"vendí Domo Lago a Juan Perez tel {TELEFONO} por 240 USD", "m507_a18")
    assert respuesta == TEXTO_FALLA, "premisa: la cuota agotada falla cerrada"
    assert len(observabilidad.logs) == 1
    nivel, evento, campos = observabilidad.logs[0]
    assert (nivel, evento, campos.get("motivo")) == ("warning", "extraccion_no_disponible", "tope_diario_alcanzado")
    registro = repr(observabilidad.logs)
    assert "Juan" not in registro and "Perez" not in registro
    assert TELEFONO not in registro and "[TELEFONO_1]" not in registro


def test_r16_un_log_que_lanza_no_rompe_la_respuesta() -> None:
    observabilidad = ObservabilidadEspia(falla=LogConPII("campo_con_pii"))
    arm = _arm(_ventas(VENTA), cuota=CuotaContada(agotada=True), observabilidad=observabilidad)
    respuesta = _procesar(arm, TEXTO_REGLAS, "m507_a21")
    assert respuesta == TEXTO_FALLA
    assert _ventas_de(arm) == ()


# --- R17: documentación ------------------------------------------------------------------------------------


def test_r17_el_documento_de_la_sala_describe_la_inferencia() -> None:
    _parametros()
    documento = (RAIZ / "docs/modulos/arm_jarvis.md").read_text(encoding="utf-8")
    assert "inferencia=None" in documento
    assert "ANTHROPIC_API_KEY" not in documento
    assert "Claude multimodal" not in documento


# --- R7 (noches, fecha y montos no finitos) y R18 --------------------------------------------------------------


@pytest.mark.parametrize(
    "campos",
    [{"noches": 0}, {"noches": -1}, {"noches": "dos"}, {"noches": True},
     {"fecha_llegada": "mañana"}, {"fecha_llegada": "2027-13-40"}],
    ids=["noches_cero", "noches_negativas", "noches_texto", "noches_booleano", "fecha_manana", "fecha_imposible"],
)
def test_r7_noches_y_fecha_invalidas_se_descartan(campos: dict[str, Any]) -> None:
    arm = _arm(_ventas({"producto": "Domo Lago", "monto": 240, "cliente": "Juan Perez", **campos}))
    respuesta = _procesar(arm, TEXTO_REGLAS, "m507_a20")
    assert "Ticket: V-" in respuesta
    (venta,) = _ventas_de(arm)
    assert venta.extraida.noches is None
    assert venta.extraida.fecha_llegada is None


def test_r18_la_fecha_sale_del_reloj() -> None:
    arm = _arm(_ventas(VENTA), reloj=lambda: date(2031, 3, 15))
    _procesar(arm, TEXTO_REGLAS, "m507_a22")
    (venta,) = _ventas_de(arm)
    assert venta.extraida.fecha_venta == date(2031, 3, 15)
    assert venta.ticket.startswith("V-2031-")


@pytest.mark.parametrize(
    ("monto", "esperado"),
    [("nan", None), ("inf", None), (math.inf, None), ("500.5", Decimal("500.50"))],
    ids=["texto_nan", "texto_inf", "infinito", "texto_valido"],
)
def test_r7_monto_no_finito(monto: Any, esperado: Decimal | None) -> None:
    arm = _arm(_ventas({"producto": "Domo Lago", "monto": monto, "cliente": "Juan Perez"}))
    respuesta = _procesar(arm, "vendí Domo Lago a Juan Perez", "m507_a23")
    if esperado is None:
        assert respuesta == PREGUNTA_MONTO
        assert _ventas_de(arm) == ()
    else:
        assert "500.50 USD" in respuesta
        (venta,) = _ventas_de(arm)
        assert venta.extraida.monto == esperado


# --- ADR-0029: el perfil de la extracción es principal -------------------------------------------------------


def test_adr0029_la_extraccion_usa_el_perfil_principal() -> None:
    assert cargar_config().get("extraccion", {}).get("perfil") == "principal"
    espia = EspiaInferencia(VENTA)
    arm = _arm(inferencia=espia)
    assert "Ticket: V-" in _procesar(arm, TEXTO_REGLAS, "m507_a24")
    assert [peticion.perfil for peticion in espia.peticiones] == ["principal"]
