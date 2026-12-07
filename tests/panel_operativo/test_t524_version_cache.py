# ¤panel-operativo
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-524: la versión de la caché del Service Worker sale del contenido precargado (A1 a A5).

Cada caso trabaja sobre una copia de ``estaticos/`` en ``tmp_path`` (``bff_internal.RUTA_ESTATICOS``
sustituido) y pide ``/panel/sw.js`` por HTTP. ``SHELL_ASSETS`` se extrae aquí, sin el código de la sala.
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from features.panel_operativo import bff_internal
from features.panel_operativo.bff_internal import crear_app_panel
from features.panel_operativo.panel_operativo_service import PanelOperativoService, cargar_config
from tests.panel_operativo.dobles import (
    DobleArmJarvisService,
    DobleCanalWhatsappService,
    DobleComisionesService,
    DobleObservabilidadService,
    DobleSeguridadService,
)

MARCADOR = "__VERSION__"
_LISTA = re.compile(r"const\s+SHELL_ASSETS\s*=\s*\[(.*?)\];", re.S)
_VERSION = re.compile(r"const\s+CACHE_NAME\s*=\s*'panel-shell-([^']*)';")


@pytest.fixture
def copia(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    destino = tmp_path / "estaticos"
    shutil.copytree(bff_internal.RUTA_ESTATICOS, destino)
    monkeypatch.setattr(bff_internal, "RUTA_ESTATICOS", destino)
    return destino


@pytest.fixture
def cliente() -> TestClient:
    comisiones = DobleComisionesService()
    canal = DobleCanalWhatsappService()
    servicio = PanelOperativoService(
        dict(cargar_config()),
        seguridad=DobleSeguridadService(),
        canal=canal,
        comisiones=comisiones,
        arm=DobleArmJarvisService(comisiones=comisiones, canal=canal),
        observabilidad=DobleObservabilidadService(),
    )
    return TestClient(crear_app_panel(servicio), raise_server_exceptions=False)


def _direcciones(sw: Path) -> list[str]:
    encontrada = _LISTA.search(sw.read_text(encoding="utf-8"))
    assert encontrada, "sw.js debe declarar SHELL_ASSETS"
    return re.findall(r"'([^']+)'", encontrada.group(1))


def _archivo(copia: Path, direccion: str) -> Path:
    if direccion in ("/panel", "/panel/"):
        return copia / "index.html"
    assert direccion.startswith("/panel/estaticos/"), direccion
    return copia / direccion.removeprefix("/panel/estaticos/")


def _version(cliente: TestClient) -> str:
    respuesta = cliente.get("/panel/sw.js")
    assert respuesta.status_code == 200, f"/panel/sw.js respondió {respuesta.status_code}"
    encontrada = _VERSION.search(respuesta.text)
    assert encontrada, "el sw.js servido no declara CACHE_NAME con la forma 'panel-shell-...'"
    version = encontrada.group(1)
    assert re.fullmatch(r"[0-9a-f]{16}", version), f"la versión servida {version!r} no son 16 hexadecimales"
    return version


def _editar_sw(copia: Path, viejo: str, nuevo: str) -> None:
    sw = copia / "sw.js"
    texto = sw.read_text(encoding="utf-8")
    assert viejo in texto, viejo
    sw.write_text(texto.replace(viejo, nuevo), encoding="utf-8", newline="\n")


def _sin_lista(copia: Path, contenido: str) -> None:
    sw = copia / "sw.js"
    texto = sw.read_text(encoding="utf-8")
    sw.write_text(_LISTA.sub(contenido, texto, count=1), encoding="utf-8", newline="\n")


def test_r1_version_servida(copia: Path, cliente: TestClient) -> None:
    respuesta = cliente.get("/panel/sw.js")
    assert respuesta.status_code == 200
    assert respuesta.headers["content-type"].startswith("application/javascript")
    assert respuesta.headers.get("service-worker-allowed") == "/panel/"
    assert respuesta.headers.get("cache-control") == "no-cache"
    assert MARCADOR not in respuesta.text, "el marcador no debe llegar al navegador"
    _version(cliente)


def test_r1_cambia_con_cada_estatico(copia: Path, cliente: TestClient) -> None:
    base = _version(cliente)
    archivos: list[Path] = []
    for direccion in _direcciones(copia / "sw.js"):
        archivo = _archivo(copia, direccion)
        if archivo not in archivos:
            archivos.append(archivo)
    assert len(archivos) >= 6, archivos
    for archivo in archivos:
        original = archivo.read_bytes()
        archivo.write_bytes(original + b"\n")
        assert _version(cliente) != base, f"cambiar {archivo.name} no cambió la versión"
        archivo.write_bytes(original)
        assert _version(cliente) == base, f"restaurar {archivo.name} no devolvió la versión anterior"


def test_r1_estable(copia: Path, cliente: TestClient) -> None:
    ajeno = copia / "no_precargado.js"
    ajeno.write_text("// uno\n", encoding="utf-8")
    primera = _version(cliente)
    assert _version(cliente) == primera, "dos peticiones sin cambios dieron versiones distintas"
    ajeno.write_text("// dos, distinto\n", encoding="utf-8")
    assert _version(cliente) == primera, "un archivo no precargado cambió la versión"


def test_r2_una_sola_lista(copia: Path, cliente: TestClient) -> None:
    extra = copia / "extra_t524.js"
    extra.write_text("// extra\n", encoding="utf-8")
    sw = copia / "sw.js"
    lista = _LISTA.search(sw.read_text(encoding="utf-8"))
    assert lista
    _sin_lista(copia, lista.group(0).replace("];", ",\n  '/panel/estaticos/extra_t524.js'\n];"))
    assert "/panel/estaticos/extra_t524.js" in _direcciones(sw)
    antes = _version(cliente)
    extra.write_text("// extra cambiado\n", encoding="utf-8")
    assert _version(cliente) != antes, "un archivo añadido a SHELL_ASSETS no entra en la versión"


def _caso_ausente(copia: Path) -> None:
    (copia / "styles.css").unlink()


def _caso_direccion_ajena(copia: Path) -> None:
    lista = _LISTA.search((copia / "sw.js").read_text(encoding="utf-8"))
    assert lista
    _sin_lista(copia, lista.group(0).replace("];", ",\n  '/otra/ruta.js'\n];"))


def _caso_lista_vacia(copia: Path) -> None:
    _sin_lista(copia, "const SHELL_ASSETS = [];")


def _caso_lista_ilegible(copia: Path) -> None:
    _sin_lista(copia, "const SHELL_ASSETS = construirLista();")


def _caso_marcador_ausente(copia: Path) -> None:
    sw = copia / "sw.js"
    sw.write_text(sw.read_text(encoding="utf-8").replace(MARCADOR, "fija"), encoding="utf-8", newline="\n")


def _caso_marcador_repetido(copia: Path) -> None:
    sw = copia / "sw.js"
    sw.write_text(sw.read_text(encoding="utf-8") + f"\n// {MARCADOR} {MARCADOR}\n", encoding="utf-8", newline="\n")


@pytest.mark.parametrize(
    "preparar",
    [
        _caso_ausente,
        _caso_direccion_ajena,
        _caso_lista_vacia,
        _caso_lista_ilegible,
        _caso_marcador_ausente,
        _caso_marcador_repetido,
    ],
    ids=["archivo_ausente", "direccion_ajena", "lista_vacia", "lista_ilegible", "marcador_ausente", "marcador_repetido"],
)
def test_r3_falla_cerrada(copia: Path, cliente: TestClient, preparar: Any) -> None:
    preparar(copia)
    respuesta = cliente.get("/panel/sw.js")
    assert respuesta.status_code == 500, f"{preparar.__name__}: se esperaba 500, respondió {respuesta.status_code}"
