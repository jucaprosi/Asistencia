# ¤crm-conector
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-460: el transporte del CRM sin URL falla en vez de fingir el envío (RF-CRM-04, INV_VENTA_NO_SE_PIERDE)."""
from __future__ import annotations

import sqlite3
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

from features.crm_conector import tipos
from features.crm_conector.crm_conector_service import CRMConectorService, CRMNoDisponible
from features.crm_conector.http_internal import AdaptadorHttpCRM

VENTA = {"venta_id": "venta_t460", "ticket": "T-460", "vendedor": "vend_t460", "monto": "100.00"}


# ¤crm-conector
@pytest.fixture(autouse=True)
def intentos_de_red(monkeypatch: pytest.MonkeyPatch) -> list[Any]:
    """Corta la salida HTTP y anota cada intento."""
    llamadas: list[Any] = []

    def _sin_red(*args: Any, **kwargs: Any) -> Any:
        llamadas.append(args)
        raise OSError("red cortada en las pruebas")

    monkeypatch.setattr(urllib.request, "urlopen", _sin_red)
    return llamadas


# ¤crm-conector
def _servicio(
    proveedor: str,
    conexion: sqlite3.Connection,
    adaptador: AdaptadorHttpCRM | None = None,
) -> CRMConectorService:
    """Servicio con configuración explícita y sin URL; no lee el entorno."""
    return CRMConectorService({"proveedor": proveedor}, conexion_bd=conexion, adaptador_http=adaptador)


# ¤crm-conector
def _filas(conexion: sqlite3.Connection) -> list[tuple[Any, ...]]:
    return [tuple(fila) for fila in conexion.execute("SELECT * FROM crm.publicaciones ORDER BY evento")]


# ¤crm-conector
def _estados(conexion: sqlite3.Connection) -> list[tuple[str, str]]:
    return [
        (fila[0], fila[1])
        for fila in conexion.execute("SELECT evento, estado FROM crm.publicaciones ORDER BY evento")
    ]


# ¤crm-conector
def test_r1_lanza(intentos_de_red: list[Any]) -> None:
    adaptador = AdaptadorHttpCRM(url="", secreto_hmac="secreto_sintetico_t460")
    try:
        resultado = adaptador.enviar_publicacion({"venta_id": "venta_t460"})
    except Exception as error:
        capturado = error
    else:
        raise AssertionError(f"sin URL devolvió un envío simulado: {resultado!r}")

    esperada = getattr(tipos, "CRMSinConfigurar", None)
    assert esperada is not None, "falta la excepción CRMSinConfigurar en tipos"
    assert issubclass(esperada, CRMNoDisponible)
    assert type(capturado) is esperada, f"llegó {type(capturado).__name__}: {capturado}"
    assert intentos_de_red == []


# ¤crm-conector
@pytest.mark.parametrize("proveedor", ["fake", "ghl", "chatwoot_attio"])
def test_r2_pendiente(proveedor: str, intentos_de_red: list[Any]) -> None:
    conexion = sqlite3.connect(":memory:")
    servicio = _servicio(proveedor, conexion)
    esperados = [("venta_anulada", "pendiente"), ("venta_validada", "pendiente")]

    venta = servicio.publicar_venta(VENTA)
    anulacion = servicio.publicar_anulacion(VENTA)

    assert (venta.estado, anulacion.estado) == ("pendiente", "pendiente")
    assert _estados(conexion) == esperados
    assert servicio.procesar_cola(ahora=datetime.now(timezone.utc) + timedelta(hours=2)) == 0
    assert _estados(conexion) == esperados
    assert intentos_de_red == []


# ¤crm-conector
@pytest.mark.parametrize("estado", ["pendiente", "error"])
def test_r3_manual(estado: str, intentos_de_red: list[Any]) -> None:
    conexion = sqlite3.connect(":memory:")
    servicio = _servicio("fake", conexion)
    proximo = datetime(2030, 1, 1, tzinfo=timezone.utc)
    with conexion:
        conexion.execute(
            """
            INSERT INTO crm.publicaciones (
                venta_id, evento, payload_json, estado, intentos, ultima_respuesta, proximo_intento, creado_en
            ) VALUES (?, 'venta_validada', ?, ?, 3, 'respuesta previa', ?, ?)
            """,
            (
                "venta_t460",
                '{"venta_id": "venta_t460"}',
                estado,
                proximo.isoformat(),
                datetime(2026, 1, 1, tzinfo=timezone.utc).isoformat(),
            ),
        )
    antes = _filas(conexion)

    publicacion = servicio.reintentar_publicacion("venta_t460")

    assert _filas(conexion) == antes
    assert (
        publicacion.venta_id,
        publicacion.estado,
        publicacion.intentos,
        publicacion.ultima_respuesta,
        publicacion.proximo_intento,
    ) == ("venta_t460", estado, 3, "respuesta previa", proximo)
    assert intentos_de_red == []


# ¤crm-conector
def test_r4_inyectado(intentos_de_red: list[Any]) -> None:
    envios: list[str] = []

    def _transporte(metodo: str, url: str, cabeceras: dict[str, str], cuerpo: bytes) -> tuple[int, str]:
        envios.append(url)
        return 200, "recibido"

    conexion = sqlite3.connect(":memory:")
    servicio = _servicio("fake", conexion, AdaptadorHttpCRM(url="", transporte=_transporte))

    publicacion = servicio.publicar_venta(VENTA)

    assert (publicacion.estado, publicacion.intentos) == ("ok", 1)
    assert _estados(conexion) == [("venta_validada", "ok")]
    assert envios == [""]
    assert intentos_de_red == []


# ¤crm-conector
def test_r1_con_url_envia(monkeypatch: pytest.MonkeyPatch) -> None:
    """A5 (guarda): con URL el transporte por omisión hace la petición y devuelve su código."""
    peticiones: list[str] = []

    class _Respuesta:
        def __enter__(self) -> "_Respuesta":
            return self

        def __exit__(self, *args: Any) -> None:
            return None

        def getcode(self) -> int:
            return 207

        def read(self) -> bytes:
            return b"recibido"

    def _abrir(peticion: Any, *args: Any, **kwargs: Any) -> _Respuesta:
        peticiones.append(peticion.full_url)
        return _Respuesta()

    monkeypatch.setattr(urllib.request, "urlopen", _abrir)
    url = "https://crm.example.test/hook"
    adaptador = AdaptadorHttpCRM(url=url, secreto_hmac="secreto_sintetico_t460")

    assert adaptador._transporte_defecto("POST", url, {}, b"{}") == (207, "recibido")
    assert peticiones == [url]


# ¤crm-conector
def test_r1_solo_espacios(intentos_de_red: list[Any]) -> None:
    """A6: una URL de solo espacios cuenta como vacía."""
    adaptador = AdaptadorHttpCRM(url="   ", secreto_hmac="secreto_sintetico_t460")
    esperada = getattr(tipos, "CRMSinConfigurar", None)
    try:
        adaptador.enviar_publicacion({"venta_id": "venta_t460"})
    except Exception as error:
        assert esperada is not None, "falta la excepción CRMSinConfigurar en tipos"
        assert type(error) is esperada, f"llegó {type(error).__name__}: {error}"
    else:
        raise AssertionError("con una URL de solo espacios no lanzó")
    assert intentos_de_red == []
