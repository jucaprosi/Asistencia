# ¤observabilidad
# ¤arm-jarvis
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-431: las evaluaciones de ``ventas`` pasan una seguridad real al ARM (A1 a A4).

Hasta T-429 el ARM sustituye ``seguridad=None`` por un doble sin avisar, así que R1 se comprueba en el código con
``ast``. R2 corre las dos evaluaciones reales. R3 lee solo las líneas de cada rama ``ventas``.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

from features.observabilidad.observabilidad_service import ObservabilidadService, cargar_config
from scripts.run_evals import evaluar_suite

RAIZ = Path(__file__).resolve().parents[2]
OBSERVABILIDAD = RAIZ / "features" / "observabilidad" / "observabilidad_service.py"
RUN_EVALS = RAIZ / "scripts" / "run_evals.py"
TRONCOS = re.compile(r"adecuad|conforme|garantiz", re.IGNORECASE)


def _nombre(nodo: ast.AST) -> str | None:
    if isinstance(nodo, ast.Name):
        return nodo.id
    if isinstance(nodo, ast.Attribute):
        return nodo.attr
    return None


def _construcciones_sin_seguridad_real(ruta: Path) -> tuple[int, list[int]]:
    """Cuenta las llamadas a ``ArmJarvisService(`` y devuelve las líneas de las que no pasan ``SeguridadService(...)``."""
    arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
    llamadas = [n for n in ast.walk(arbol) if isinstance(n, ast.Call) and _nombre(n.func) == "ArmJarvisService"]
    malas = []
    for llamada in llamadas:
        valores = [k.value for k in llamada.keywords if k.arg == "seguridad"]
        if not (len(valores) == 1 and isinstance(valores[0], ast.Call) and _nombre(valores[0].func) == "SeguridadService"):
            malas.append(llamada.lineno)
    return len(llamadas), malas


def _es_ventas(prueba: ast.AST, variable: str) -> bool:
    return (
        isinstance(prueba, ast.Compare)
        and isinstance(prueba.left, ast.Name)
        and prueba.left.id == variable
        and len(prueba.ops) == 1
        and isinstance(prueba.ops[0], ast.Eq)
        and len(prueba.comparators) == 1
        and isinstance(prueba.comparators[0], ast.Constant)
        and prueba.comparators[0].value == "ventas"
    )


def _lineas_de_la_rama(ruta: Path, variable: str) -> list[str]:
    """Desde la condición ``<variable> == "ventas"`` hasta la última línea de su cuerpo, comentarios incluidos."""
    texto = ruta.read_text(encoding="utf-8")
    ramas = [n for n in ast.walk(ast.parse(texto)) if isinstance(n, ast.If) and _es_ventas(n.test, variable)]
    assert len(ramas) == 1, f"{ruta.name}: se esperaba una rama {variable} == 'ventas' y hay {len(ramas)}"
    rama = ramas[0]
    fin = max(getattr(n, "end_lineno", n.lineno) for n in rama.body)
    return texto.splitlines()[rama.lineno - 1:fin]


def test_r1_observabilidad_pasa_seguridad() -> None:
    total, malas = _construcciones_sin_seguridad_real(OBSERVABILIDAD)
    assert total >= 1, "observabilidad_service.py no construye ArmJarvisService"
    assert malas == [], f"observabilidad_service.py construye ArmJarvisService sin SeguridadService() en las líneas {malas}"


def test_r1_run_evals_pasa_seguridad() -> None:
    total, malas = _construcciones_sin_seguridad_real(RUN_EVALS)
    assert total >= 1, "scripts/run_evals.py no construye ArmJarvisService"
    assert malas == [], f"scripts/run_evals.py construye ArmJarvisService sin SeguridadService() en las líneas {malas}"


def test_r2_la_suite_ventas_sigue_en_verde() -> None:
    estado, codigo = evaluar_suite("ventas")
    assert estado.startswith("APROBADA"), estado
    assert codigo == 0
    resultados = ObservabilidadService(cargar_config()).evaluar(suites=("ventas",))
    assert "ventas" in resultados, "la suite ventas desapareció del resultado"
    assert "exactitud" in resultados["ventas"]


def test_r3_sin_calificativos() -> None:
    for ruta, variable in ((OBSERVABILIDAD, "s"), (RUN_EVALS, "nombre")):
        for linea in _lineas_de_la_rama(ruta, variable):
            assert not TRONCOS.search(linea), f"{ruta.name}: la rama ventas lleva un calificativo: {linea.strip()}"
