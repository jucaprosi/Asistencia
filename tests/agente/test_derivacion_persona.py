# ¤agente-enrutador
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-421 (docs/spec/tareas/T-421.md): la derivación a una persona (palabra PERSONA y regla del prompt).

R1 y R2: solo el mensaje completo normalizado. R3: sin modelo. R4: ``derivar_a_persona`` crea la conversación, llama
a ``solicitar_humano`` y, si falla, entrega el contacto. R5: sin manipulación. R6: la regla está en los prompts.
R7: sin efectos en el estado del asistente.
"""
from __future__ import annotations

import importlib
import importlib.util
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from features.agente import agente_service as modulo
from features.agente.agente_service import AgenteService, cargar_config
from features.agente.memoria_internal import MemoriaConversacion
from features.agente.tipos import ModeloNoDisponible, ModoAgente, ResultadoHerramienta
from features.seguridad.seguridad_service import Identidad, Rol
from tests.agente.test_degradacion import DobleHerramientas
from tests.agente.test_estado_asistente import T0, T1, InferenciaFalsa, _atender, _estado, _servicio

RAIZ = Path(__file__).resolve().parents[2]
PROMPTS = ("system-prompt-glamping.md", "system-prompt-hospedaje.md", "system-prompt-departamentos.md")
OFERTA = "¿Prefieres que te atienda una persona? Escribe PERSONA"
FALLAS = ("excepcion", "resultado_con_error")


# ¤agente-enrutador
class HerramientasEspia(DobleHerramientas):
    """Registra cada llamada; ``falla`` elige cómo falla ``solicitar_humano``."""

    def __init__(self, falla: str = "") -> None:
        super().__init__()
        self.falla = falla
        self.llamadas: list[tuple[str, dict[str, Any]]] = []

    def ejecutar(self, nombre: str, entrada: Any, identidad: Any, conversacion_id: str) -> ResultadoHerramienta:
        self.llamadas.append((nombre, dict(entrada)))
        if self.falla == "excepcion":
            raise RuntimeError("CRM caído")
        if self.falla == "resultado_con_error":
            return ResultadoHerramienta(nombre=nombre, salida={}, error="CRMNoDisponible")
        return ResultadoHerramienta(nombre=nombre, salida={"registrado": True})


# ¤agente-enrutador
@pytest.fixture
def reloj(monkeypatch: pytest.MonkeyPatch) -> dict[str, datetime]:
    instante = {"t": T0}
    monkeypatch.setattr(modulo, "_ahora", lambda: instante["t"], raising=False)
    return instante


# ¤agente-enrutador
def _derivacion() -> Any:
    nombre = "features.agente.derivacion_internal"
    assert importlib.util.find_spec(nombre) is not None, "T-421: falta features/agente/derivacion_internal.py"
    return importlib.import_module(nombre)


# ¤agente-enrutador
def _montar(falla: str = "", disponible: bool = True, *pasos: Any) -> tuple[AgenteService, Any, HerramientasEspia, Any]:
    herramientas = HerramientasEspia(falla)
    memoria = MemoriaConversacion()
    inferencia = InferenciaFalsa(disponible=disponible, motivo="" if disponible else "sin_tope_diario")
    servicio, modelo = _servicio(inferencia, *pasos, herramientas=herramientas, memoria=memoria)
    return servicio, modelo, herramientas, memoria


# ¤agente-enrutador
def _mensaje(conversacion_id: str, **textos: str) -> SimpleNamespace:
    identidad = Identidad(remitente_token=f"tok_{conversacion_id}", rol=Rol.HUESPED_POTENCIAL)
    return SimpleNamespace(conversacion_id=conversacion_id, identidad=identidad, **textos)


# ¤agente-enrutador
def _derivar(servicio: AgenteService, conversacion_id: str, motivo: str) -> Any:
    metodo = getattr(servicio, "derivar_a_persona", None)
    assert metodo is not None, "T-421: falta AgenteService.derivar_a_persona"
    return metodo(_mensaje(conversacion_id, texto_tokenizado="hola"), motivo)


# ¤agente-enrutador
def _contacto_y_gestor() -> tuple[str, str]:
    config = cargar_config()
    propiedad = config.get("propiedades", {}).get("glamping", {})
    escalamiento = config.get("escalamiento", {})
    contacto = propiedad.get("contacto_humano") or escalamiento.get("contacto_humano_defecto", "+593991234567")
    gestor = propiedad.get("nombre_gestor") or escalamiento.get("nombre_gestor_defecto", "Gestor de Servicio")
    return contacto, gestor


# ¤agente-enrutador
def _en_silencio(memoria: Any, conversacion_id: str) -> bool:
    contexto = memoria.obtener_conversacion(conversacion_id)
    return contexto is not None and contexto.modo == ModoAgente.SILENCIO


# ¤agente-enrutador
def test_r1_normaliza() -> None:
    pide = _derivacion().pide_persona
    assert [pide(t) for t in ("PERSONA", "pérsona", "AGENTE")] == [True, True, True]


# ¤agente-enrutador
def test_r2_solo_mensaje_completo() -> None:
    pide = _derivacion().pide_persona
    textos = ("por persona", "¿cuánto cuesta por persona?", "quiero una persona", "personas")
    assert [pide(t) for t in textos] == [False, False, False, False]


# ¤agente-enrutador
def test_r1_quita_todos_los_espacios() -> None:
    assert _derivacion().pide_persona("  per sona  ") is True


# ¤agente-enrutador
def test_r1_quita_signos() -> None:
    pide = _derivacion().pide_persona
    assert [pide(t) for t in ("¡Persona!", "«humano»", "persona?")] == [True, True, True]


# ¤agente-enrutador
def test_r3_sin_modelo() -> None:
    derivacion = _derivacion()
    servicio, modelo, herramientas, _ = _montar()
    respuesta = _atender(servicio, "a3", "PERSONA")
    assert modelo.llamadas == []
    assert [(n, e["motivo"]) for n, e in herramientas.llamadas] == [("solicitar_humano", "peticion_explicita")]
    assert (respuesta.texto, respuesta.degradada) == (derivacion.TEXTO_DERIVACION, False)
    assert respuesta.herramientas_usadas == ("solicitar_humano",)


# ¤agente-enrutador
def test_r4_entra_en_silencio() -> None:
    _derivacion()
    servicio, modelo, _, memoria = _montar()
    _atender(servicio, "a4", "PERSONA")
    assert _en_silencio(memoria, "a4")
    siguiente = _atender(servicio, "a4", "¿siguen ahí?")
    assert (siguiente.texto, siguiente.degradada) == ("", True)
    assert modelo.llamadas == []


# ¤agente-enrutador
def test_r4_si_falla_la_herramienta_da_el_contacto() -> None:
    _derivacion()
    contacto, gestor = _contacto_y_gestor()
    for falla in FALLAS:
        servicio, _, _, memoria = _montar(falla)
        respuesta = _atender(servicio, f"a5-{falla}", "PERSONA")
        assert respuesta.degradada is True, falla
        assert contacto in respuesta.texto and gestor in respuesta.texto, falla
        assert getattr(respuesta, "motivo_degradacion", None) == "herramienta_caida", falla
        assert not _en_silencio(memoria, f"a5-{falla}"), falla


# ¤agente-enrutador
def test_r5_sin_manipulacion() -> None:
    texto = getattr(_derivacion(), "TEXTO_DERIVACION", None)
    assert texto, "T-421: falta TEXTO_DERIVACION"
    assert not any(marca in texto for marca in ("?", "¿", "http", "¤", "¦"))
    assert not any(caracter.isdigit() for caracter in texto)


# ¤agente-enrutador
def test_r6_regla_en_los_prompts() -> None:
    for nombre in PROMPTS:
        contenido = (RAIZ / "docs" / "prompts" / nombre).read_text(encoding="utf-8")
        assert OFERTA in contenido, f"T-421: falta la oferta de persona en {nombre}"
        assert "solicitar_humano" in contenido, f"T-421: falta solicitar_humano en {nombre}"


# ¤agente-enrutador
def test_r7_no_suma_derivadas(reloj: dict[str, datetime]) -> None:
    derivacion = _derivacion()
    servicio, _, _, _ = _montar(disponible=False)
    respuesta = _atender(servicio, "a8", "PERSONA")
    assert (respuesta.texto, respuesta.degradada) == (derivacion.TEXTO_DERIVACION, False)
    assert _estado(servicio).derivadas == 0


# ¤agente-enrutador
def test_r4_crea_la_conversacion() -> None:
    _derivacion()
    servicio, modelo, _, memoria = _montar()
    assert memoria.obtener_conversacion("a9") is None, "premisa: la conversación no existe"
    _derivar(servicio, "a9", "degradacion")
    assert _en_silencio(memoria, "a9")
    siguiente = _atender(servicio, "a9", "hola")
    assert (siguiente.texto, siguiente.degradada) == ("", True)
    assert modelo.llamadas == []


# ¤agente-enrutador
def test_r7_no_cierra_la_pausa(reloj: dict[str, datetime]) -> None:
    derivacion = _derivacion()
    servicio, _, _, _ = _montar("", True, ModeloNoDisponible(detalle_tecnico="tope_diario_alcanzado"))
    _atender(servicio, "a10-pausa")
    estado = _estado(servicio)
    assert (estado.disponible, estado.motivo) == (False, "tope_diario_alcanzado"), "T-420: la pausa no está abierta"
    reloj["t"] = T1
    assert _atender(servicio, "a10-persona", "PERSONA").texto == derivacion.TEXTO_DERIVACION
    estado = _estado(servicio)
    assert (estado.disponible, estado.motivo, estado.desde) == (False, "tope_diario_alcanzado", T0)


# ¤agente-enrutador
def test_r3_lee_texto_tokenizado_y_texto() -> None:
    derivacion = _derivacion()
    servicio, modelo, _, _ = _montar()
    con_token = servicio.atender(_mensaje("a13-token", texto_tokenizado="PERSONA", texto="otra cosa"))
    solo_texto = servicio.atender(_mensaje("a13-texto", texto="persona"))
    assert con_token.texto == derivacion.TEXTO_DERIVACION
    assert solo_texto.texto == derivacion.TEXTO_DERIVACION
    assert modelo.llamadas == []


# ¤agente-enrutador
def test_r4_la_derivacion_degradada_suma_a_derivadas(reloj: dict[str, datetime]) -> None:
    _derivacion()
    contacto, gestor = _contacto_y_gestor()
    servicio, modelo, _, _ = _montar("resultado_con_error", False)
    respuesta = _atender(servicio, "a14", "PERSONA")
    assert modelo.llamadas == []
    assert respuesta.degradada is True and contacto in respuesta.texto and gestor in respuesta.texto
    assert _estado(servicio).derivadas == 1


# ¤agente-enrutador
def test_r4_el_resumen_depende_del_motivo() -> None:
    _derivacion()
    servicio, _, herramientas, _ = _montar()
    for motivo in ("degradacion", "fuera_alcance", "peticion_explicita"):
        _derivar(servicio, f"a15-{motivo}", motivo)
    resumenes = {entrada["motivo"]: entrada["resumen"] for _, entrada in herramientas.llamadas}
    assert "pidió" not in resumenes["degradacion"]
    assert "pidió" not in resumenes["fuera_alcance"]
    assert "pidió hablar con una persona" in resumenes["peticion_explicita"]


# ¤agente-enrutador
def test_r4_en_silencio_no_repite() -> None:
    _derivacion()
    servicio, _, herramientas, memoria = _montar()
    _atender(servicio, "a16-ya", "hola")
    servicio.entrar_en_silencio("a16-ya", "handoff")
    respuesta = _derivar(servicio, "a16-ya", "degradacion")
    assert herramientas.llamadas == []
    assert (respuesta.texto, respuesta.degradada) == ("", True)
    assert _en_silencio(memoria, "a16-ya")
    for _ in range(3):
        _derivar(servicio, "a16-nueva", "degradacion")
    assert [nombre for nombre, _ in herramientas.llamadas] == ["solicitar_humano"]
