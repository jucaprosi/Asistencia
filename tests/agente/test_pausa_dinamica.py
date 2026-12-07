# ¤agente-enrutador
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-420 (docs/spec/tareas/T-420.md): la pausa dinámica del asistente.

Una falla del modelo (cuota agotada, proveedor caído, tiempo agotado u otra) abre una pausa que ``estado_asistente``
publica aunque la configuración de la inferencia esté disponible; la pausa termina cuando el modelo responde, y solo
el bucle la mueve. ``MOTIVOS_PAUSA`` y ``motivo_degradacion`` se toman con ``getattr`` y la prueba afirma que
existen: el rojo cae por ``AssertionError`` y no por ``ImportError`` ni ``AttributeError``. A11 no usa ninguno de
los dos (pasa hoy como guarda de los textos al huésped).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest

from features.agente import agente_service as modulo
from features.agente import tipos
from features.agente.agente_service import AgenteService, cargar_config
from features.agente.cliente_modelo_internal import DobleClienteModelo
from features.agente.memoria_internal import MemoriaConversacion
from features.agente.tipos import LlamadaHerramienta, ModeloNoDisponible, Respuesta, RespuestaModelo, TimeoutModelo
from features.seguridad.seguridad_service import Identidad, MensajeLimpio, Rol
from tests.agente.test_degradacion import DobleHerramientas, DobleObservabilidad, DobleSeguridad
from tests.agente.test_estado_asistente import InferenciaFalsa

T0 = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)
T1 = datetime(2026, 12, 7, 12, 5, tzinfo=timezone.utc)
CODIGOS_DEL_MODELO = ("tope_diario_alcanzado", "proveedor_no_disponible", "timeout_modelo", "modelo_no_disponible")
CUOTA = "tope_diario_alcanzado"
FALLA_HERRAMIENTA = "PMSConectorTimeout: Conexión con PMS rechazada o caída"
Q1 = "¿Aceptan mascotas en el glamping?"
R1 = "Sí, aceptamos mascotas pequeñas con aviso previo."


@pytest.fixture
def reloj(monkeypatch: pytest.MonkeyPatch) -> dict[str, datetime]:
    instante = {"t": T0}
    monkeypatch.setattr(modulo, "_ahora", lambda: instante["t"], raising=False)
    return instante


def _servicio(inferencia: Any, *pasos: Any, herramientas: Any = None) -> tuple[AgenteService, DobleClienteModelo]:
    modelo = DobleClienteModelo(list(pasos))
    servicio = AgenteService(
        cargar_config(),
        seguridad=DobleSeguridad(),
        herramientas=herramientas or DobleHerramientas(),
        conocimiento=None,
        canal=None,
        observabilidad=DobleObservabilidad(),
        memoria=MemoriaConversacion(),
        cliente_modelo=modelo,
        inferencia=inferencia,
    )
    return servicio, modelo


def _atender(servicio: AgenteService, conversacion_id: str, texto: str = "Quiero reservar") -> Respuesta:
    mensaje = MensajeLimpio(
        identidad=Identidad(remitente_token=f"tok_{conversacion_id}", rol=Rol.HUESPED_POTENCIAL),
        texto_tokenizado=texto,
        marcas=(),
        conversacion_id=conversacion_id,
    )
    return servicio.atender(mensaje)


def _motivo(respuesta: Any) -> Any:
    motivo = getattr(respuesta, "motivo_degradacion", None)
    assert motivo is not None, "T-420: Respuesta no tiene motivo_degradacion"
    return motivo


def _motivos_pausa() -> frozenset[str]:
    motivos = getattr(tipos, "MOTIVOS_PAUSA", None)
    assert motivos is not None, "T-420: falta MOTIVOS_PAUSA en features/agente/tipos.py"
    return motivos


def _campos(servicio: AgenteService) -> tuple[Any, ...]:
    estado = servicio.estado_asistente()
    return (estado.disponible, estado.motivo, estado.desde, estado.derivadas)


def _pide_herramienta(sufijo: str) -> RespuestaModelo:
    llamada = LlamadaHerramienta(id=f"call_{sufijo}", nombre="consultar_disponibilidad", argumentos={"desde": "2026-12-20"})
    return RespuestaModelo(texto="Revisando", llamadas_herramientas=(llamada,))


def _cuota() -> ModeloNoDisponible:
    return ModeloNoDisponible(detalle_tecnico=CUOTA)


# --- R1 y R2: el motivo viaja y la pausa empieza con una falla del modelo ---------------------------------


def test_r2_cuota_agotada_pausa(reloj: dict[str, datetime]) -> None:
    servicio, _ = _servicio(InferenciaFalsa(disponible=True), _cuota())
    respuesta = _atender(servicio, "conv_a1")
    assert _motivo(respuesta) == CUOTA
    assert _campos(servicio) == (False, CUOTA, T0, 1)


def test_r1_proveedor_sin_sufijo(reloj: dict[str, datetime]) -> None:
    servicio, _ = _servicio(
        InferenciaFalsa(disponible=True), ModeloNoDisponible(detalle_tecnico="proveedor_no_disponible:ServiceUnavailable")
    )
    respuesta = _atender(servicio, "conv_a2")
    assert _motivo(respuesta) == "proveedor_no_disponible"
    assert servicio.estado_asistente().motivo == "proveedor_no_disponible"


def test_r2_timeout_pausa(reloj: dict[str, datetime]) -> None:
    servicio, _ = _servicio(InferenciaFalsa(disponible=True), TimeoutModelo(45.0))
    respuesta = _atender(servicio, "conv_a3")
    assert _motivo(respuesta) == "timeout_modelo"
    assert servicio.estado_asistente().motivo == "timeout_modelo"


@pytest.mark.parametrize(
    ("falla", "esperado"),
    [
        (ModeloNoDisponible(detalle_tecnico="error_raro:¤x"), "modelo_no_disponible"),
        (ModeloNoDisponible(detalle_tecnico="perfil_no_permitido"), "modelo_no_disponible"),
        (ModeloNoDisponible(detalle_tecnico=None), "modelo_no_disponible"),
        (ModeloNoDisponible(detalle_tecnico="tope_diario_alcanzado_bis:x"), "modelo_no_disponible"),
        (_cuota(), CUOTA),
        (ModeloNoDisponible(detalle_tecnico="proveedor_no_disponible:ServiceUnavailable"), "proveedor_no_disponible"),
        (TimeoutModelo(45.0), "timeout_modelo"),
    ],
    ids=["error_raro", "perfil_no_permitido", "sin_detalle", "prefijo_parecido", "cuota", "proveedor", "timeout"],
)
def test_r1_codigo_cerrado(reloj: dict[str, datetime], falla: Exception, esperado: str) -> None:
    motivos = _motivos_pausa()
    servicio, _ = _servicio(InferenciaFalsa(disponible=True), falla)
    respuesta = _atender(servicio, "conv_a4")
    assert _motivo(respuesta) == esperado
    estado = servicio.estado_asistente()
    assert _motivo(respuesta) in motivos and estado.motivo in motivos, (_motivo(respuesta), estado.motivo, motivos)


# --- R3: la pausa termina cuando el modelo responde -----------------------------------------------------


def test_r3_el_modelo_responde_y_termina(reloj: dict[str, datetime]) -> None:
    servicio, _ = _servicio(InferenciaFalsa(disponible=True), _cuota(), RespuestaModelo(texto="Con gusto te ayudo."))
    assert _motivo(_atender(servicio, "conv_a5_1")) == CUOTA
    assert _campos(servicio)[0] is False, "premisa: la pausa se abrió"
    respuesta = _atender(servicio, "conv_a5_2", "Hola, buenas tardes")
    assert respuesta.degradada is False and _motivo(respuesta) == ""
    assert _campos(servicio) == (True, "", None, 0)


def test_r3_falla_de_herramienta_termina(reloj: dict[str, datetime]) -> None:
    herramientas = DobleHerramientas()
    servicio, _ = _servicio(InferenciaFalsa(disponible=True), _cuota(), _pide_herramienta("a6"), herramientas=herramientas)
    assert _motivo(_atender(servicio, "conv_a6_1")) == CUOTA
    assert _campos(servicio)[0] is False, "premisa: la pausa se abrió"
    herramientas.error_programado = FALLA_HERRAMIENTA
    respuesta = _atender(servicio, "conv_a6_2")
    assert _motivo(respuesta) == "herramienta_fallida"
    assert servicio.estado_asistente().disponible is True


# --- R4: solo el bucle mueve la pausa -------------------------------------------------------------------


def test_r4_el_cache_no_termina_la_pausa(reloj: dict[str, datetime]) -> None:
    servicio, modelo = _servicio(InferenciaFalsa(disponible=True), RespuestaModelo(texto=R1), _cuota())
    primera = _atender(servicio, "conv_a7_1", Q1)
    assert primera.degradada is False and primera.texto == R1, "premisa: Q1 se responde sin degradar"
    assert _motivo(_atender(servicio, "conv_a7_2", "Quiero hablar del pago")) == CUOTA
    reloj["t"] = T1
    llamadas_antes = len(modelo.llamadas)
    tercera = _atender(servicio, "conv_a7_3", Q1)
    assert tercera.modelo == "cache_semantico" and len(modelo.llamadas) == llamadas_antes, "premisa: Q1 acierta en el caché"
    estado = servicio.estado_asistente()
    assert (estado.disponible, estado.motivo, estado.desde) == (False, CUOTA, T0)


def test_r4_el_silencio_no_termina_la_pausa(reloj: dict[str, datetime]) -> None:
    servicio, _ = _servicio(InferenciaFalsa(disponible=True), _cuota())
    assert _motivo(_atender(servicio, "conv_a12")) == CUOTA
    servicio.entrar_en_silencio("conv_a12", "handoff")
    reloj["t"] = T1
    respuesta = _atender(servicio, "conv_a12")
    assert respuesta.degradada is True and respuesta.texto == "", "premisa: el silencio devuelve texto vacío"
    assert _motivo(respuesta) == ""
    estado = servicio.estado_asistente()
    assert (estado.disponible, estado.motivo, estado.desde) == (False, CUOTA, T0)


# --- R5: estado_asistente suma la pausa a T-417 ---------------------------------------------------------


def test_r5_la_configuracion_manda(reloj: dict[str, datetime]) -> None:
    servicio, _ = _servicio(InferenciaFalsa(disponible=False, motivo="sin_tope_diario"), TimeoutModelo(45.0))
    respuesta = _atender(servicio, "conv_a8")
    assert _motivo(respuesta) == "timeout_modelo"
    estado = servicio.estado_asistente()
    assert (estado.disponible, estado.motivo) == (False, "sin_tope_diario")


def test_r5_la_primera_cuenta(reloj: dict[str, datetime]) -> None:
    servicio, _ = _servicio(InferenciaFalsa(disponible=True), _cuota(), _cuota(), _cuota())
    for numero in range(3):
        respuesta = _atender(servicio, f"conv_a9_{numero}")
        assert _motivo(respuesta) == CUOTA and respuesta.texto, "premisa: cada atender deriva con texto"
    assert servicio.estado_asistente().derivadas == 3


# --- R7: nada cambia hacia afuera -----------------------------------------------------------------------


def test_r7_campo_con_defecto() -> None:
    assert getattr(Respuesta(texto="x"), "motivo_degradacion", None) == ""


def test_r7_textos_al_huesped_intactos(reloj: dict[str, datetime]) -> None:
    fallas = {
        "timeout_modelo": TimeoutModelo(45.0),
        "sin_detalle": ModeloNoDisponible(detalle_tecnico=None),
        "cuota": _cuota(),
        "proveedor": ModeloNoDisponible(detalle_tecnico="proveedor_no_disponible:ServiceUnavailable"),
        "error_raro": ModeloNoDisponible(detalle_tecnico="error_raro:x"),
    }
    textos = {}
    for nombre, falla in fallas.items():
        servicio, _ = _servicio(InferenciaFalsa(disponible=True), falla)
        respuesta = _atender(servicio, f"conv_a11_{nombre}")
        assert respuesta.degradada is True and respuesta.texto, f"premisa: {nombre} degrada con texto"
        textos[nombre] = respuesta.texto
    assert len(set(textos.values())) == 1, f"el texto al huésped cambia con el código: {textos}"
    texto = next(iter(textos.values()))
    assert not [c for c in CODIGOS_DEL_MODELO if c in texto], f"el texto al huésped lleva un código: {texto}"
