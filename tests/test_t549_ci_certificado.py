# ¤infra-hibrida
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-549: CI sube el certificado .test_verdict.json (archivo oculto) y falla si no existe o no trae veredicto.

``ci.yml`` se lee con ``yaml.safe_load``; el script de comprobación se ejecuta con ``sys.executable`` en una carpeta
temporal, sin bash.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

RAIZ = Path(__file__).resolve().parents[1]
CI = RAIZ / ".github" / "workflows" / "ci.yml"
SCRIPT = RAIZ / "scripts" / "comprobar_certificado.py"
CERTIFICADO = "governance/artefactos/data/.test_verdict.json"
PUBLICAR = "Publicar certificado"
ANTERIOR = "Cuota de inferencia concurrente en PostgreSQL real (ADR-0021, K1)"
SIGUIENTE = "Alerta al canal del administrador en caso de fallo (RF-OBS-04)"
ARNES = "Arnés físico (UTF-8, secretos, pytest, evaluaciones, compose)"


def _pasos() -> list[dict[str, Any]]:
    flujo = yaml.safe_load(CI.read_text(encoding="utf-8"))
    return list(flujo["jobs"]["arnes"]["steps"])


def _indice(pasos: list[dict[str, Any]], nombre: str) -> int:
    nombres = [p.get("name") for p in pasos]
    assert nombre in nombres, f"falta el paso «{nombre}»"
    return nombres.index(nombre)


def test_r1_sube_ocultos() -> None:
    pasos = _pasos()
    paso = pasos[_indice(pasos, PUBLICAR)]
    assert paso.get("uses") == "actions/upload-artifact@v4", paso
    assert str(paso.get("if", "")).replace(" ", "") == "always()", paso
    con = paso.get("with") or {}
    assert con.get("path") == "governance/artefactos/data/", con
    assert con.get("include-hidden-files") is True, f"no sube archivos ocultos: {con}"
    assert con.get("if-no-files-found") == "error", con


def _ejecutar(carpeta: Path) -> int:
    resultado = subprocess.run(
        [sys.executable, str(SCRIPT), CERTIFICADO], cwd=carpeta, capture_output=True, text=True, timeout=60
    )
    return resultado.returncode


def _con_certificado(tmp_path: Path, nombre: str, contenido: str | None) -> Path:
    carpeta = tmp_path / nombre
    destino = carpeta / CERTIFICADO
    destino.parent.mkdir(parents=True)
    if contenido is not None:
        destino.write_text(contenido, encoding="utf-8")
    return carpeta


def test_r2_comprueba_que_existe(tmp_path: Path) -> None:
    pasos = _pasos()
    i = _indice(pasos, PUBLICAR)
    comprobar = pasos[i - 1]
    assert str(comprobar.get("if", "")).replace(" ", "") == "always()", comprobar
    orden = str(comprobar.get("run", ""))
    assert "scripts/comprobar_certificado.py" in orden and CERTIFICADO in orden, f"el paso anterior no comprueba: {comprobar}"

    assert SCRIPT.is_file(), "falta scripts/comprobar_certificado.py"
    for veredicto in ("APROBADO", "APROBADO_CON_OMISIONES", "RECHAZADO"):
        carpeta = _con_certificado(tmp_path, f"ok_{veredicto}", json.dumps({"exit_code": 0, "veredicto": veredicto}))
        assert _ejecutar(carpeta) == 0, f"rechazó un certificado válido con {veredicto}"
    malos = {
        "sin_archivo": None,
        "json_invalido": "{veredicto: APROBADO",
        "sin_veredicto": json.dumps({"exit_code": 0}),
        "veredicto_raro": json.dumps({"exit_code": 0, "veredicto": "OK"}),
    }
    for nombre, contenido in malos.items():
        assert _ejecutar(_con_certificado(tmp_path, nombre, contenido)) == 1, f"{nombre}: no terminó con 1"


def test_r3_vecinos_en_su_sitio() -> None:
    pasos = _pasos()
    i = _indice(pasos, PUBLICAR)
    assert pasos[i - 2].get("name") == ANTERIOR, f"antes del paso nuevo debe ir «{ANTERIOR}»: {pasos[i - 2].get('name')}"
    assert "comprobar_certificado.py" in str(pasos[i - 1].get("run", "")), "el paso nuevo no va justo antes de la subida"
    assert pasos[i + 1].get("name") == SIGUIENTE, pasos[i + 1].get("name")
    assert _indice(pasos, ARNES) < i - 2
