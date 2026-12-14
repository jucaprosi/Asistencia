# ¤spec-glamping
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Genera docs/spec/TRAZABILIDAD.md: requisito, tareas y escenarios. Con --check falla si el archivo está desactualizado."""
from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PRD = RAIZ / "docs" / "PRD.md"
TASKS = RAIZ / "governance" / "tareas" / "TASKS.md"
ARCHIVO = RAIZ / "governance" / "tareas" / "archivo" / "SELLADAS.md"
FUENTES: tuple[Path, ...] = (TASKS, ARCHIVO)
FEATURES = RAIZ / "docs" / "spec" / "features"
SALIDA = RAIZ / "docs" / "spec" / "TRAZABILIDAD.md"
PATRON_ID = re.compile(r"\b(?:RF-[A-Z]+-\d{2}|RNF-\d{2}|US-\d{2})\b")


# ¤spec-glamping
def ids_del_prd() -> list[str]:
    ids: list[str] = []
    for linea in PRD.read_text(encoding="utf-8").splitlines():
        coincidencia = re.match(r"(?:- \*\*|\| \*\*|\| )(RF-[A-Z]+-\d{2}|RNF-\d{2}|US-\d{2})\b", linea)
        if coincidencia and coincidencia.group(1) not in ids:
            ids.append(coincidencia.group(1))
    return ids


# ¤tareas-glamping
def bloques_de_tareas(fuentes: tuple[Path, ...] = FUENTES) -> list[dict]:
    """Bloques toml de todas las fuentes que existan, ordenados por (ola, número de id, id). Un id repetido es un error."""
    bloques: list[dict] = []
    origen: dict[str, Path] = {}
    for fuente in fuentes:
        if not fuente.is_file():
            continue
        for bloque in re.findall(r"```toml\n(.*?)```", fuente.read_text(encoding="utf-8"), flags=re.S):
            tarea = tomllib.loads(bloque)
            identificador = tarea["id"]
            if identificador in origen:
                raise ValueError(f"{identificador} aparece en {origen[identificador].name} y en {fuente.name}")
            origen[identificador] = fuente
            bloques.append(tarea)
    return sorted(bloques, key=_orden_de_tarea)


# ¤tareas-glamping
def _orden_de_tarea(tarea: dict) -> tuple[int, int, str]:
    numero = re.search(r"\d+", tarea["id"])
    return tarea.get("ola", 0), int(numero.group()) if numero else 0, tarea["id"]


# ¤tareas-glamping
def ids_de_tareas(fuentes: tuple[Path, ...] = FUENTES) -> list[str]:
    """Los ids T-<n> de bloques_de_tareas, en su orden."""
    return [tarea["id"] for tarea in bloques_de_tareas(fuentes) if re.fullmatch(r"T-\d+", tarea["id"])]


# ¤spec-glamping
def tareas_por_id(fuentes: tuple[Path, ...] = FUENTES) -> dict[str, list[str]]:
    resultado: dict[str, list[str]] = {}
    for tarea in bloques_de_tareas(fuentes):
        for requisito in tarea.get("requisitos", []):
            for identificador in PATRON_ID.findall(requisito):
                resultado.setdefault(identificador, []).append(tarea["id"])
    return resultado


# ¤spec-glamping
def escenarios() -> list[tuple[str, str, tuple[str, ...]]]:
    """Devuelve (archivo, título, etiquetas) de cada escenario."""
    resultado: list[tuple[str, str, tuple[str, ...]]] = []
    for archivo in sorted(FEATURES.glob("*.feature")):
        etiquetas: tuple[str, ...] = ()
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            limpia = linea.strip()
            if limpia.startswith("@"):
                etiquetas = tuple(parte.lstrip("@") for parte in limpia.split())
            elif limpia.startswith("Escenario:"):
                resultado.append((archivo.name, limpia.removeprefix("Escenario:").strip(), etiquetas))
                etiquetas = ()
    return resultado


# ¤spec-glamping
def construir() -> str:
    por_tarea = tareas_por_id()
    por_escenario: dict[str, list[str]] = {}
    for archivo, titulo, etiquetas in escenarios():
        for etiqueta in etiquetas:
            por_escenario.setdefault(etiqueta, []).append(f"{archivo}: {titulo}")
    lineas = [
        "# Matriz de trazabilidad",
        "`¤spec-glamping`",
        "",
        "Archivo generado por `scripts/generar_trazabilidad.py`. No se edita a mano.",
        "",
        "| Requisito | Tareas | Escenarios |",
        "| :--- | :--- | :--- |",
    ]
    for identificador in ids_del_prd():
        tareas = ", ".join(dict.fromkeys(por_tarea.get(identificador, []))) or "sin tarea"
        filas = "<br>".join(por_escenario.get(identificador, [])) or "por árbitro de la tabla del PRD"
        lineas.append(f"| {identificador} | {tareas} | {filas} |")
    lineas += ["", "`¤spec-glamping/`", ""]
    return "\n".join(lineas)


# ¤spec-glamping
def main() -> int:
    contenido = construir()
    if "--check" in sys.argv:
        actual = SALIDA.read_bytes().decode("utf-8").replace("\r\n", "\n") if SALIDA.exists() else ""
        if actual != contenido:
            print("docs/spec/TRAZABILIDAD.md está desactualizada: ejecuta python scripts/generar_trazabilidad.py")
            return 1
        return 0
    SALIDA.write_bytes(contenido.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
