# ¤agente-enrutador
# ¤seguridad-canal
# ¤¤machine-learning-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-407, R6: ningún `features/*/*_service.py` instancia un doble de seguridad.

Una llamada cuyo nombre (simple o por atributo) casa con la expresión de dobles y con «seguridad», en
cualquier orden y sin distinguir mayúsculas, es una violación. `SeguridadService` no la dispara.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PATRON_DOBLE = re.compile(r"(doble|fake|falsa?|nul[oa]|stub|mock|espia)", re.IGNORECASE)
PATRON_SEGURIDAD = re.compile(r"seguridad", re.IGNORECASE)

# [DECISIÓN PENDIENTE] de R6: el ARM instancia `DobleSeguridad()` por defecto y queda fuera de la propiedad
# de T-407. La ficha T-429 (depende de T-407) saca el doble del ARM y retira esta excepción.
EXCEPCIONES = {"features/arm_jarvis/arm_jarvis_service.py"}


# ¤agente-enrutador
def _nombre_llamada(nodo: ast.Call) -> str:
    if isinstance(nodo.func, ast.Name):
        return nodo.func.id
    if isinstance(nodo.func, ast.Attribute):
        return nodo.func.attr
    return ""


# ¤agente-enrutador
def _es_doble_de_seguridad(nombre: str) -> bool:
    return bool(PATRON_DOBLE.search(nombre)) and bool(PATRON_SEGURIDAD.search(nombre))


# ¤agente-enrutador
def test_a12_ningun_service_instancia_un_doble_de_seguridad() -> None:
    servicios = sorted((RAIZ / "features").glob("*/*_service.py"))
    assert servicios, "no se encontraron compuertas en features/"
    violaciones: list[str] = []
    for ruta in servicios:
        relativa = ruta.relative_to(RAIZ).as_posix()
        if relativa in EXCEPCIONES:
            continue
        arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=relativa)
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Call):
                nombre = _nombre_llamada(nodo)
                if _es_doble_de_seguridad(nombre):
                    violaciones.append(f"{relativa}:{nodo.lineno} {nombre}()")
    assert violaciones == [], violaciones
    assert not _es_doble_de_seguridad("SeguridadService")
