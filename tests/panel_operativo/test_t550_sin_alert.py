# ¤panel-operativo
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-550 A1: ``app.js`` no abre diálogos de ventana (``alert`` ni ``confirm``, con o sin ``window.``).

El ``.prompt()`` del aviso de instalación (``deferredInstallPrompt.prompt()``) es del navegador, no de ventana: el
patrón solo marca ``alert``/``confirm`` sin objeto delante o con ``window.`` delante.
"""
from __future__ import annotations

import re
from pathlib import Path

APP_JS = Path(__file__).resolve().parents[2] / "features" / "panel_operativo" / "estaticos" / "app.js"
DIALOGO = re.compile(r"(?P<objeto>[A-Za-z_$][\w$]*\s*\.\s*)?(?<![\w$])(?P<nombre>alert|confirm)\s*\(")


def _dialogos(fuente: str) -> list[tuple[int, str]]:
    hallados = []
    for numero, linea in enumerate(fuente.splitlines(), start=1):
        for m in DIALOGO.finditer(linea):
            objeto = (m.group("objeto") or "").replace(" ", "")
            if objeto in ("", "window."):
                hallados.append((numero, linea.strip()))
    return hallados


def test_r1_sin_dialogos() -> None:
    assert _dialogos("deferredInstallPrompt.prompt();\nobj.alert(1);") == [], "el patrón marca lo que no es de ventana"
    assert len(_dialogos("alert('a');\nwindow.alert('b');\nwindow . confirm('c');\nconfirm('d');")) == 4, (
        "el patrón no marca los diálogos de ventana"
    )
    hallados = _dialogos(APP_JS.read_text(encoding="utf-8"))
    assert hallados == [], f"app.js abre diálogos de ventana: {hallados}"
