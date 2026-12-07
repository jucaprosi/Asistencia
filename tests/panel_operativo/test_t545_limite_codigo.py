# ¤panel-operativo
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-545: límite de frecuencia de ``/sesion/codigo`` por IP y por correo, y purga de códigos vencidos.

Las interfaces nuevas (``ip=``, ``reloj_sesiones=``, ``purgar_codigos``, ``proxies_confiables``, la tabla
``solicitudes_codigo``) se piden a través de ayudantes que convierten su ausencia en ``AssertionError``, para que el rojo
caiga por aserción y no por ``TypeError`` u ``OperationalError``. Los textos se comparan con los de la spec, no con
las constantes del módulo.
"""
from __future__ import annotations

import copy
import hashlib
import hmac
import logging
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

import pytest
from fastapi.testclient import TestClient

from features.canal_whatsapp.canal_whatsapp_service import ApiMetaNoDisponible
from features.panel_operativo.bff_internal import crear_app_panel
from features.panel_operativo.panel_operativo_service import PanelOperativoService, cargar_config
from features.panel_operativo.persistencia_internal import PersistenciaPanel
from features.panel_operativo.sesiones_internal import GestorSesiones
from tests.panel_operativo.dobles import (
    DobleAgenteService,
    DobleCanalWhatsappService,
    DobleObservabilidadService,
    DoblePMSConectorService,
    DobleSeguridadService,
)

RAIZ = Path(__file__).resolve().parents[2]
MIGRACION = RAIZ / "docs" / "spec" / "migraciones" / "202612070002_panel_operativo_solicitudes_codigo.sql"
SECRETO = "secreto-de-prueba-t545"
T0 = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)

CON_CUENTA = "gestor_a@glamping.ec"
SIN_CUENTA = "nadie.t545@glamping.ec"
INACTIVA = "inactivo@glamping.ec"
ROL_NO_PERMITIDO = "vendedor.t545@glamping.ec"


def _texto_429(minutos: int) -> str:
    unidad = "minuto" if minutos == 1 else "minutos"
    return f"Se pidieron demasiados códigos. Espera {minutos} {unidad} y vuelve a intentarlo."


# --- dobles ---------------------------------------------------------------------------------------------------------


class _Seguridad(DobleSeguridadService):
    """El doble del panel, con una cuenta de rol no permitido y la cuenta de cada búsqueda por correo."""

    def __init__(self) -> None:
        super().__init__()
        self.usuarios[ROL_NO_PERMITIDO] = {
            "usuario_id": "usr_vendedor_t545",
            "correo": ROL_NO_PERMITIDO,
            "rol": "vendedor",
            "zonas": (),
            "telefono": "+593000000002",
            "activo": True,
        }
        self.busquedas: list[str] = []

    def obtener_usuario_por_correo(self, correo: str) -> dict[str, Any] | None:
        self.busquedas.append(correo)
        return super().obtener_usuario_por_correo(correo)


class _Canal(DobleCanalWhatsappService):
    """Canal que registra; ``disponible`` es lo que responde ``envio_disponible``."""

    def __init__(self, *, disponible: bool = True) -> None:
        super().__init__()
        self.disponible = disponible

    def envio_disponible(self) -> bool:
        return self.disponible

    def enviar_plantilla(self, destinatario: str, plantilla: Any) -> Any:
        if not self.disponible:
            raise ApiMetaNoDisponible("prueba T-545")
        return super().enviar_plantilla(destinatario, plantilla)


class _Reloj:
    """Reloj de minutos que la prueba adelanta a mano."""

    def __init__(self, inicio: datetime = T0) -> None:
        self.ahora = inicio

    def __call__(self) -> datetime:
        return self.ahora

    def adelantar(self, **delta: float) -> None:
        self.ahora = self.ahora + timedelta(**delta)


# --- ayudantes ------------------------------------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _entorno_limpio(monkeypatch: pytest.MonkeyPatch) -> None:
    for variable in ("DATABASE_URL", "PANEL_PROXIES_CONFIABLES", "PANEL_SESSION_SECRET"):
        monkeypatch.delenv(variable, raising=False)


def _config(limites: dict[str, Any] | None = None) -> dict[str, Any]:
    config = copy.deepcopy(dict(cargar_config()))
    config["sesion"] = {**dict(config.get("sesion") or {}), "secreto": SECRETO}
    if limites is not None:
        acceso = dict(config.get("acceso") or {})
        acceso["limites"] = {**dict(acceso.get("limites") or {}), **limites}
        config["acceso"] = acceso
    return config


def _servicio(
    *,
    canal: Any = None,
    reloj: Callable[[], datetime] | None = None,
    limites: dict[str, Any] | None = None,
    config: dict[str, Any] | None = None,
) -> tuple[PanelOperativoService, _Seguridad, Any, DobleObservabilidadService]:
    seguridad = _Seguridad()
    canal = canal if canal is not None else _Canal()
    observabilidad = DobleObservabilidadService()
    try:
        servicio = PanelOperativoService(
            config if config is not None else _config(limites),
            seguridad=seguridad,
            agente=DobleAgenteService(),
            canal=canal,
            pms=DoblePMSConectorService(),
            observabilidad=observabilidad,
            reloj_sesiones=reloj or _Reloj(),
        )
    except TypeError as exc:
        raise AssertionError(f"PanelOperativoService no acepta reloj_sesiones= (R7): {exc}") from exc
    return servicio, seguridad, canal, observabilidad


def _pedir(servicio: PanelOperativoService, correo: str, ip: str | None = None) -> tuple[Any, BaseException | None]:
    """Pide el código por la compuerta con ``ip=``; devuelve (respuesta, error)."""
    try:
        return servicio.solicitar_codigo(correo, ip=ip), None
    except TypeError as exc:
        if "ip" in str(exc):
            raise AssertionError(f"solicitar_codigo no acepta ip= (R7): {exc}") from exc
        return None, exc
    except Exception as exc:  # noqa: BLE001 - el caso afirma el código
        return None, exc


def _error(exc: BaseException | None) -> tuple[Any, Any]:
    return getattr(exc, "codigo", None), getattr(exc, "mensaje_usuario", None)


def _filas(servicio: PanelOperativoService, tabla: str, columnas: str = "*") -> list[tuple[Any, ...]]:
    try:
        cursor = servicio._persistencia._con.execute(f"SELECT {columnas} FROM {tabla}")
    except Exception as exc:  # noqa: BLE001 - la tabla que falta es un rojo de R8
        raise AssertionError(f"no se puede leer {tabla}: {type(exc).__name__}: {exc}") from exc
    return [tuple(fila) for fila in cursor.fetchall()]


def _hmac(texto: str) -> str:
    return hmac.new(SECRETO.encode("utf-8"), texto.encode("utf-8"), hashlib.sha256).hexdigest()


def _cliente(servicio: PanelOperativoService) -> TestClient:
    return TestClient(crear_app_panel(servicio), raise_server_exceptions=False)


def _post(cliente: TestClient, correo: str, xff: str | None = None) -> Any:
    cabeceras = {"X-Forwarded-For": xff} if xff is not None else {}
    return cliente.post("/panel/api/sesion/codigo", json={"correo": correo}, headers=cabeceras)


# --- R1 y R2: límites -----------------------------------------------------------------------------------------------


def test_r1_por_correo() -> None:
    servicio, _, canal, _ = _servicio()
    for i in range(3):
        _, error = _pedir(servicio, CON_CUENTA, ip=f"10.0.1.{i}")
        assert error is None, f"solicitud {i + 1} rechazada: {_error(error)}"
    _, error = _pedir(servicio, CON_CUENTA, ip="10.0.1.9")
    assert _error(error) == ("demasiadas_solicitudes", _texto_429(15)), _error(error)
    assert len(canal.plantillas_enviadas) == 3, f"plantillas enviadas: {len(canal.plantillas_enviadas)}"


def test_r2_igual_para_todos() -> None:
    errores = {}
    for correo in (CON_CUENTA, SIN_CUENTA, INACTIVA, ROL_NO_PERMITIDO):
        servicio, seguridad, _, _ = _servicio()
        for i in range(3):
            _, error = _pedir(servicio, correo, ip=f"10.0.2.{i}")
            assert error is None, f"{correo}: solicitud {i + 1} rechazada: {_error(error)}"
        busquedas_antes = len(seguridad.busquedas)
        _, error = _pedir(servicio, correo, ip="10.0.2.9")
        errores[correo] = _error(error)
        assert len(seguridad.busquedas) == busquedas_antes, f"{correo}: la rechazada consultó la cuenta"
    assert set(errores.values()) == {("demasiadas_solicitudes", _texto_429(15))}, errores


def test_r1_por_ip() -> None:
    servicio, _, _, _ = _servicio()
    for i in range(10):
        _, error = _pedir(servicio, f"ip{i}.t545@glamping.ec", ip="10.0.3.1")
        assert error is None, f"solicitud {i + 1} rechazada: {_error(error)}"
    _, error = _pedir(servicio, "ip10.t545@glamping.ec", ip="10.0.3.1")
    assert _error(error) == ("demasiadas_solicitudes", _texto_429(15)), _error(error)
    _, error = _pedir(servicio, "ip11.t545@glamping.ec", ip="10.0.3.2")
    assert error is None, f"desde otra IP se rechazó: {_error(error)}"


def test_r1_ventana() -> None:
    reloj = _Reloj()
    servicio, _, _, _ = _servicio(reloj=reloj)
    # La purga borra las solicitudes de fuera de la ventana; sin ella se ve que el recuento mira solo la ventana (m4).
    servicio._persistencia.purgar_codigos = lambda *args, **kwargs: 0  # type: ignore[attr-defined]
    for i in range(3):
        _pedir(servicio, CON_CUENTA, ip=f"10.0.4.{i}")
    _, error = _pedir(servicio, CON_CUENTA, ip="10.0.4.8")
    assert _error(error)[0] == "demasiadas_solicitudes", _error(error)
    reloj.adelantar(minutes=16)
    _, error = _pedir(servicio, CON_CUENTA, ip="10.0.4.9")
    assert error is None, f"pasada la ventana sigue rechazada: {_error(error)}"


def test_r2_rechazada_no_registra() -> None:
    servicio, _, _, _ = _servicio()
    for i in range(3):
        _pedir(servicio, SIN_CUENTA, ip=f"10.0.5.{i}")
    solicitudes = len(_filas(servicio, "solicitudes_codigo"))
    codigos = len(_filas(servicio, "codigos_acceso"))
    assert solicitudes == 6, f"tres atendidas con IP dejan seis filas: {solicitudes}"
    for i in range(3):
        _, error = _pedir(servicio, SIN_CUENTA, ip=f"10.0.5.{10 + i}")
        assert _error(error)[0] == "demasiadas_solicitudes", _error(error)
    assert len(_filas(servicio, "solicitudes_codigo")) == solicitudes, "las rechazadas se registraron"
    assert len(_filas(servicio, "codigos_acceso")) == codigos, "las rechazadas crearon códigos"


# --- R3 y R4: BFF ---------------------------------------------------------------------------------------------------


def test_r3_r4_bff() -> None:
    servicio, _, _, _ = _servicio()
    cliente = _cliente(servicio)
    for i in range(10):
        respuesta = _post(cliente, f"bff{i}.t545@glamping.ec", xff=f"9.9.9.{i}, 2.2.2.2")
        assert respuesta.status_code == 200, (i, respuesta.status_code, respuesta.text)
    respuesta = _post(cliente, "bff10.t545@glamping.ec", xff="7.7.7.7, 2.2.2.2")
    assert respuesta.status_code == 429, f"variar solo la primera entrada esquiva el límite: {respuesta.status_code}"
    assert respuesta.headers.get("retry-after") == "900", respuesta.headers.get("retry-after")
    assert "no-store" in respuesta.headers.get("cache-control", ""), respuesta.headers.get("cache-control")
    assert respuesta.json() == {"mensaje_usuario": _texto_429(15)}, respuesta.json()
    respuesta = _post(cliente, "bff11.t545@glamping.ec", xff="9.9.9.9, 3.3.3.3")
    assert respuesta.status_code == 200, f"con otra IP del proxy se rechazó: {respuesta.status_code}"


# --- R6: purga ------------------------------------------------------------------------------------------------------


def test_r6_purga() -> None:
    reloj = _Reloj()
    servicio, _, _, _ = _servicio(reloj=reloj)
    persistencia = servicio._persistencia
    assert callable(getattr(persistencia, "purgar_codigos", None)), "PersistenciaPanel no tiene purgar_codigos (R6)"
    _pedir(servicio, CON_CUENTA, ip="10.0.6.1")
    persistencia.guardar_codigo("vigente-t545", "usr_vigente", "h", T0 + timedelta(hours=1))
    vencidos = {fila[0] for fila in _filas(servicio, "codigos_acceso", "codigo_id")} - {"vigente-t545"}
    assert len(vencidos) == 1 and len(_filas(servicio, "solicitudes_codigo")) == 2

    reloj.adelantar(minutes=16)
    _pedir(servicio, SIN_CUENTA, ip="10.0.6.2")
    codigos = {fila[0] for fila in _filas(servicio, "codigos_acceso", "codigo_id")}
    assert not (vencidos & codigos), "el código vencido sigue"
    assert "vigente-t545" in codigos, "la purga borró un código vigente"
    assert len(_filas(servicio, "solicitudes_codigo")) == 2, "las solicitudes antiguas siguen"

    llamadas: list[tuple[Any, ...]] = []
    original = persistencia.purgar_codigos

    def espia(*args: Any, **kwargs: Any) -> int:
        llamadas.append(args)
        return original(*args, **kwargs)

    persistencia.purgar_codigos = espia  # type: ignore[method-assign]
    reloj.adelantar(minutes=5)
    _pedir(servicio, "uno.t545@glamping.ec", ip="10.0.6.3")
    reloj.adelantar(seconds=20)
    _pedir(servicio, "dos.t545@glamping.ec", ip="10.0.6.4")
    assert len(llamadas) == 1, f"en el mismo minuto se purgó {len(llamadas)} veces"
    reloj.adelantar(seconds=61)
    _pedir(servicio, "tres.t545@glamping.ec", ip="10.0.6.5")
    assert len(llamadas) == 2, f"un minuto después no se volvió a purgar: {len(llamadas)}"


def test_r6_purga_fallida() -> None:
    servicio, _, _, observabilidad = _servicio()

    def falla(*args: Any, **kwargs: Any) -> int:
        raise RuntimeError(f"fallo de purga {CON_CUENTA}")

    servicio._persistencia.purgar_codigos = falla  # type: ignore[attr-defined]
    respuesta, error = _pedir(servicio, CON_CUENTA, ip="10.0.7.1")
    assert error is None and respuesta and respuesta.get("ok"), f"la purga fallida impidió pedir: {_error(error)}"
    eventos = [log for log in observabilidad.logs if log.get("evento") == "PURGA_CODIGOS_FALLIDA"]
    assert len(eventos) == 1, f"registros PURGA_CODIGOS_FALLIDA: {len(eventos)}"
    assert eventos[0] == {"nivel": "WARN", "evento": "PURGA_CODIGOS_FALLIDA", "error_clase": "RuntimeError"}, eventos


# --- R5: registro ---------------------------------------------------------------------------------------------------


def test_r5_solo_hmac(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    correo, ip = "Hmac.T545@Glamping.ec", "10.0.8.77"
    servicio, seguridad, _, observabilidad = _servicio()
    _, error = _pedir(servicio, correo, ip=ip)
    assert error is None, _error(error)
    filas = _filas(servicio, "solicitudes_codigo", "tipo, clave_hash")
    assert sorted(filas) == sorted([("correo", _hmac(correo.lower())), ("ip", _hmac(ip))]), filas
    prohibidos = (correo, correo.lower(), ip)
    vistos = [repr(_filas(servicio, "solicitudes_codigo")), repr(observabilidad.logs), repr(seguridad.audit_log)]
    vistos += [registro.getMessage() + repr(registro.__dict__) for registro in caplog.records]
    fugas = [p for p in prohibidos if any(p in texto for texto in vistos)]
    assert not fugas, f"el correo o la IP aparecen en claro: {fugas}"


def test_r5_solo_cuentan_las_atendidas() -> None:
    canal = _Canal(disponible=False)
    servicio, _, _, _ = _servicio(canal=canal)
    cliente = _cliente(servicio)
    estados = [_post(cliente, CON_CUENTA).status_code for _ in range(10)]
    assert estados == [503] * 10, estados
    assert _filas(servicio, "solicitudes_codigo") == [], "las 503 consumieron cupo"
    canal.disponible = True
    assert _post(cliente, CON_CUENTA).status_code == 200, "al volver WhatsApp la primera no pasa"

    servicio, _, _, _ = _servicio()
    cliente = _cliente(servicio)
    estados = [_post(cliente, "sin-arroba.t545").status_code for _ in range(10)]
    assert estados == [400] * 10, estados
    assert _filas(servicio, "solicitudes_codigo") == [], "las 400 consumieron cupo"
    assert _post(cliente, CON_CUENTA).status_code == 200


# --- R3: texto y ventana configurada --------------------------------------------------------------------------------


def test_r3_texto_sigue_la_ventana() -> None:
    reloj = _Reloj()
    servicio, _, _, _ = _servicio(reloj=reloj, limites={"ventana_min": 30})
    cliente = _cliente(servicio)
    for i in range(3):
        assert _post(cliente, CON_CUENTA, xff=f"10.0.9.{i}").status_code == 200
    respuesta = _post(cliente, CON_CUENTA, xff="10.0.9.8")
    assert respuesta.status_code == 429, respuesta.status_code
    assert respuesta.json() == {"mensaje_usuario": _texto_429(30)}, respuesta.json()
    assert respuesta.headers.get("retry-after") == "1800", respuesta.headers.get("retry-after")
    reloj.adelantar(minutes=16)
    assert _post(cliente, CON_CUENTA, xff="10.0.9.9").status_code == 429, "la ventana de 30 min acabó a los 16"
    reloj.adelantar(minutes=15)
    assert _post(cliente, CON_CUENTA, xff="10.0.9.10").status_code == 200, "pasados 31 min sigue rechazada"


def test_r3_singular_y_ventana_entera() -> None:
    servicio, _, _, _ = _servicio(limites={"ventana_min": 1})
    cliente = _cliente(servicio)
    for i in range(3):
        _post(cliente, CON_CUENTA, xff=f"10.0.10.{i}")
    respuesta = _post(cliente, CON_CUENTA, xff="10.0.10.9")
    assert respuesta.status_code == 429, respuesta.status_code
    assert respuesta.json() == {"mensaje_usuario": "Se pidieron demasiados códigos. Espera 1 minuto y vuelve a intentarlo."}
    assert respuesta.headers.get("retry-after") == "60", respuesta.headers.get("retry-after")
    for invalida in (0, "15s"):
        try:
            GestorSesiones(_config({"ventana_min": invalida}), PersistenciaPanel())
            error: BaseException | None = None
        except Exception as exc:  # noqa: BLE001 - el caso afirma el código
            error = exc
        assert getattr(error, "codigo", None) == "configuracion_invalida", f"ventana_min={invalida!r}: {error!r}"


# --- R7: compuerta y variables --------------------------------------------------------------------------------------


def test_r7_compuerta_y_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    instante = datetime(2031, 6, 1, 8, 30, tzinfo=timezone.utc)
    servicio, _, _, _ = _servicio(reloj=lambda: instante)
    _, error = _pedir(servicio, CON_CUENTA)
    assert error is None, _error(error)
    expiraciones = [datetime.fromisoformat(fila[0]) for fila in _filas(servicio, "codigos_acceso", "expira_en")]
    assert expiraciones == [instante + timedelta(minutes=10)], f"GestorSesiones no usa reloj_sesiones: {expiraciones}"
    tipos = [fila[0] for fila in _filas(servicio, "solicitudes_codigo", "tipo")]
    assert tipos == ["correo"], f"sin ip se cuenta solo por correo: {tipos}"

    monkeypatch.setenv("PANEL_PROXIES_CONFIABLES", "2")
    try:
        servicio, _, _, _ = _servicio(config=_config())
    except AssertionError:
        raise
    except Exception as exc:  # noqa: BLE001 - un literal sin expandir no es un entero (m13)
        raise AssertionError(f"con PANEL_PROXIES_CONFIABLES=2 construir falla: {exc!r}") from exc
    proxies = getattr(servicio, "proxies_confiables", None)
    assert callable(proxies), "PanelOperativoService no tiene proxies_confiables() (R7)"
    assert proxies() == 2, proxies()

    monkeypatch.setenv("PANEL_PROXIES_CONFIABLES", "abc")
    try:
        _servicio(config=_config())
        error = None
    except AssertionError:
        raise
    except Exception as exc:  # noqa: BLE001 - el caso afirma el código
        error = exc
    assert getattr(error, "codigo", None) == "configuracion_invalida", f"PANEL_PROXIES_CONFIABLES=abc: {error!r}"


# --- R8: esquema ----------------------------------------------------------------------------------------------------


def test_r8_esquema() -> None:
    texto = MIGRACION.read_text(encoding="utf-8")
    cuerpo = re.search(r"CREATE TABLE IF NOT EXISTS panel\.solicitudes_codigo \((.*?)\n\);", texto, re.S)
    assert cuerpo, "la migración no crea panel.solicitudes_codigo"
    columnas_migracion = {linea.split()[0] for linea in cuerpo.group(1).strip().splitlines() if linea.strip()}
    persistencia = PersistenciaPanel()
    columnas_sqlite = {fila[1] for fila in persistencia._con.execute("PRAGMA table_info(solicitudes_codigo)").fetchall()}
    assert columnas_sqlite == columnas_migracion, f"SQLite {sorted(columnas_sqlite)} y migración {sorted(columnas_migracion)}"
    proceso = subprocess.run(
        [sys.executable, str(RAIZ / "scripts" / "verificar_migraciones.py")],
        cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    assert proceso.returncode == 0, proceso.stdout[-2000:] + proceso.stderr[-2000:]
