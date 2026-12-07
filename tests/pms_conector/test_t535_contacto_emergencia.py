# ¤pms-conector
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-535: el contacto de emergencia sale de la configuración y nunca es un número inventado.

Las pruebas usan el YAML real y la compuerta ``PMSConectorService`` con el proveedor ``plataforma`` (el adaptador real)
sobre una base en memoria con una reserva sembrada en ``glamping_imbabura``.
"""
from __future__ import annotations

import logging
import re
from datetime import date, timedelta
from pathlib import Path

import pytest

from features.pms_conector.persistencia_internal import inicializar_base_datos
from features.pms_conector.pms_conector_service import PMSConectorService, cargar_config

PROPIEDAD = "glamping_imbabura"
VARIABLE = "CONTACTO_EMERGENCIA_GLAMPING_IMBABURA"
CONTACTO = "+593987650535"
CODIGO = "R-T535-0001"
LOGGER = "features.pms_conector.plataforma"
AVISO = "PMS_CONTACTO_EMERGENCIA_NO_CONFIGURADO"
SALA = Path(__file__).resolve().parents[2] / "features" / "pms_conector"
MOVIL = re.compile(r"\+?5939\d{8}")


def _servicio_con_reserva(monkeypatch: pytest.MonkeyPatch) -> PMSConectorService:
    monkeypatch.setenv("PMS_PROVEEDOR", "plataforma")
    conexion = inicializar_base_datos()
    servicio = PMSConectorService(cargar_config(), conexion=conexion)
    unidad = conexion.execute(
        "SELECT unidad_id FROM pms.unidades WHERE propiedad_id = ? ORDER BY unidad_id", (PROPIEDAD,)
    ).fetchone()["unidad_id"]
    hoy = date.today()
    conexion.execute(
        """
        INSERT INTO pms.reservas_ref (
            codigo_reserva, propiedad_id, unidad_id, huesped_token, desde, hasta,
            huespedes, total, estado, expira_en, pms_ref, actualizada
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """,
        (CODIGO, PROPIEDAD, unidad, "huesped_t535", (hoy + timedelta(days=10)).isoformat(),
         (hoy + timedelta(days=12)).isoformat(), 2, "120.00", "confirmada", None, "pms_t535"),
    )
    conexion.commit()
    return servicio


def test_r1_por_configuracion(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(VARIABLE, CONTACTO)
    instrucciones = _servicio_con_reserva(monkeypatch).obtener_instrucciones_checkin(CODIGO)
    assert instrucciones.contacto_emergencia == CONTACTO


def test_r2_sin_valor_vacio(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    monkeypatch.delenv(VARIABLE, raising=False)
    caplog.set_level(logging.DEBUG)
    instrucciones = _servicio_con_reserva(monkeypatch).obtener_instrucciones_checkin(CODIGO)
    assert instrucciones.contacto_emergencia == "", f"contacto inventado: {instrucciones.contacto_emergencia!r}"

    avisos = [r for r in caplog.records if r.name == LOGGER and r.getMessage() == AVISO]
    assert len(avisos) == 1, f"avisos {AVISO}: {len(avisos)}"
    base = set(logging.LogRecord("x", logging.INFO, __file__, 1, "x", None, None).__dict__) | {"message", "asctime"}
    assert set(avisos[0].__dict__) - base == {"propiedad_id"}, sorted(set(avisos[0].__dict__) - base)
    assert avisos[0].__dict__["propiedad_id"] == PROPIEDAD
    assert avisos[0].levelno == logging.WARNING


def test_r3_sin_literal() -> None:
    for nombre in ("plataforma_internal.py", "fake_internal.py", "config_pms_conector.yaml"):
        texto = (SALA / nombre).read_text(encoding="utf-8")
        encontrados = [(texto.count("\n", 0, m.start()) + 1, m.group(0)) for m in MOVIL.finditer(texto)]
        assert encontrados == [], f"{nombre} contiene números de móvil: {encontrados}"
    configuracion = cargar_config()
    contactos = configuracion.get("contactos_emergencia")
    assert isinstance(contactos, dict) and PROPIEDAD in contactos, f"contactos_emergencia en el YAML: {contactos!r}"
    assert contactos[PROPIEDAD] == "${" + VARIABLE + ":-}", contactos[PROPIEDAD]
