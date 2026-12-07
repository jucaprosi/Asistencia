# ¤agente-enrutador
# ¤seguridad-canal
# ¤¤machine-learning-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-407: la salida de cada herramienta se tokeniza antes de volver al modelo y `seguridad` es obligatoria.

Árbitro de RF-AG-04 (b), RF-SEC-05 e INV_PII_FUERA_DEL_MODELO para el bucle de herramientas. Lo que el
modelo recibió son los ``llamadas[i]["mensajes"]`` del ``DobleClienteModelo``: el mismo historial que
``ClienteModelo`` entrega a la compuerta ``inferencia``. Todos los valores son inventados.
"""
from __future__ import annotations

import importlib
import importlib.util
import inspect
import json
import re
import uuid
from typing import Any, Iterable, Mapping

import pytest

import features.agente.agente_service as modulo_agente
from features.agente.agente_service import AgenteService, cargar_config
from features.agente.bucle_herramientas_internal import BucleHerramientas
from features.agente.cliente_modelo_internal import DobleClienteModelo
from features.agente.tipos import (
    DefinicionHerramienta,
    LlamadaHerramienta,
    RespuestaModelo,
    ResultadoHerramienta,
)
from features.seguridad.seguridad_service import Identidad, MensajeLimpio, Rol, SeguridadService

NOMBRE_1 = "Rosa Elena Vera"
NOMBRE_2 = "Mario Pinto"
TELEFONO = "0991234567"
CEDULA = "1712345678"
CORREO = "reservas.prueba@example.com"
PATRON_DIEZ_DIGITOS = r"\d{10}"
TITULAR = "hash-titular-de-prueba"
TOKEN = re.compile(r"\[[A-Z_]+_\d+\]")


# ¤agente-enrutador
class DobleObservabilidad:
    def __init__(self) -> None:
        self.logs: list[dict[str, Any]] = []

    def iniciar_traza(self, mensaje_id: str | None, conversacion_id: str | None, canal: str) -> str:
        return "traza-t407"

    def cerrar_traza(self, traza_id: str, resultado: str) -> None:
        pass

    def log(self, nivel: str, evento: str, **campos: Any) -> None:
        self.logs.append({"nivel": nivel, "evento": evento, **campos})


# ¤agente-enrutador
class SeguridadEspia:
    """Delega en `SeguridadService({})` real y anota los argumentos de cada `tokenizar_estructura`."""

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
            "conversacion_id": conversacion_id,
            "titular_hash": titular_hash,
            "campos_pii": set(campos_pii or ()),
            "campos_exentos": dict(campos_exentos or {}),
        })
        return self._real.tokenizar_estructura(
            valor,
            conversacion_id,
            titular_hash=titular_hash,
            campos_pii=campos_pii,
            campos_exentos=campos_exentos,
        )


# ¤agente-enrutador
class SeguridadQueFalla(SeguridadEspia):
    """`tokenizar_estructura` lanza con un teléfono dentro del mensaje de la excepción."""

    def tokenizar_estructura(self, valor: Any, conversacion_id: str, **kwargs: Any) -> Any:
        self.llamadas.append({"conversacion_id": conversacion_id, **kwargs})
        raise RuntimeError(f"no se pudo tokenizar el contacto {TELEFONO}")


# ¤agente-enrutador
class DobleHerramientas:
    """Expone una definición con el esquema de salida del caso y devuelve la salida del caso."""

    def __init__(
        self,
        nombre: str,
        esquema_salida: Mapping[str, Any],
        resultado: ResultadoHerramienta,
        nombre_listado: str | None = None,
    ) -> None:
        self._nombre_listado = nombre_listado or nombre
        self._esquema_salida = esquema_salida
        self._resultado = resultado
        self.ejecuciones: list[str] = []

    def listar(self, rol: str, propiedad_id: str | None) -> tuple[DefinicionHerramienta, ...]:
        return (
            DefinicionHerramienta(
                nombre=self._nombre_listado,
                descripcion="Herramienta de prueba",
                esquema_entrada={"type": "object"},
                esquema_salida=self._esquema_salida,
            ),
        )

    def ejecutar(self, nombre: str, entrada: Any, identidad: Any, conversacion_id: str) -> ResultadoHerramienta:
        self.ejecuciones.append(nombre)
        return self._resultado


# ¤agente-enrutador
def _objeto(**propiedades: Any) -> dict[str, Any]:
    return {"type": "object", "properties": propiedades}


# ¤agente-enrutador
def _turno(
    salida: Mapping[str, Any],
    esquema_salida: Mapping[str, Any],
    *,
    seguridad: Any = None,
    error: str | None = None,
    nombre_listado: str | None = None,
    identidad: Any = "por_defecto",
) -> dict[str, Any]:
    """Arma un turno: el modelo pide la herramienta en su primera respuesta y contesta en la segunda."""
    nombre = "herramienta_de_prueba"
    seguridad = seguridad if seguridad is not None else SeguridadEspia()
    obs = DobleObservabilidad()
    herramientas = DobleHerramientas(
        nombre,
        esquema_salida,
        ResultadoHerramienta(nombre=nombre, salida=dict(salida), error=error),
        nombre_listado=nombre_listado,
    )
    modelo = DobleClienteModelo([
        RespuestaModelo(
            texto="Consulto el dato.",
            llamadas_herramientas=(LlamadaHerramienta(id="call_t407", nombre=nombre, argumentos={}),),
        ),
        RespuestaModelo(texto="Listo, ya tengo la información.", llamadas_herramientas=()),
    ])
    servicio = AgenteService(
        cargar_config(),
        seguridad=seguridad,
        herramientas=herramientas,
        observabilidad=obs,
        cliente_modelo=modelo,
    )
    if identidad == "por_defecto":
        identidad = Identidad(remitente_token="usr_t407", rol=Rol.HUESPED_POTENCIAL, numero_hash=TITULAR)
    conversacion_id = f"conv_t407_{uuid.uuid4().hex}"
    respuesta = servicio.atender(MensajeLimpio(
        identidad=identidad,
        texto_tokenizado=f"Consulta de prueba {uuid.uuid4().hex}",
        marcas=(),
        conversacion_id=conversacion_id,
    ))
    return {
        "respuesta": respuesta,
        "modelo": modelo,
        "seguridad": seguridad,
        "obs": obs,
        "herramientas": herramientas,
        "conversacion_id": conversacion_id,
        "nombre": nombre,
    }


# ¤agente-enrutador
def _lo_que_vio_el_modelo(modelo: DobleClienteModelo) -> str:
    """Texto legible de todos los mensajes que recibió el modelo, con el contenido `tool` decodificado."""
    partes: list[str] = []
    for llamada in modelo.llamadas:
        for m in llamada["mensajes"]:
            contenido = m.get("content")
            if m.get("role") == "tool":
                contenido = json.dumps(json.loads(contenido), ensure_ascii=False)
            partes.append(str(contenido))
    return "\n".join(partes)


# ¤agente-enrutador
def _contenido_tool(modelo: DobleClienteModelo) -> list[Any]:
    return [
        json.loads(m["content"])
        for llamada in modelo.llamadas
        for m in llamada["mensajes"]
        if m.get("role") == "tool"
    ]


# ¤agente-enrutador
def test_a1_campo_x_pii_llega_tokenizado() -> None:
    t = _turno({"asignado_a": NOMBRE_1}, _objeto(asignado_a={"type": "string", "x-pii": "nombre"}))
    assert len(t["modelo"].llamadas) == 2
    visto = _lo_que_vio_el_modelo(t["modelo"])
    assert NOMBRE_1 not in visto
    tool = _contenido_tool(t["modelo"])
    assert len(tool) == 1 and TOKEN.fullmatch(tool[0]["asignado_a"])


# ¤agente-enrutador
def test_a2_x_pii_en_un_mapa_anidado() -> None:
    esquema = _objeto(huesped=_objeto(apellidos={"type": "string", "x-pii": "nombre"}))
    t = _turno({"huesped": {"apellidos": NOMBRE_2}}, esquema)
    assert len(t["modelo"].llamadas) == 2
    assert NOMBRE_2 not in _lo_que_vio_el_modelo(t["modelo"])


# ¤agente-enrutador
def test_a3_x_pii_en_los_elementos_de_una_lista() -> None:
    esquema = _objeto(unidades={
        "type": "array",
        "items": _objeto(titular={"type": "string", "x-pii": "nombre"}),
    })
    t = _turno({"unidades": [{"titular": NOMBRE_1}, {"titular": NOMBRE_2}]}, esquema)
    assert len(t["modelo"].llamadas) == 2
    visto = _lo_que_vio_el_modelo(t["modelo"])
    assert NOMBRE_1 not in visto
    assert NOMBRE_2 not in visto


# ¤agente-enrutador
def test_a4_x_pii_exento_con_pattern_queda_intacto() -> None:
    esquema = _objeto(referencia={"type": "string", "x-pii-exento": True, "pattern": PATRON_DIEZ_DIGITOS})
    t = _turno({"referencia": CEDULA}, esquema)
    assert len(t["modelo"].llamadas) == 2
    assert _contenido_tool(t["modelo"]) == [{"referencia": CEDULA}]


# ¤agente-enrutador
def test_a5_sin_anotaciones_el_texto_libre_pasa_por_el_detector() -> None:
    t = _turno({"nota": f"Escribe a {CORREO} para confirmar"}, {"type": "object"})
    assert len(t["modelo"].llamadas) == 2
    visto = _lo_que_vio_el_modelo(t["modelo"])
    assert CORREO not in visto
    assert "para confirmar" in visto


# ¤agente-enrutador
def test_a6_la_llamada_a_seguridad_lleva_conversacion_titular_y_campos() -> None:
    esquema = _objeto(
        asignado_a={"type": "string", "x-pii": "nombre"},
        unidades={"type": "array", "items": _objeto(titular={"type": "string", "x-pii": "nombre"})},
        referencia={"type": "string", "x-pii-exento": True, "pattern": PATRON_DIEZ_DIGITOS},
    )
    salida = {"asignado_a": NOMBRE_1, "unidades": [{"titular": NOMBRE_2}], "referencia": CEDULA}
    t = _turno(salida, esquema)
    llamadas = t["seguridad"].llamadas
    assert len(llamadas) == 1
    assert llamadas[0]["conversacion_id"] == t["conversacion_id"]
    assert llamadas[0]["titular_hash"] == TITULAR
    assert llamadas[0]["campos_pii"] == {"asignado_a", "unidades[].titular"}
    assert llamadas[0]["campos_exentos"] == {"referencia": PATRON_DIEZ_DIGITOS}


# ¤agente-enrutador
@pytest.mark.parametrize(
    "identidad",
    [
        Identidad(remitente_token="usr_t407", rol=Rol.HUESPED_POTENCIAL),
        None,
    ],
    ids=["identidad_sin_numero_hash", "identidad_none"],
)
def test_r3_sin_numero_hash_el_titular_es_none(identidad: Any) -> None:
    """R3: `titular_hash` es `None` si la identidad no trae `numero_hash` (identidad `None` incluida)."""
    t = _turno({"asignado_a": NOMBRE_1}, _objeto(asignado_a={"type": "string", "x-pii": "nombre"}), identidad=identidad)
    llamadas = t["seguridad"].llamadas
    assert len(llamadas) == 1
    assert llamadas[0]["titular_hash"] is None
    assert NOMBRE_1 not in _lo_que_vio_el_modelo(t["modelo"])


# ¤agente-enrutador
def test_a7_si_tokenizar_falla_el_turno_se_degrada_y_el_modelo_no_ve_la_salida() -> None:
    seguridad = SeguridadQueFalla()
    t = _turno(
        {"asignado_a": NOMBRE_1},
        _objeto(asignado_a={"type": "string", "x-pii": "nombre"}),
        seguridad=seguridad,
    )
    assert t["respuesta"].degradada is True
    assert len(t["modelo"].llamadas) == 1
    assert NOMBRE_1 not in _lo_que_vio_el_modelo(t["modelo"])
    assert NOMBRE_1 not in t["respuesta"].texto
    assert len(seguridad.llamadas) == 1


# ¤agente-enrutador
def test_a8_el_fallo_de_tokenizar_no_filtra_valores_a_los_logs() -> None:
    t = _turno(
        {"asignado_a": NOMBRE_1},
        _objeto(asignado_a={"type": "string", "x-pii": "nombre"}),
        seguridad=SeguridadQueFalla(),
    )
    logs = t["obs"].logs
    for registro in logs:
        texto = json.dumps(registro, ensure_ascii=False, default=str)
        assert TELEFONO not in texto
        assert NOMBRE_1 not in texto
    fallos = [r for r in logs if r["evento"] == "salida_herramienta_no_tokenizada"]
    assert len(fallos) == 1
    assert fallos[0]["nivel"] == "ERROR"
    assert fallos[0]["herramienta"] == t["nombre"]
    assert fallos[0]["tipo_error"] == "RuntimeError"


# ¤agente-enrutador
def test_a9_un_error_de_herramienta_sigue_degradando_sin_anexar_nada() -> None:
    t = _turno(
        {"asignado_a": NOMBRE_1},
        _objeto(asignado_a={"type": "string", "x-pii": "nombre"}),
        error="servicio_no_disponible",
    )
    assert t["respuesta"].degradada is True
    assert len(t["modelo"].llamadas) == 1
    assert _contenido_tool(t["modelo"]) == []
    assert t["seguridad"].llamadas == []


# ¤agente-enrutador
def test_a10_la_seguridad_es_obligatoria_en_agente_y_en_bucle() -> None:
    for clase in (AgenteService, BucleHerramientas):
        parametros = inspect.signature(clase.__init__).parameters
        assert "seguridad" in parametros, clase.__name__
        assert parametros["seguridad"].kind is inspect.Parameter.KEYWORD_ONLY, clase.__name__
        assert parametros["seguridad"].default is inspect.Parameter.empty, clase.__name__
    with pytest.raises(TypeError):
        AgenteService(cargar_config())


# ¤agente-enrutador
def test_a11_el_doble_nulo_vive_en_las_pruebas_y_no_en_el_servicio() -> None:
    assert not hasattr(modulo_agente, "_DobleSeguridadNulo")
    assert importlib.util.find_spec("tests.agente.dobles") is not None
    dobles = importlib.import_module("tests.agente.dobles")
    assert hasattr(dobles, "DobleSeguridadNulo")
    doble = dobles.DobleSeguridadNulo()
    assert doble.tokenizar("texto", "conv") == "texto"
    assert doble.rehidratar("texto", "conv") == "texto"
    assert doble.filtrar_salida("texto", "conv") == "texto"
    estructura = {"a": [NOMBRE_1]}
    assert doble.tokenizar_estructura(estructura, "conv", titular_hash=None, campos_pii=("a[]",), campos_exentos={}) == estructura


# ¤agente-enrutador
def test_a13_una_herramienta_fuera_de_la_lista_se_tokeniza_sin_campos() -> None:
    t = _turno(
        {"nota": f"Contacto: {CORREO}"},
        _objeto(nota={"type": "string", "x-pii": "correo"}),
        nombre_listado="otra_herramienta",
    )
    llamadas = t["seguridad"].llamadas
    assert len(llamadas) == 1
    assert llamadas[0]["campos_pii"] == set()
    assert llamadas[0]["campos_exentos"] == {}
    assert CORREO not in _lo_que_vio_el_modelo(t["modelo"])


# ¤agente-enrutador
def test_a14_un_exento_sin_pattern_no_se_declara_exento() -> None:
    t = _turno({"referencia": CEDULA}, _objeto(referencia={"type": "string", "x-pii-exento": True}))
    llamadas = t["seguridad"].llamadas
    assert len(llamadas) == 1
    assert llamadas[0]["campos_exentos"] == {}
    assert CEDULA not in _lo_que_vio_el_modelo(t["modelo"])
