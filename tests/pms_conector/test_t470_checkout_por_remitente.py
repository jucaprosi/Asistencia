# ¤pms-conector
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-470: la referencia local de la reserva guarda el remitente y publica su check-out (RF-PRIV-03)."""
from __future__ import annotations

import inspect
import re
import sqlite3
from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from features.pms_conector.fake_internal import FakePMS
from features.pms_conector.persistencia_internal import inicializar_base_datos
from features.pms_conector.pms_conector_service import (
    EstadoReserva,
    PMSConectorService,
    Reserva,
)

RAIZ = Path(__file__).resolve().parents[2]
MIGRACION = RAIZ / "docs" / "spec" / "migraciones" / "202612020001_pms_conector_remitente_reserva.sql"
HOY = date(2027, 3, 1)
EXPIRA_PASADO = "2000-01-01T00:00:00+00:00"
EXPIRA_FUTURO = "2999-01-01T00:00:00+00:00"
ESCRITURAS = {"crear_reserva_preliminar": True, "confirmar_reserva": True, "cancelar_reserva": True}
REMITENTE = "tok_remitente_a"
OTRO_REMITENTE = "tok_remitente_b"


# ¤pms-conector
def _servicio(proveedor: str = "fake", conector: Any = None) -> PMSConectorService:
    """Servicio sobre una base SQLite propia en memoria, sin depender de DATABASE_URL."""
    if conector is None and proveedor == "fake":
        conector = FakePMS(reloj=lambda: HOY)
    return PMSConectorService(
        config={"proveedor": proveedor, "escrituras_habilitadas": ESCRITURAS},
        conector=conector,
        conexion=inicializar_base_datos(sqlite3.connect(":memory:", check_same_thread=False)),
        reloj=lambda: HOY,
    )


# ¤pms-conector
def _crear(servicio: PMSConectorService, clave: str, desde: date, hasta: date, **extra: Any) -> Reserva:
    """Crea una preliminar; si pasa remitente exige primero que la compuerta lo admita."""
    if "remitente_token" in extra:
        parametros = inspect.signature(servicio.crear_reserva_preliminar).parameters
        assert "remitente_token" in parametros, "crear_reserva_preliminar no admite remitente_token"
        assert parametros["remitente_token"].default is None, "remitente_token debe ser opcional (None)"
    return servicio.crear_reserva_preliminar(
        propiedad_id="glamping_imbabura",
        unidad_id="domo_lago",
        desde=desde,
        hasta=hasta,
        huespedes=2,
        huesped_token="tok_huesped_t470",
        clave_idempotencia=clave,
        **extra,
    )


# ¤pms-conector
def _remitente_guardado(servicio: PMSConectorService, codigo: str) -> str | None:
    columnas = [f[1] for f in servicio.conexion.execute("PRAGMA pms.table_info(reservas_ref)").fetchall()]
    assert "remitente_token" in columnas, "pms.reservas_ref no tiene la columna remitente_token"
    fila = servicio.conexion.execute(
        "SELECT remitente_token FROM pms.reservas_ref WHERE codigo_reserva = ?", (codigo,)
    ).fetchone()
    assert fila is not None, f"la reserva {codigo} no está en la referencia local"
    return fila[0]


# ¤pms-conector
def _fijar_estado(servicio: PMSConectorService, codigo: str, estado: str, expira_en: str | None) -> None:
    servicio.conexion.execute(
        "UPDATE pms.reservas_ref SET estado = ?, expira_en = ? WHERE codigo_reserva = ?",
        (estado, expira_en, codigo),
    )
    servicio.conexion.commit()


# ¤pms-conector
def _checkout(servicio: PMSConectorService, remitente: str) -> date | None:
    consulta = getattr(servicio, "fecha_checkout_de", None)
    assert consulta is not None, "la compuerta del PMS no publica fecha_checkout_de"
    return consulta(remitente)


# ¤pms-conector
class _ConectorMismaReserva(FakePMS):
    """Devuelve siempre la misma reserva: fuerza que la referencia local entre por actualización."""

    def crear_reserva_preliminar(self, *args: Any, **kwargs: Any) -> Reserva:
        return Reserva(
            codigo="RES-2027-9001",
            propiedad_id="glamping_imbabura",
            unidad_id="domo_lago",
            huesped_token="tok_huesped_t470",
            desde=date(2027, 4, 1),
            hasta=date(2027, 4, 3),
            huespedes=2,
            estado=EstadoReserva.PRELIMINAR,
            total=Decimal("240.00"),
            expira_en=datetime(2999, 1, 1, tzinfo=timezone.utc),
            pms_ref="ref_9001",
        )


# ¤pms-conector
def test_r1_guarda() -> None:
    """A1: con remitente la fila lo contiene; sin él la columna queda vacía."""
    servicio = _servicio()
    con = _crear(servicio, "k-r1-con", date(2027, 4, 1), date(2027, 4, 3), remitente_token=REMITENTE)
    sin = _crear(servicio, "k-r1-sin", date(2027, 4, 5), date(2027, 4, 7))

    assert _remitente_guardado(servicio, con.codigo) == REMITENTE
    assert _remitente_guardado(servicio, sin.codigo) in (None, "")


# ¤pms-conector
def test_r2_conserva() -> None:
    """A2: confirmar, consultar, cancelar o actualizar con vacío no borran el remitente."""
    servicio = _servicio()
    reserva = _crear(servicio, "k-r2", date(2027, 4, 1), date(2027, 4, 3), remitente_token=REMITENTE)

    servicio.confirmar_reserva(reserva.codigo, "k-r2-confirmar")
    assert _remitente_guardado(servicio, reserva.codigo) == REMITENTE
    servicio.obtener_reserva(reserva.codigo)
    assert _remitente_guardado(servicio, reserva.codigo) == REMITENTE
    servicio.cancelar_reserva(reserva.codigo, "motivo de prueba", "k-r2-cancelar")
    assert _remitente_guardado(servicio, reserva.codigo) == REMITENTE

    repetido = _servicio(conector=_ConectorMismaReserva(reloj=lambda: HOY))
    primera = _crear(repetido, "k-r2-a", date(2027, 4, 1), date(2027, 4, 3), remitente_token=REMITENTE)
    for clave, extra in (("k-r2-b", {"remitente_token": ""}), ("k-r2-c", {"remitente_token": None}), ("k-r2-d", {})):
        _crear(repetido, clave, date(2027, 4, 1), date(2027, 4, 3), **extra)
        assert _remitente_guardado(repetido, primera.codigo) == REMITENTE, f"se borró con {extra}"


# ¤pms-conector
def test_r3_mayor() -> None:
    """A3: el check-out más tardío entre las propias; cuentan preliminar vigente, confirmada y completada."""
    servicio = _servicio()
    primera = _crear(servicio, "k-r3-1", date(2027, 4, 1), date(2027, 4, 3), remitente_token=REMITENTE)
    _crear(servicio, "k-r3-2", date(2027, 6, 1), date(2027, 6, 4), remitente_token=REMITENTE)
    tercera = _crear(servicio, "k-r3-3", date(2027, 5, 1), date(2027, 5, 3), remitente_token=REMITENTE)
    _crear(servicio, "k-r3-ajena", date(2027, 9, 1), date(2027, 9, 3), remitente_token=OTRO_REMITENTE)

    resultado = _checkout(servicio, REMITENTE)
    assert resultado == date(2027, 6, 4)
    assert type(resultado) is date
    assert _checkout(servicio, OTRO_REMITENTE) == date(2027, 9, 3)

    # Una completada y una preliminar sin vencimiento tampoco están excluidas por R3.
    _fijar_estado(servicio, primera.codigo, "preliminar", None)
    servicio.conexion.execute(
        "UPDATE pms.reservas_ref SET hasta = ? WHERE codigo_reserva = ?", ("2027-07-02", primera.codigo)
    )
    assert _checkout(servicio, REMITENTE) == date(2027, 7, 2)
    _fijar_estado(servicio, tercera.codigo, "completada", None)
    servicio.conexion.execute(
        "UPDATE pms.reservas_ref SET hasta = ? WHERE codigo_reserva = ?", ("2027-08-02", tercera.codigo)
    )
    assert _checkout(servicio, REMITENTE) == date(2027, 8, 2)


# ¤pms-conector
def test_r3_cancelada() -> None:
    """A4: una cancelada (o expirada) con fecha posterior no cuenta."""
    servicio = _servicio()
    vigente = _crear(servicio, "k-c-1", date(2027, 4, 1), date(2027, 4, 3), remitente_token=REMITENTE)
    cancelada = _crear(servicio, "k-c-2", date(2027, 6, 1), date(2027, 6, 3), remitente_token=REMITENTE)
    expirada = _crear(servicio, "k-c-3", date(2027, 7, 1), date(2027, 7, 3), remitente_token=REMITENTE)
    servicio.cancelar_reserva(cancelada.codigo, "motivo de prueba", "k-c-cancelar")
    _fijar_estado(servicio, expirada.codigo, "expirada", None)

    assert _checkout(servicio, REMITENTE) == vigente.hasta


# ¤pms-conector
def test_r4_sin_enlace() -> None:
    """A5: sin reservas enlazadas, todas excluidas o remitente vacío devuelve None."""
    servicio = _servicio()
    assert _checkout(servicio, REMITENTE) is None

    _crear(servicio, "k-r4-sin", date(2027, 4, 1), date(2027, 4, 3))
    _crear(servicio, "k-r4-vacio", date(2027, 5, 1), date(2027, 5, 3), remitente_token="")
    assert _checkout(servicio, "") is None
    assert _checkout(servicio, REMITENTE) is None

    excluida = _crear(servicio, "k-r4-exc", date(2027, 6, 1), date(2027, 6, 3), remitente_token=REMITENTE)
    _fijar_estado(servicio, excluida.codigo, "cancelada", None)
    assert _checkout(servicio, REMITENTE) is None


# ¤pms-conector
def test_r5_falla() -> None:
    """A6: si la base no responde, la excepción sube."""
    servicio = _servicio()
    _crear(servicio, "k-r5", date(2027, 4, 1), date(2027, 4, 3), remitente_token=REMITENTE)
    assert _checkout(servicio, REMITENTE) == date(2027, 4, 3)
    servicio.conexion.close()

    with pytest.raises(Exception):
        _checkout(servicio, REMITENTE)


# ¤pms-conector
def test_r6_esquema() -> None:
    """A7: la migración añade remitente_token a pms.reservas_ref, idempotente y admitiendo vacío."""
    assert MIGRACION.is_file(), f"falta la migración {MIGRACION.name}"
    sql = re.sub(r"--[^\n]*", "", MIGRACION.read_text(encoding="utf-8"))
    sentencias = [" ".join(s.split()).lower() for s in sql.split(";") if "remitente_token" in s.lower()]

    assert len(sentencias) == 1
    assert re.fullmatch(
        r"alter table pms\.reservas_ref add column if not exists remitente_token text( null)?", sentencias[0]
    ), sentencias[0]


# ¤pms-conector
def test_r1_plataforma() -> None:
    """A8: con proveedor plataforma el conector inserta antes la fila y el remitente queda igual."""
    servicio = _servicio("plataforma")
    assert servicio.proveedor() == "plataforma"
    reserva = _crear(servicio, "k-plat", date(2027, 4, 1), date(2027, 4, 3), remitente_token=REMITENTE)

    assert _remitente_guardado(servicio, reserva.codigo) == REMITENTE
    assert _checkout(servicio, REMITENTE) == date(2027, 4, 3)


# ¤pms-conector
def test_r3_preliminar_vencida() -> None:
    """A9: una preliminar vencida no cuenta; una confirmada cuenta aunque conserve un expira_en pasado."""
    servicio = _servicio()
    confirmada = _crear(servicio, "k-v-1", date(2027, 4, 1), date(2027, 4, 3), remitente_token=REMITENTE)
    vencida = _crear(servicio, "k-v-2", date(2027, 6, 1), date(2027, 6, 3), remitente_token=REMITENTE)
    _fijar_estado(servicio, confirmada.codigo, "confirmada", EXPIRA_PASADO)
    _fijar_estado(servicio, vencida.codigo, "preliminar", EXPIRA_PASADO)

    assert _checkout(servicio, REMITENTE) == confirmada.hasta

    _fijar_estado(servicio, vencida.codigo, "preliminar", EXPIRA_FUTURO)
    assert _checkout(servicio, REMITENTE) == vencida.hasta
