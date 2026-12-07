# ¤panel-operativo
# ¤¤frontend-developer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Versión de la caché del Service Worker derivada del contenido precargado (T-524, RF-PAN-11 b)."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

MARCADOR = "__VERSION__"
_LISTA = re.compile(r"const\s+SHELL_ASSETS\s*=\s*\[(.*?)\];", re.S)
_SOLO_CADENAS = re.compile(r"\s*'[^']+'(?:\s*,\s*'[^']+')*\s*,?\s*")
_PREFIJO_ESTATICOS = "/panel/estaticos/"


# ¤panel-operativo
def contenido_service_worker(directorio: Path) -> str:
    """Devuelve ``sw.js`` con ``__VERSION__`` sustituido; lanza ``ValueError`` si no puede calcularla (R1, R2, R3)."""
    texto = (directorio / "sw.js").read_text(encoding="utf-8")
    if texto.count(MARCADOR) != 1:
        raise ValueError("marcador_de_version_no_unico")
    huella = hashlib.sha256()
    for direccion in _direcciones(texto):
        contenido = _archivo(directorio, direccion).read_bytes()
        huella.update(direccion.encode("utf-8") + b"\0")
        huella.update(str(len(contenido)).encode("ascii") + b"\0")
        huella.update(contenido)
    return texto.replace(MARCADOR, huella.hexdigest()[:16])


# ¤panel-operativo
def _direcciones(texto: str) -> list[str]:
    """Lee ``SHELL_ASSETS`` de ``sw.js``: la única lista de precarga (R2)."""
    encontrada = _LISTA.search(texto)
    if encontrada is None or not _SOLO_CADENAS.fullmatch(encontrada.group(1)):
        raise ValueError("shell_assets_ilegible")
    return re.findall(r"'([^']+)'", encontrada.group(1))


# ¤panel-operativo
def _archivo(directorio: Path, direccion: str) -> Path:
    """``/panel`` y ``/panel/`` son ``index.html``; ``/panel/estaticos/X`` es ``X`` dentro del directorio."""
    if direccion in ("/panel", "/panel/"):
        relativo = "index.html"
    elif direccion.startswith(_PREFIJO_ESTATICOS):
        relativo = direccion.removeprefix(_PREFIJO_ESTATICOS)
    else:
        raise ValueError("direccion_sin_correspondencia")
    raiz = directorio.resolve()
    ruta = (raiz / relativo).resolve()
    if raiz not in ruta.parents or not ruta.is_file():
        raise ValueError("archivo_precargado_ausente")
    return ruta
