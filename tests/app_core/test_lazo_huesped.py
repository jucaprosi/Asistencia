# ¤pasillo-central
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-509 (docs/spec/tareas/T-509.md): el pasillo cierra el lazo del huésped.

R1 filtro, R2 y R3 aviso antes del modelo con falla cerrada, R4 mensaje limpio, R5 y R6 envío de la respuesta,
R7 orden en el canal, R8 enlace en el despliegue y R9 mensajes sin texto.
"""
from __future__ import annotations

import importlib
import importlib.util
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from features.agente.agente_service import AgenteService, cargar_config
from features.agente.cliente_modelo_internal import DobleClienteModelo
from features.agente.memoria_internal import MemoriaConversacion
from features.agente.tipos import Respuesta, RespuestaModelo
from features.canal_whatsapp.canal_whatsapp_service import (
    Boton,
    Canal,
    MensajeEntrante,
    OpcionLista,
    TipoContenido,
)
from features.seguridad.seguridad_service import Identidad, Rol, SeguridadService
from features.seguridad.seguridad_service import cargar_config as cargar_config_seguridad
from tests.agente.test_degradacion import DobleObservabilidad
from tests.agente.test_derivacion_persona import HerramientasEspia
from tests.agente.test_estado_asistente import InferenciaFalsa
from tests.app_core.test_contenedor import ENTORNO_PRUEBA

RAIZ = Path(__file__).resolve().parents[2]
ENLACE = "https://ejemplo.test/privacidad"
RESPUESTA_MODELO = "Con gusto te cuento sobre el domo."
SIN_TEXTO = (
    TipoContenido.IMAGEN,
    TipoContenido.UBICACION,
    TipoContenido.AUDIO,
    TipoContenido.DOCUMENTO,
    TipoContenido.DESCONOCIDO,
)


# ¤pasillo-central
class CanalEspia:
    """Registra en orden los envíos logrados; ``fallar`` elige qué intentos (desde 1) lanzan."""

    def __init__(self) -> None:
        self.intentos: list[Any] = []
        self.envios: list[Any] = []
        self.fallar: Any = lambda numero: False

    def enviar(self, mensaje: Any) -> None:
        self.intentos.append(mensaje)
        if self.fallar(len(self.intentos)):
            raise ConnectionError("Meta caído")
        self.envios.append(mensaje)

    def limpiar(self) -> None:
        self.intentos.clear()
        self.envios.clear()
        self.fallar = lambda numero: False

    def textos(self) -> list[str]:
        return [m.texto for m in self.envios]


# ¤pasillo-central
class Mundo:
    """Lazo con seguridad y agente reales; ``atender`` y ``derivar_a_persona`` quedan espiados."""

    def __init__(self, pais: str = "Estados Unidos") -> None:
        modulo = _modulo()
        config = dict(cargar_config_seguridad())
        config["aviso"] = {"enlace_privacidad": ENLACE}
        self.seguridad = SeguridadService(config, observabilidad=DobleObservabilidad())
        self._espaciar_el_filtro()
        self.canal = CanalEspia()
        self.inferencia = InferenciaFalsa()
        self.pais = pais
        original_estado = self.inferencia.estado

        def estado() -> Any:
            actual = original_estado()
            return type(actual)(
                disponible=actual.disponible, motivo=actual.motivo, region=actual.region,
                ubicacion=actual.ubicacion, pais=self.pais, con_tope_diario=actual.con_tope_diario,
            )

        self.inferencia.estado = estado
        self.modelo = DobleClienteModelo([RespuestaModelo(texto=RESPUESTA_MODELO) for _ in range(10)])
        self.herramientas = HerramientasEspia()
        self.agente = AgenteService(
            cargar_config(), seguridad=self.seguridad, herramientas=self.herramientas, conocimiento=None,
            canal=None, observabilidad=DobleObservabilidad(), memoria=MemoriaConversacion(),
            cliente_modelo=self.modelo, inferencia=self.inferencia,
        )
        self.atendidos: list[Any] = []
        self.respuestas: list[Any] = []
        self.derivados: list[str] = []
        self.textos_derivados: list[str] = []
        self.programadas: list[Respuesta] = []
        atender = self.agente.atender
        derivar = getattr(self.agente, "derivar_a_persona", None)
        assert derivar is not None, "T-421: falta AgenteService.derivar_a_persona"

        def atender_espiado(mensaje: Any) -> Any:
            self.atendidos.append(mensaje)
            respuesta = self.programadas.pop(0) if self.programadas else atender(mensaje)
            self.respuestas.append(respuesta)
            return respuesta

        def derivar_espiado(mensaje: Any, motivo: str) -> Any:
            self.derivados.append(motivo)
            respuesta = derivar(mensaje, motivo)
            self.textos_derivados.append(respuesta.texto)
            return respuesta

        self.agente.atender = atender_espiado
        self.agente.derivar_a_persona = derivar_espiado
        self.observabilidad = DobleObservabilidad()
        self.lazo = modulo.LazoHuesped(
            seguridad=self.seguridad, agente=self.agente, canal=self.canal,
            inferencia=self.inferencia, observabilidad=self.observabilidad,
        )
        self._contador = 0

    def _espaciar_el_filtro(self) -> None:
        """Cada mensaje llega 10 s después del anterior: el límite por segundo de la sala no es de esta ficha."""
        filtrar = self.seguridad.filtrar_entrada
        instante = [datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)]

        def filtrar_espaciado(*args: Any, **kwargs: Any) -> Any:
            instante[0] += timedelta(seconds=10)
            kwargs["instante"] = instante[0]
            return filtrar(*args, **kwargs)

        self.seguridad.filtrar_entrada = filtrar_espaciado

    def recibir(
        self, remitente: str, texto: str | None = "Hola, quisiera saber del domo",
        tipo: TipoContenido = TipoContenido.TEXTO,
    ) -> Any:
        self._contador += 1
        mensaje = MensajeEntrante(
            mensaje_id=f"wamid.{self._contador}", remitente=remitente, canal=Canal.HUESPEDES, tipo=tipo,
            texto=texto, medio_ref=None, ubicacion=None, recibido_en=datetime.now(timezone.utc),
        )
        return self.lazo(mensaje)

    def informado(self, remitente: str) -> None:
        """Deja al remitente con el aviso ya recibido y el canal y los espías en limpio."""
        self.canal.limpiar()
        self.atendidos.clear()
        self.recibir(remitente)
        assert len(self.canal.envios) == 2, "premisa: aviso y respuesta"
        self.canal.limpiar()
        self.atendidos.clear()
        self.derivados.clear()
        self.textos_derivados.clear()

    def bloquear(self, remitente: str) -> None:
        admin = Identidad(
            remitente_token="tok_admin", rol=Rol.ADMINISTRADOR, sujeto_id="00000000-0000-0000-0000-000000000001",
        )
        self.seguridad.bloquear_numero(admin, remitente, motivo="Spam reiterado")

    def errores(self) -> list[dict[str, Any]]:
        return [r for r in self.observabilidad.logs if r["nivel"] == "ERROR"]


# ¤pasillo-central
def _modulo() -> Any:
    nombre = "app_core.lazo_huesped"
    assert importlib.util.find_spec(nombre) is not None, "T-509: falta app_core/lazo_huesped.py"
    return importlib.import_module(nombre)


# ¤pasillo-central
def _numero(n: int) -> str:
    return f"+59399000{n:04d}"


# ¤pasillo-central
def _pedir() -> str:
    texto = getattr(_modulo(), "TEXTO_PEDIR_EXPLICACION", None)
    assert texto, "T-509: falta TEXTO_PEDIR_EXPLICACION"
    return texto


# ¤pasillo-central
def _es_aviso(texto: str) -> bool:
    return ENLACE in texto


# ¤pasillo-central
def test_r2_r7_aviso_y_luego_respuesta() -> None:
    mundo = Mundo()
    mundo.recibir(_numero(1))
    assert [m.destinatario for m in mundo.canal.envios] == [_numero(1), _numero(1)]
    aviso, respuesta = mundo.canal.textos()
    assert _es_aviso(aviso) and "Estados Unidos" in aviso
    assert respuesta == mundo.respuestas[0].texto and respuesta


# ¤pasillo-central
def test_r2_el_aviso_se_registra_y_no_se_repite() -> None:
    mundo = Mundo()
    mundo.informado(_numero(2))
    mundo.recibir(_numero(2), "¿Y el domo tiene agua caliente?")
    assert mundo.canal.textos() == [mundo.respuestas[-1].texto]


# ¤pasillo-central
def test_r3_sin_pais_falla_cerrado() -> None:
    mundo = Mundo(pais="")
    mundo.recibir(_numero(3))
    assert mundo.atendidos == []
    assert mundo.derivados == ["degradacion"]
    assert mundo.canal.textos() == mundo.textos_derivados
    mundo.canal.limpiar()
    segunda = mundo.recibir(_numero(3), "¿Hola?")
    assert (segunda.texto, segunda.degradada) == ("", True)
    assert mundo.modelo.llamadas == []


# ¤pasillo-central
def test_r3_envio_fallido_no_registra() -> None:
    mundo = Mundo()
    mundo.canal.fallar = lambda numero: numero == 1
    mundo.recibir(_numero(4))
    assert mundo.atendidos == []
    assert mundo.derivados == ["degradacion"]
    assert mundo.canal.textos() == mundo.textos_derivados
    mundo.canal.limpiar()
    mundo.recibir(_numero(4), "¿Hola?")
    assert mundo.canal.textos() and _es_aviso(mundo.canal.textos()[0])


# ¤pasillo-central
def test_r1_bloqueado_no_llega() -> None:
    mundo = Mundo()
    mundo.bloquear(_numero(5))
    mundo.recibir(_numero(5))
    assert mundo.canal.intentos == []
    assert mundo.atendidos == [] and mundo.derivados == []
    assert _numero(5) not in str(mundo.observabilidad.logs)


# ¤pasillo-central
def test_r4_conversacion_estable() -> None:
    mundo = Mundo()
    mundo.recibir(_numero(6))
    mundo.recibir(_numero(6), "¿Y el domo tiene agua caliente?")
    assert len(mundo.atendidos) == 2
    identificadores = [getattr(m, "conversacion_id", None) for m in mundo.atendidos]
    assert identificadores[0] and identificadores[0] == identificadores[1]
    assert all(getattr(m, "texto_tokenizado", None) for m in mundo.atendidos)


# ¤pasillo-central
def test_r5_silencio_no_envia() -> None:
    mundo = Mundo()
    mundo.informado(_numero(7))
    mundo.programadas.append(Respuesta(texto="", degradada=True))
    mundo.recibir(_numero(7))
    assert mundo.canal.intentos == []


# ¤pasillo-central
def test_r6_envio_fallido_deriva_a_una_persona() -> None:
    mundo = Mundo()
    mundo.informado(_numero(8))
    mundo.canal.fallar = lambda numero: numero == 1
    mundo.recibir(_numero(8))
    assert mundo.derivados == ["degradacion"]
    assert mundo.canal.textos() == mundo.textos_derivados
    assert mundo.errores()
    registro = str(mundo.observabilidad.logs)
    assert _numero(8) not in registro and RESPUESTA_MODELO not in registro


# ¤pasillo-central
def test_contenedor_registra_el_lazo() -> None:
    modulo = _modulo()
    from app_core.app_core_service import construir

    contenedor = construir(entorno=ENTORNO_PRUEBA)
    receptor = contenedor.canal.receptores()[Canal.HUESPEDES]
    assert isinstance(receptor, modulo.LazoHuesped)
    assert receptor != contenedor.agente.atender


# ¤pasillo-central
def test_r8_enlace_en_el_despliegue() -> None:
    ejemplo = (RAIZ / ".env.example").read_text(encoding="utf-8")
    assert re.search(r'(?m)^PRIVACIDAD_URL="?https://\S+', ejemplo), "T-509: falta PRIVACIDAD_URL en .env.example"
    manifiesto = (RAIZ / "infra" / "gcp" / "cloudrun.yaml").read_text(encoding="utf-8")
    _, separador, resto = manifiesto.partition("- name: PRIVACIDAD_URL")
    assert separador, "T-509: falta PRIVACIDAD_URL en cloudrun.yaml"
    lineas = resto.split("- name:")[0].splitlines()
    entrada = "\n".join(linea for linea in lineas if not linea.strip().startswith("#"))
    assert re.match(r'\s*value:\s*"\$\{PRIVACIDAD_URL:-\}"', entrada)
    assert "https://" not in entrada and "secretKeyRef" not in entrada


# ¤pasillo-central
def test_r5_lista_se_convierte() -> None:
    mundo = Mundo()
    mundo.informado(_numero(11))
    pares = (("glamping", "Glamping"), ("departamento_centro", "Departamento"))
    mundo.programadas.append(Respuesta(texto="¿Cuál propiedad?", lista=pares))
    mundo.recibir(_numero(11))
    assert len(mundo.canal.envios) == 1
    lista = mundo.canal.envios[0].lista
    assert all(isinstance(opcion, OpcionLista) for opcion in lista)
    assert tuple((o.id, o.titulo) for o in lista) == pares


# ¤pasillo-central
def test_r6_un_solo_intento() -> None:
    mundo = Mundo()
    mundo.informado(_numero(12))
    mundo.canal.fallar = lambda numero: numero <= 10
    mundo.recibir(_numero(12))
    assert mundo.derivados == ["degradacion"]
    assert len(mundo.canal.intentos) == 2
    assert len(mundo.errores()) >= 2


# ¤pasillo-central
def test_r9_sin_texto_pide_explicacion_sin_modelo() -> None:
    mundo = Mundo()
    pedir = _pedir()
    for indice, tipo in enumerate(SIN_TEXTO):
        for variante, texto in enumerate((None, "")):
            remitente = _numero(1300 + indice * 10 + variante)
            mundo.informado(remitente)
            mundo.recibir(remitente, texto, tipo)
            assert mundo.atendidos == [], (tipo, texto)
            assert mundo.canal.textos() == [pedir], (tipo, texto)
            mundo.canal.limpiar()


# ¤pasillo-central
def test_r9_el_filtro_y_el_aviso_van_primero() -> None:
    mundo = Mundo()
    pedir = _pedir()
    mundo.recibir(_numero(14), None, TipoContenido.IMAGEN)
    assert len(mundo.canal.envios) == 2
    assert _es_aviso(mundo.canal.textos()[0]) and mundo.canal.textos()[1] == pedir
    mundo.canal.limpiar()
    mundo.bloquear(_numero(1401))
    mundo.recibir(_numero(1401), None, TipoContenido.IMAGEN)
    assert mundo.canal.intentos == []


# ¤pasillo-central
def test_r9_texto_purificado() -> None:
    texto = _pedir()
    prohibidos = ("por escrito", "solo puedo", "persona", "http", "¤", "¦")
    assert not any(marca in texto.lower() for marca in prohibidos)
    assert texto.count("?") <= 1 and len(texto) <= 160


# ¤pasillo-central
def test_r9_el_segundo_seguido_deriva() -> None:
    mundo = Mundo()
    pedir = _pedir()
    mundo.informado(_numero(16))
    mundo.recibir(_numero(16), None, TipoContenido.IMAGEN)
    assert mundo.canal.textos() == [pedir] and mundo.derivados == []
    mundo.canal.limpiar()
    mundo.recibir(_numero(16), None, TipoContenido.AUDIO)
    assert mundo.derivados == ["fuera_alcance"]
    assert mundo.canal.textos() == mundo.textos_derivados
    assert pedir not in mundo.canal.textos() and mundo.atendidos == []


# ¤pasillo-central
def test_r9_un_texto_reinicia_la_cuenta() -> None:
    mundo = Mundo()
    pedir = _pedir()
    mundo.informado(_numero(17))
    mundo.recibir(_numero(17), None, TipoContenido.IMAGEN)
    mundo.recibir(_numero(17), "Es sobre el domo")
    mundo.canal.limpiar()
    mundo.recibir(_numero(17), None, TipoContenido.IMAGEN)
    assert mundo.canal.textos() == [pedir]
    assert mundo.derivados == []


# ¤pasillo-central
def test_r5_botones_y_filas_se_convierten_y_se_recortan() -> None:
    mundo = Mundo()
    mundo.informado(_numero(18))
    botones = tuple((f"b{i}", f"Botón {i}") for i in range(4))
    filas = tuple((f"f{i}", f"Fila {i}") for i in range(11))
    mundo.programadas += [Respuesta(texto="Elige", botones=botones), Respuesta(texto="Elige", lista=filas)]
    mundo.recibir(_numero(18))
    mundo.recibir(_numero(18), "Otra vez")
    assert len(mundo.canal.envios) == 2
    primero, segundo = mundo.canal.envios
    assert all(isinstance(b, Boton) for b in primero.botones)
    assert tuple((b.id, b.titulo) for b in primero.botones) == botones[:3]
    assert all(isinstance(o, OpcionLista) for o in segundo.lista)
    assert tuple((o.id, o.titulo) for o in segundo.lista) == filas[:10]


# ¤pasillo-central
def test_r9_con_texto_sigue_el_camino_normal() -> None:
    mundo = Mundo()
    pedir = _pedir()
    casos = (
        (1901, "¿cuánto cuesta esta cabaña?", TipoContenido.IMAGEN),
        (1902, "\n¿Tienen domo para dos?", TipoContenido.IMAGEN),
    )
    for numero, texto, tipo in casos:
        mundo.informado(_numero(numero))
        mundo.recibir(_numero(numero), texto, tipo)
        assert len(mundo.atendidos) == 1, texto
        assert texto.strip() in mundo.atendidos[0].texto_tokenizado
        assert pedir not in mundo.canal.textos()
    mundo.informado(_numero(1903))
    mundo.recibir(_numero(1903), "   ", TipoContenido.IMAGEN)
    assert mundo.canal.textos() == [pedir] and mundo.atendidos == []


# ¤pasillo-central
def test_r2_registro_fallido_no_deja_sin_respuesta() -> None:
    mundo = Mundo()
    assert getattr(mundo.seguridad, "registrar_aviso_enviado", None), "T-422: falta registrar_aviso_enviado"

    def falla(*args: Any, **kwargs: Any) -> None:
        raise RuntimeError("la base no responde")

    mundo.seguridad.registrar_aviso_enviado = falla
    mundo.recibir(_numero(20))
    assert len(mundo.canal.envios) == 2
    assert _es_aviso(mundo.canal.textos()[0]) and mundo.canal.textos()[1] == mundo.respuestas[0].texto
    assert mundo.errores()
    assert _numero(20) not in str(mundo.observabilidad.logs)
    mundo.canal.limpiar()
    mundo.recibir(_numero(20), "¿Sigues ahí?")
    assert _es_aviso(mundo.canal.textos()[0])


# ¤pasillo-central
def test_r3_fallo_persistente_no_repite() -> None:
    mundo = Mundo(pais="")
    for texto in ("Hola", "¿Hola?", "¿Siguen ahí?"):
        mundo.recibir(_numero(21), texto)
    assert [nombre for nombre, _ in mundo.herramientas.llamadas] == ["solicitar_humano"]
    assert len(mundo.canal.envios) == 1 and mundo.canal.textos()[0]
    assert mundo.atendidos == []
