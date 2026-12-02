# ¤crm-conector
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-456: modo explícito sin CRM (RF-CRM-02, RF-CRM-04, INV_VENTA_NO_SE_PIERDE)."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Callable, Mapping

from features.crm_conector.crm_conector_service import (
    Contacto,
    CRMConectorService,
    CRMNoDisponible,
    Oportunidad,
)

VENTA = {"venta_id": "venta_t456", "ticket": "T-1", "vendedor": "vend_t456", "monto": "100.00"}


# ¤crm-conector
class _Espia:
    """Adaptador HTTP que anota cada envío y falla las primeras ``fallos`` veces."""

    def __init__(self, fallos: int = 0) -> None:
        self.envios: list[Mapping[str, Any]] = []
        self.fallos = fallos

    def enviar_publicacion(self, payload: Mapping[str, Any]) -> tuple[int, str]:
        self.envios.append(dict(payload))
        if len(self.envios) <= self.fallos:
            raise RuntimeError("CRM caído")
        return 200, "recibido"


# ¤crm-conector
def _servicio(proveedor: str, conexion: sqlite3.Connection, espia: _Espia) -> CRMConectorService:
    try:
        return CRMConectorService({"proveedor": proveedor}, conexion_bd=conexion, adaptador_http=espia)
    except CRMNoDisponible as error:
        raise AssertionError(f"el proveedor {proveedor!r} no se admite: {error}") from error


# ¤crm-conector
def _sin_crm() -> tuple[CRMConectorService, sqlite3.Connection, _Espia]:
    conexion = sqlite3.connect(":memory:")
    espia = _Espia()
    return _servicio("ninguno", conexion, espia), conexion, espia


# ¤crm-conector
def _filas(conexion: sqlite3.Connection) -> list[tuple[Any, ...]]:
    return [
        tuple(fila)
        for fila in conexion.execute(
            "SELECT venta_id, evento, estado, intentos, ultima_respuesta, proximo_intento, creado_en "
            "FROM crm.publicaciones ORDER BY evento"
        )
    ]


# ¤crm-conector
def _estados(conexion: sqlite3.Connection) -> list[tuple[str, str, int]]:
    return [(fila[1], fila[2], fila[3]) for fila in _filas(conexion)]


# ¤crm-conector
def _envejecer(conexion: sqlite3.Connection, horas: int) -> None:
    antes = (datetime.now(timezone.utc) - timedelta(hours=horas)).isoformat()
    with conexion:
        conexion.execute("UPDATE crm.publicaciones SET creado_en = ?", (antes,))


# ¤crm-conector
def _exigir_no_disponible(accion: Callable[[], Any]) -> None:
    try:
        resultado = accion()
    except CRMNoDisponible:
        return
    except Exception as error:
        raise AssertionError(f"esperaba CRMNoDisponible y llegó {type(error).__name__}: {error}") from error
    raise AssertionError(f"devolvió un éxito simulado: {resultado!r}")


# ¤crm-conector
def test_r1_modo() -> None:
    servicio, _, _ = _sin_crm()
    assert servicio.conectado() is False
    con_fake = _servicio("fake", sqlite3.connect(":memory:"), _Espia())
    assert con_fake.conectado() is True


# ¤crm-conector
def test_r2_persiste() -> None:
    servicio, conexion, espia = _sin_crm()
    venta = servicio.publicar_venta(VENTA)
    anulacion = servicio.publicar_anulacion(VENTA)
    for publicacion in (venta, anulacion):
        assert (publicacion.estado, publicacion.intentos, publicacion.proximo_intento) == ("pendiente", 0, None)
    assert _estados(conexion) == [("venta_anulada", "pendiente", 0), ("venta_validada", "pendiente", 0)]
    assert espia.envios == []


# ¤crm-conector
def test_r3_cola() -> None:
    servicio, conexion, espia = _sin_crm()
    servicio.publicar_venta(VENTA)
    antes = _filas(conexion)
    for ahora in (None, datetime.now(timezone.utc) + timedelta(hours=30)):
        assert servicio.procesar_cola(ahora=ahora) == 0
        assert _filas(conexion) == antes
    assert espia.envios == []


# ¤crm-conector
def test_r4_contactos() -> None:
    servicio, _, espia = _sin_crm()
    contacto = Contacto(contacto_id="c_t456", nombre_token="nom_t456", telefono_token="tok_t456")
    oportunidad = Oportunidad(
        oportunidad_id="o_t456", contacto_id="c_t456", propiedad_id="p1", etapa="nueva", monto=Decimal("1")
    )
    _exigir_no_disponible(lambda: servicio.crear_contacto(contacto))
    _exigir_no_disponible(lambda: servicio.buscar_contacto(telefono_token="tok_t456"))
    _exigir_no_disponible(lambda: servicio.crear_oportunidad(oportunidad))
    _exigir_no_disponible(lambda: servicio.actualizar_oportunidad("o_t456", {"etapa": "ganada"}))
    assert espia.envios == []


# ¤crm-conector
def test_r5_recupera() -> None:
    servicio, conexion, _ = _sin_crm()
    servicio.publicar_venta(VENTA)
    _envejecer(conexion, 25)
    espia = _Espia()
    assert _servicio("fake", conexion, espia).procesar_cola() == 1
    assert [envio["venta_id"] for envio in espia.envios] == ["venta_t456"]
    assert _estados(conexion) == [("venta_validada", "ok", 1)]


# ¤crm-conector
def test_r5_ventana_desde_primer_intento() -> None:
    servicio, conexion, _ = _sin_crm()
    servicio.publicar_venta(VENTA)
    _envejecer(conexion, 25)
    espia = _Espia(fallos=1)
    conectado = _servicio("fake", conexion, espia)
    conectado.procesar_cola()
    assert _estados(conexion) == [("venta_validada", "pendiente", 1)]
    conectado.procesar_cola(ahora=datetime.now(timezone.utc) + timedelta(hours=1))
    assert _estados(conexion) == [("venta_validada", "ok", 2)]
    assert len(espia.envios) == 2


# ¤crm-conector
def test_r6_handoffs() -> None:
    servicio, _, _ = _sin_crm()
    handoff_id = servicio.solicitar_handoff("conv_t456", resumen="pide hablar con una persona")
    assert handoff_id in [h.handoff_id for h in servicio.listar_handoffs()]
    assert servicio.listar_zonas() is not None


# ¤crm-conector
def test_r7_manual() -> None:
    servicio, conexion, espia = _sin_crm()
    servicio.publicar_venta(VENTA)
    antes = _filas(conexion)
    publicacion = servicio.reintentar_publicacion("venta_t456")
    assert (publicacion.estado, publicacion.intentos) == ("pendiente", 0)
    assert _filas(conexion) == antes
    assert espia.envios == []
