# ¤agente-enrutador
# ¤herramientas-mcp
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-415: los argumentos inválidos vuelven al modelo como error tipado, dentro del tope de iteraciones (A1 a A10).

Lo que el modelo recibió son los ``llamadas[i]["mensajes"]`` del ``DobleClienteModelo``; cada caso afirma que la
llamada existe antes de leerla. El ``EntradaInvalida`` es la clase real de la compuerta de herramientas, con un
``mensaje_usuario`` que nombra el campo ``'hasta'`` y repite un teléfono inventado.
"""
from __future__ import annotations

import json
import uuid
from typing import Any, Iterable, Mapping

import pytest

from features.agente.agente_service import AgenteService, cargar_config
from features.agente.cliente_modelo_internal import DobleClienteModelo
from features.agente.tipos import (
    DefinicionHerramienta,
    LlamadaHerramienta,
    RespuestaModelo,
    ResultadoHerramienta,
)
from features.herramientas_glamping.herramientas_glamping_service import EntradaInvalida, HerramientaNoAutorizada
from features.seguridad.seguridad_service import Identidad, MensajeLimpio, Rol, SeguridadService

HERRAMIENTA = "consultar_disponibilidad"
TELEFONO = "0998877665"
TITULAR = "hash-titular-t415"
MENSAJE_ERROR = f"Entrada inválida para '{HERRAMIENTA}': Error en 'hasta': '{TELEFONO}' is not a 'date'"
SALIDA_OK = {"disponible": True}


class _Observabilidad:
    def __init__(self) -> None:
        self.logs: list[dict[str, Any]] = []

    def iniciar_traza(self, mensaje_id: str | None, conversacion_id: str | None, canal: str) -> str:
        return "traza-t415"

    def cerrar_traza(self, traza_id: str, resultado: str) -> None:
        pass

    def log(self, nivel: str, evento: str, **campos: Any) -> None:
        self.logs.append({"nivel": nivel, "evento": evento, **campos})

    def eventos(self, evento: str) -> list[dict[str, Any]]:
        return [registro for registro in self.logs if registro["evento"] == evento]


class _SeguridadEspia:
    """Delega en ``SeguridadService({})`` real y anota cada ``tokenizar_estructura``."""

    def __init__(self) -> None:
        self._real = SeguridadService({})
        self.llamadas: list[dict[str, Any]] = []

    def tokenizar(self, texto: str, conversacion_id: str, **kwargs: Any) -> str:
        return self._real.tokenizar(texto, conversacion_id, **kwargs)

    def rehidratar(self, texto: str, conversacion_id: str) -> str:
        return self._real.rehidratar(texto, conversacion_id)

    def filtrar_salida(self, texto: str, conversacion_id: str) -> str:
        return self._real.filtrar_salida(texto, conversacion_id)

    def tokenizar_estructura(
        self,
        valor: Any,
        conversacion_id: str,
        titular_hash: str | None = None,
        campos_pii: Iterable[str] | None = None,
        campos_exentos: Mapping[str, str] | None = None,
    ) -> Any:
        self.llamadas.append({
            "valor": json.loads(json.dumps(valor)),
            "conversacion_id": conversacion_id,
            "titular_hash": titular_hash,
            "campos_pii": campos_pii,
            "campos_exentos": campos_exentos,
        })
        return self._real.tokenizar_estructura(
            valor, conversacion_id, titular_hash=titular_hash, campos_pii=campos_pii, campos_exentos=campos_exentos
        )


class _SeguridadQueFalla(_SeguridadEspia):
    def tokenizar_estructura(self, valor: Any, conversacion_id: str, **kwargs: Any) -> Any:
        self.llamadas.append({"valor": valor, "conversacion_id": conversacion_id, **kwargs})
        raise RuntimeError(f"no se pudo tokenizar el contacto {TELEFONO}")


class _Herramientas:
    """Cada ejecución toma el siguiente paso del guion; agotado, repite el último."""

    def __init__(self, *pasos: Any) -> None:
        self._pasos = list(pasos)
        self.ejecuciones: list[str] = []

    def listar(self, rol: str, propiedad_id: str | None) -> tuple[DefinicionHerramienta, ...]:
        return (
            DefinicionHerramienta(
                nombre=HERRAMIENTA,
                descripcion="Herramienta de prueba",
                esquema_entrada={"type": "object"},
                esquema_salida={"type": "object", "properties": {"disponible": {"type": "boolean"}}},
            ),
        )

    def ejecutar(self, nombre: str, entrada: Any, identidad: Any, conversacion_id: str) -> ResultadoHerramienta:
        self.ejecuciones.append(nombre)
        paso = self._pasos[min(len(self.ejecuciones), len(self._pasos)) - 1]
        if isinstance(paso, BaseException):
            raise paso
        return ResultadoHerramienta(nombre=nombre, salida=dict(paso), error=None)


def _entrada_invalida() -> EntradaInvalida:
    return EntradaInvalida(MENSAJE_ERROR, detalle_tecnico=f"valor rechazado {TELEFONO}")


def _pide(*ids: str) -> RespuestaModelo:
    return RespuestaModelo(
        texto="Consulto la disponibilidad.",
        llamadas_herramientas=tuple(
            LlamadaHerramienta(id=i, nombre=HERRAMIENTA, argumentos={"hasta": TELEFONO}) for i in ids
        ),
    )


def _final() -> RespuestaModelo:
    return RespuestaModelo(texto="Listo, ya tengo la información.", llamadas_herramientas=())


def _turno(herramientas: _Herramientas, respuestas: list[RespuestaModelo], seguridad: Any = None) -> dict[str, Any]:
    seguridad = seguridad if seguridad is not None else _SeguridadEspia()
    obs = _Observabilidad()
    modelo = DobleClienteModelo(respuestas)
    servicio = AgenteService(
        cargar_config(), seguridad=seguridad, herramientas=herramientas, observabilidad=obs, cliente_modelo=modelo
    )
    conversacion_id = f"conv_t415_{uuid.uuid4().hex}"
    respuesta = servicio.atender(MensajeLimpio(
        identidad=Identidad(remitente_token="usr_t415", rol=Rol.HUESPED_POTENCIAL, numero_hash=TITULAR),
        texto_tokenizado=f"Quiero reservar {uuid.uuid4().hex}",
        marcas=(),
        conversacion_id=conversacion_id,
    ))
    return {"respuesta": respuesta, "modelo": modelo, "obs": obs, "seguridad": seguridad, "conversacion_id": conversacion_id}


def _mensajes_tool(modelo: DobleClienteModelo, indice: int) -> list[Mapping[str, Any]]:
    assert len(modelo.llamadas) > indice, f"el modelo recibió {len(modelo.llamadas)} llamadas; se lee la {indice + 1}"
    return [m for m in modelo.llamadas[indice]["mensajes"] if m.get("role") == "tool"]


def _lo_que_vio_el_modelo(modelo: DobleClienteModelo) -> str:
    return "\n".join(str(m.get("content")) for llamada in modelo.llamadas for m in llamada["mensajes"])


def _tope() -> int:
    return int(cargar_config().get("tope_iteraciones", 6))


def test_a1_la_entrada_invalida_vuelve_al_modelo_y_el_turno_se_corrige() -> None:
    herramientas = _Herramientas(_entrada_invalida(), SALIDA_OK)
    t = _turno(herramientas, [_pide("call_1"), _pide("call_2"), _final()])
    assert t["respuesta"].degradada is False, "una entrada inválida no debe degradar el turno"
    assert len(herramientas.ejecuciones) == 2
    assert len(t["modelo"].llamadas) == 3
    tool = _mensajes_tool(t["modelo"], 1)
    assert len(tool) == 1
    assert tool[0]["id"] == "call_1" and tool[0]["name"] == HERRAMIENTA
    assert json.loads(tool[0]["content"])["error"] == "entrada_invalida"


def test_a2_el_error_dice_que_campo_corregir() -> None:
    t = _turno(_Herramientas(_entrada_invalida(), SALIDA_OK), [_pide("call_1"), _pide("call_2"), _final()])
    tool = _mensajes_tool(t["modelo"], 1)
    assert len(tool) == 1
    assert "'hasta'" in json.loads(tool[0]["content"]).get("mensaje", "")


def test_a3_el_mensaje_de_error_no_lleva_pii_al_modelo() -> None:
    t = _turno(_Herramientas(_entrada_invalida()), [_pide("call_1"), _final()])
    assert len(t["modelo"].llamadas) == 2
    tool = _mensajes_tool(t["modelo"], 1)
    assert len(tool) == 1
    contenido = json.loads(tool[0]["content"])
    assert TELEFONO not in tool[0]["content"]
    assert "'hasta'" in contenido.get("mensaje", "")
    # El teléfono del argumento solo existe en la llamada del modelo; el error no lo devuelve.
    assert TELEFONO not in json.dumps([m for m in t["modelo"].llamadas[1]["mensajes"] if m.get("role") == "tool"])


def test_a4_el_error_pasa_por_tokenizar_estructura_con_conversacion_y_titular() -> None:
    t = _turno(_Herramientas(_entrada_invalida()), [_pide("call_1"), _final()])
    llamadas = t["seguridad"].llamadas
    assert len(llamadas) == 1, f"tokenizar_estructura se llamó {len(llamadas)} veces"
    assert llamadas[0]["valor"] == {"error": "entrada_invalida", "mensaje": MENSAJE_ERROR}
    assert llamadas[0]["conversacion_id"] == t["conversacion_id"]
    assert llamadas[0]["titular_hash"] == TITULAR
    assert not llamadas[0]["campos_pii"] and not llamadas[0]["campos_exentos"]


def test_a5_si_nunca_corrige_se_degrada_en_el_tope_de_iteraciones() -> None:
    tope = _tope()
    herramientas = _Herramientas(_entrada_invalida())
    t = _turno(herramientas, [_pide(f"call_{i}") for i in range(tope + 2)])
    assert t["respuesta"].degradada is True
    assert len(t["obs"].eventos("limite_iteraciones")) == 1
    assert t["obs"].eventos("excepcion_herramienta") == []
    assert len(herramientas.ejecuciones) == tope
    assert len(t["modelo"].llamadas) == tope


@pytest.mark.parametrize(
    "error",
    [RuntimeError("PMS caído"), HerramientaNoAutorizada("rol sin permiso")],
    ids=["runtime_error", "no_autorizada"],
)
def test_a6_otros_errores_de_herramienta_siguen_degradando(error: Exception) -> None:
    herramientas = _Herramientas(error, SALIDA_OK)
    t = _turno(herramientas, [_pide("call_1"), _pide("call_2"), _final()])
    assert t["respuesta"].degradada is True
    assert len(herramientas.ejecuciones) == 1
    assert len(t["modelo"].llamadas) == 1


def test_a7_si_tokenizar_el_error_falla_se_degrada_y_el_mensaje_crudo_no_sale() -> None:
    t = _turno(_Herramientas(_entrada_invalida(), SALIDA_OK), [_pide("call_1"), _pide("call_2"), _final()],
               seguridad=_SeguridadQueFalla())
    assert t["respuesta"].degradada is True
    assert len(t["modelo"].llamadas) == 1
    assert TELEFONO not in json.dumps([m for m in t["modelo"].llamadas[0]["mensajes"] if m.get("role") == "tool"])
    assert TELEFONO not in t["respuesta"].texto


def test_a8_los_logs_del_reintento_no_llevan_el_mensaje_ni_los_valores() -> None:
    t = _turno(_Herramientas(_entrada_invalida(), SALIDA_OK), [_pide("call_1"), _pide("call_2"), _final()])
    for registro in t["obs"].logs:
        texto = json.dumps(registro, default=str, ensure_ascii=False)
        assert TELEFONO not in texto, f"el log {registro['evento']} lleva el teléfono"
        assert MENSAJE_ERROR not in texto, f"el log {registro['evento']} lleva el mensaje del error"
    invalidos = t["obs"].eventos("argumentos_invalidos")
    assert len(invalidos) == 1
    assert invalidos[0]["nivel"] == "WARNING"
    assert invalidos[0].get("herramienta") == HERRAMIENTA


def test_a9_las_demas_llamadas_del_mismo_turno_se_ejecutan_y_cada_una_recibe_su_resultado() -> None:
    herramientas = _Herramientas(_entrada_invalida(), SALIDA_OK)
    t = _turno(herramientas, [_pide("call_a", "call_b"), _final()])
    assert t["respuesta"].degradada is False
    assert len(herramientas.ejecuciones) == 2
    tool = _mensajes_tool(t["modelo"], 1)
    assert [m["id"] for m in tool] == ["call_a", "call_b"]
    assert json.loads(tool[0]["content"]).get("error") == "entrada_invalida"
    assert json.loads(tool[1]["content"]) == SALIDA_OK


def test_a10_el_log_de_la_falla_de_tokenizar_lleva_herramienta_y_tipo_sin_valores() -> None:
    t = _turno(_Herramientas(_entrada_invalida(), SALIDA_OK), [_pide("call_1"), _pide("call_2"), _final()],
               seguridad=_SeguridadQueFalla())
    fallas = [r for r in t["obs"].logs if r["nivel"] == "ERROR" and r["evento"] == "error_entrada_no_tokenizado"]
    assert len(fallas) == 1
    assert fallas[0].get("herramienta") == HERRAMIENTA
    assert fallas[0].get("tipo_error") == "RuntimeError"
    for registro in t["obs"].logs:
        texto = json.dumps(registro, default=str, ensure_ascii=False)
        assert TELEFONO not in texto, f"el log {registro['evento']} lleva el teléfono"
        assert "no se pudo tokenizar" not in texto, f"el log {registro['evento']} lleva el texto de la excepción"
