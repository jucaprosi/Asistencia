# ¤adr-glamping
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-565 (docs/spec/tareas/T-565.md): árbitro del índice de decisiones de docs/adr/README.md (ADR-0030).

Reglas V1 a V5 y columnas exactas. Cada caso arma un índice falso en memoria (y un repositorio git en tmp_path cuando
hace falta un sha) y llama a la función real; A9 juzga el índice real con git y el árbol reales.
"""
from __future__ import annotations

import re
import subprocess
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.conftest import RAIZ

INDICE = RAIZ / "docs" / "adr" / "README.md"
ESTADOS_ADR = ("Propuesto", "Aceptado", "Aceptado en parte", "Rechazado")  # más "Reemplazado por ADR-NNNN"
ESTADOS_D = ("Vigente",)  # más "Sustituida por D-NNN|ADR-NNNN"
COLUMNAS_ADR = ("ADR", "Título", "Estado", "Fecha", "Evidencia", "Rastro", "Bloquea")
COLUMNAS_D = ("D", "Decisión", "Estado", "Fecha", "Quién", "Evidencia", "Sustituye a")
ACEPTADOS = ("Aceptado", "Aceptado en parte", "Vigente")
PATRON_SHA = re.compile(r"[0-9a-f]{7,40}")
PATRON_FECHA = re.compile(r"\d{4}-\d{2}-\d{2}")
SIN = "—"


def _celdas(linea: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", linea.strip().strip("|"))]


def _tabla(texto: str, primera: str) -> tuple[list[str], list[list[str]]] | None:
    """Cabecera y filas de la primera tabla, fuera de bloques de código, cuya primera columna se llama `primera`."""
    lineas, en_codigo = texto.splitlines(), False
    for i, linea in enumerate(lineas):
        if linea.startswith("```"):
            en_codigo = not en_codigo
        if en_codigo or not linea.startswith("|") or _celdas(linea)[0] != primera:
            continue
        filas = []
        for siguiente in lineas[i + 1:]:
            if not siguiente.startswith("|"):
                break
            celdas = _celdas(siguiente)
            if not all(re.fullmatch(r":?-+:?", c) for c in celdas):
                filas.append(celdas)
        return _celdas(linea), filas
    return None


def _como_dicts(nombre: str, tabla: tuple[list[str], list[list[str]]] | None, columnas: tuple[str, ...]) -> list[dict]:
    assert tabla is not None, f"falta la tabla de {nombre} (primera columna {columnas[0]!r})"
    cabecera, filas = tabla
    faltan = [c for c in columnas if c not in cabecera]
    sobran = [c for c in cabecera if c not in columnas]
    assert tuple(cabecera) == columnas, f"columnas de la tabla de {nombre}: faltan {faltan}, sobran {sobran}, esperadas {list(columnas)}"
    for fila in filas:
        assert len(fila) == len(columnas), f"fila de {nombre} con {len(fila)} celdas: {fila}"
    return [dict(zip(columnas, fila)) for fila in filas]


def tablas(texto: str) -> tuple[list[dict], list[dict]]:
    """Las filas de las dos tablas del índice como dict columna → celda. AssertionError si las columnas no son exactas (RQ-06)."""
    return (
        _como_dicts("ADR", _tabla(texto, "ADR"), COLUMNAS_ADR),
        _como_dicts("decisiones menores", _tabla(texto, "D"), COLUMNAS_D),
    )


def _estado_de_cabecera(contenido: str) -> str:
    coincidencia = re.search(r"^\| Estado \| (.*?) \|\s*$", contenido, flags=re.M)
    if not coincidencia:
        return ""
    return coincidencia.group(1).replace("**", "").replace("`[DECISIÓN PENDIENTE]`", "").strip()


def _primera_palabra(texto: str) -> str:
    return texto.split()[0] if texto.split() else ""


def _id_d(celda: str) -> str | None:
    normal = re.sub(r"[\s*`]", "", celda)
    return normal if re.fullmatch(r"D-\d{3}", normal) else None


def _v3(etiqueta: str, fila: dict, es_ancestro: Callable[[str], bool], existe_ruta: Callable[[str], bool]) -> list[str]:
    estado, fecha, evidencia = fila["Estado"], fila["Fecha"], fila["Evidencia"]
    violaciones: list[str] = []
    if estado == "Propuesto":
        if evidencia != SIN:
            violaciones.append(f"V3 {etiqueta}: un Propuesto lleva {SIN} en Evidencia, no {evidencia!r}")
        if fecha != SIN:
            violaciones.append(f"V3 {etiqueta}: un Propuesto lleva {SIN} en Fecha, no {fecha!r}")
        return violaciones
    if not PATRON_FECHA.fullmatch(fecha):
        violaciones.append(f"V3 {etiqueta}: Fecha {fecha!r} no es AAAA-MM-DD")
    if estado == "Rechazado" and evidencia != SIN:
        violaciones.append(f"V3 {etiqueta}: un Rechazado lleva {SIN} en Evidencia, no {evidencia!r}")
    if estado not in ACEPTADOS:
        return violaciones
    if evidencia in ("", SIN):
        return [*violaciones, f"V3 {etiqueta}: un {estado} necesita evidencia"]
    for parte in (p.strip() for p in evidencia.split(" · ")):
        ruta = re.fullmatch(r"`([^`]+)`", parte)
        if ruta:
            if not existe_ruta(ruta.group(1)):
                violaciones.append(f"V3 {etiqueta}: la ruta {ruta.group(1)} no existe")
        elif PATRON_SHA.fullmatch(parte):
            if not es_ancestro(parte):
                violaciones.append(f"V3 {etiqueta}: el sha {parte} no es ancestro de origin/main")
        else:
            violaciones.append(f"V3 {etiqueta}: evidencia {parte!r} no es un sha ni una ruta entre comillas invertidas")
    return violaciones


def violaciones_del_indice(
    texto: str,
    archivos_adr: dict[str, str],
    es_ancestro: Callable[[str], bool],
    existe_ruta: Callable[[str], bool],
) -> list[str]:
    """Un mensaje por violación, con la regla (V1…V5) y la fila. `archivos_adr`: nombre del archivo ADR-NNNN-*.md → contenido."""
    filas_adr, filas_d = tablas(texto)
    violaciones: list[str] = []
    con_fila: dict[str, str] = {}
    for fila in filas_adr:
        enlace = re.fullmatch(r"\[(ADR-\d{4})\]\(([^)]+)\)", fila["ADR"])
        if not enlace:
            violaciones.append(f"V1 {fila['ADR']}: la celda ADR no es un enlace [ADR-NNNN](archivo)")
            continue
        identificador, destino = enlace.groups()
        con_fila[identificador] = destino
        if destino not in archivos_adr or not destino.startswith(f"{identificador}-"):
            violaciones.append(f"V1 {identificador}: la fila apunta a {destino}, que no es un archivo de ese ADR")
    for nombre in archivos_adr:
        identificador = nombre[:8]
        if identificador not in con_fila:
            violaciones.append(f"V1 {identificador}: el archivo {nombre} no tiene fila")

    ids_d = [i for i in (_id_d(f["D"]) for f in filas_d) if i]
    conocidos = set(con_fila) | set(ids_d)
    for fila in filas_adr:
        enlace = re.fullmatch(r"\[(ADR-\d{4})\]\(([^)]+)\)", fila["ADR"])
        if not enlace:
            continue
        identificador, destino = enlace.groups()
        estado = fila["Estado"]
        reemplazo = re.fullmatch(r"Reemplazado por (ADR-\d{4})", estado)
        if estado not in ESTADOS_ADR and not reemplazo:
            violaciones.append(f"V2 {identificador}: estado {estado!r} fuera de la lista cerrada")
        elif destino in archivos_adr:
            cabecera = _estado_de_cabecera(archivos_adr[destino])
            if _primera_palabra(estado) != _primera_palabra(cabecera):
                violaciones.append(f"V2 {identificador}: el índice dice {estado!r} y la cabecera {cabecera!r}")
        if reemplazo and (reemplazo.group(1) not in con_fila or reemplazo.group(1) == identificador):
            violaciones.append(f"V4 {identificador}: {estado!r} no nombra otro ADR con fila")
        violaciones += _v3(identificador, fila, es_ancestro, existe_ruta)

    for fila in filas_d:
        identificador = _id_d(fila["D"])
        if identificador is None:
            violaciones.append(f"V5 {fila['D']!r}: el id no es D-NNN")
            continue
        estado = fila["Estado"]
        sustituta = re.fullmatch(r"Sustituida por (D-\d{3}|ADR-\d{4})", estado)
        if estado not in ESTADOS_D and not sustituta:
            violaciones.append(f"V2 {identificador}: estado {estado!r} fuera de la lista cerrada")
        if sustituta and (sustituta.group(1) not in conocidos or sustituta.group(1) == identificador):
            violaciones.append(f"V4 {identificador}: {estado!r} no nombra otra D o ADR con fila")
        sustituye = fila["Sustituye a"]
        if sustituye != SIN and (sustituye not in conocidos or sustituye == identificador):
            violaciones.append(f"V4 {identificador}: Sustituye a {sustituye!r}, que no es otra D o ADR con fila")
        violaciones += _v3(identificador, fila, es_ancestro, existe_ruta)

    for identificador, veces in Counter(ids_d).items():
        if veces > 1:
            violaciones.append(f"V5 {identificador}: aparece {veces} veces")
    return violaciones


def _ancestro_en_git(raiz: Path) -> Callable[[str], bool]:
    referencia = subprocess.run(["git", "-C", str(raiz), "rev-parse", "--verify", "--quiet", "origin/main"], capture_output=True)
    if referencia.returncode != 0:
        pytest.fail(f"{raiz} no tiene la referencia origin/main: haz git fetch antes de juzgar el índice")

    def es_ancestro(sha: str) -> bool:
        return subprocess.run(["git", "-C", str(raiz), "merge-base", "--is-ancestor", sha, "origin/main"], capture_output=True).returncode == 0
    return es_ancestro


# === Índices falsos ==================================================================================================

def _fila_adr(numero: int, estado: str = "Aceptado", fecha: str = "2026-12-13", evidencia: str = "`docs/adr/README.md`") -> str:
    return f"| [ADR-{numero:04d}](ADR-{numero:04d}-prueba.md) | Título {numero} | {estado} | {fecha} | {evidencia} | `¤adr-glamping` | — |"


def _fila_d(celda: str, estado: str = "Vigente", sustituye: str = SIN, evidencia: str = "`docs/adr/README.md`") -> str:
    return f"| {celda} | Decisión de prueba | {estado} | 2026-12-13 | CTO | {evidencia} | {sustituye} |"


def _indice(filas_adr: list[str], filas_d: list[str] = ()) -> str:
    return "\n".join([
        "# Índice de prueba", "",
        "| " + " | ".join(COLUMNAS_ADR) + " |", "| " + " | ".join([":---"] * len(COLUMNAS_ADR)) + " |", *filas_adr, "",
        "| " + " | ".join(COLUMNAS_D) + " |", "| " + " | ".join([":---"] * len(COLUMNAS_D)) + " |", *filas_d, "",
    ])


def _archivos(*cabeceras: tuple[int, str]) -> dict[str, str]:
    return {f"ADR-{n:04d}-prueba.md": f"# ADR-{n:04d}\n\n| Campo | Valor |\n| :--- | :--- |\n| Estado | {estado} |\n" for n, estado in cabeceras}


def _todo_resuelve(_: str) -> bool:
    return True


def _de(regla: str, violaciones: list[str]) -> list[str]:
    return [v for v in violaciones if v.startswith(f"{regla} ")]


def _git(repo: Path, *argumentos: str) -> str:
    salida = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=prueba", "-c", "user.email=prueba@example.invalid", *argumentos],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    return salida.stdout.strip()


# A1 (RQ-01)
def test_v1_filas_y_archivos_coinciden() -> None:
    texto = _indice([_fila_adr(1), _fila_adr(31)])
    archivos = _archivos((1, "Aceptado"), (22, "Aceptado"))
    v1 = _de("V1", violaciones_del_indice(texto, archivos, _todo_resuelve, _todo_resuelve))
    assert len(v1) == 2, v1
    assert any("ADR-0031" in v for v in v1) and any("ADR-0022" in v for v in v1), v1


# A2 (RQ-02)
def test_v2_estado_cerrado_y_igual_a_la_cabecera() -> None:
    texto = _indice([_fila_adr(1, "Aceptado (2026-11-04)"), _fila_adr(2, "Aceptado")])
    archivos = _archivos((1, "Aceptado"), (2, "**Propuesto** `[DECISIÓN PENDIENTE]`"))
    v2 = _de("V2", violaciones_del_indice(texto, archivos, _todo_resuelve, _todo_resuelve))
    assert len(v2) == 2, v2
    assert any("ADR-0001" in v for v in v2) and any("ADR-0002" in v for v in v2), v2


# A2b (RQ-02): V2 también en las filas D (ampliación del rojo aceptada por el CTO el 2026-12-13)
def test_v2_estado_de_d_cerrado() -> None:
    texto = _indice([_fila_adr(1)], [_fila_d("D-001"), _fila_d("D-002", "Hecha"), _fila_d("D-003", "Sustituida por D-001")])
    v2 = _de("V2", violaciones_del_indice(texto, _archivos((1, "Aceptado")), _todo_resuelve, _todo_resuelve))
    assert v2 == ["V2 D-002: estado 'Hecha' fuera de la lista cerrada"], v2


# A3 (RQ-02)
def test_v2_aceptado_en_parte_coincide_por_primera_palabra() -> None:
    texto = _indice([_fila_adr(17, "Aceptado en parte")])
    archivos = _archivos((17, "Aceptado por el propietario el 2026-10-31 en lo funcional"))
    violaciones = violaciones_del_indice(texto, archivos, _todo_resuelve, _todo_resuelve)
    assert violaciones == [], violaciones


# A4 (RQ-03)
def test_v3_evidencia_resuelve(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "base")
    en_main = _git(repo, "rev-parse", "HEAD")
    _git(repo, "update-ref", "refs/remotes/origin/main", en_main)
    _git(repo, "checkout", "-q", "-b", "rama-sin-fusionar")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "fuera de main")
    fuera = _git(repo, "rev-parse", "HEAD")
    (repo / "existe.md").write_text("x", encoding="utf-8")
    texto = _indice([
        _fila_adr(1, evidencia=SIN),
        _fila_adr(2, evidencia=fuera),
        _fila_adr(3, evidencia="`no/existe.md`"),
        _fila_adr(4, evidencia=f"{en_main} · `existe.md`"),
    ])
    archivos = _archivos(*((n, "Aceptado") for n in range(1, 5)))
    v3 = _de("V3", violaciones_del_indice(texto, archivos, _ancestro_en_git(repo), lambda r: (repo / r).exists()))
    assert len(v3) == 3, v3
    assert [v.split(":")[0] for v in v3] == ["V3 ADR-0001", "V3 ADR-0002", "V3 ADR-0003"], v3


# A5 (RQ-03)
def test_v3_propuesto_sin_evidencia_ni_fecha() -> None:
    texto = _indice([_fila_adr(8, "Propuesto", fecha=SIN), _fila_adr(9, "Propuesto", fecha="2026-12-13", evidencia=SIN)])
    archivos = _archivos((8, "Propuesto"), (9, "Propuesto"))
    v3 = _de("V3", violaciones_del_indice(texto, archivos, _todo_resuelve, _todo_resuelve))
    assert len(v3) == 2, v3
    assert any("ADR-0008" in v for v in v3) and any("ADR-0009" in v for v in v3), v3


# A6 (RQ-04)
def test_v4_sustitucion_valida() -> None:
    texto = _indice([_fila_adr(1, "Reemplazado por ADR-0099")], [_fila_d("D-001"), _fila_d("D-002", "Sustituida por D-002")])
    archivos = _archivos((1, "Reemplazado por ADR-0099"))
    v4 = _de("V4", violaciones_del_indice(texto, archivos, _todo_resuelve, _todo_resuelve))
    assert len(v4) == 2, v4
    assert any("ADR-0001" in v for v in v4) and any("D-002" in v for v in v4), v4


# A7 (RQ-05)
def test_v5_d_unica() -> None:
    texto = _indice([_fila_adr(1)], [_fila_d("D-003"), _fila_d("**D-003**"), _fila_d("D-004")])
    v5 = _de("V5", violaciones_del_indice(texto, _archivos((1, "Aceptado")), _todo_resuelve, _todo_resuelve))
    assert v5 == ["V5 D-003: aparece 2 veces"], v5


# A8 (RQ-06)
def test_columnas_exactas() -> None:
    cinco = "\n".join([
        "| ADR | Título | Estado | Rastro | Bloquea |", "| :--- | :--- | :--- | :--- | :--- |",
        "| [ADR-0001](ADR-0001-prueba.md) | Título | Aceptado | `¤adr-glamping` | — |", "",
        "| " + " | ".join(COLUMNAS_D) + " |", "| " + " | ".join([":---"] * len(COLUMNAS_D)) + " |",
    ])
    with pytest.raises(AssertionError) as error:
        tablas(cinco)
    assert "faltan ['Fecha', 'Evidencia']" in str(error.value), str(error.value)
    with pytest.raises(AssertionError):
        tablas(_indice([]).replace("| Bloquea |", "| Bloquea | Extra |", 1))


# A9 (RQ-03, todas)
def test_indice_real_sin_violaciones() -> None:
    texto = INDICE.read_bytes().decode("utf-8")
    archivos = {p.name: p.read_bytes().decode("utf-8") for p in sorted((RAIZ / "docs" / "adr").glob("ADR-*.md"))}
    es_ancestro = _ancestro_en_git(RAIZ)

    def existe_ruta(ruta: str) -> bool:
        destino = (RAIZ / ruta).resolve()
        return destino.is_relative_to(RAIZ.resolve()) and destino.exists()

    violaciones = violaciones_del_indice(texto, archivos, es_ancestro, existe_ruta)
    assert violaciones == [], violaciones
    # m9: borrar la evidencia de una fila Aceptado en una copia en memoria tiene que dar V3.
    filas_adr, _ = tablas(texto)
    aceptada = next(f for f in filas_adr if f["Estado"] == "Aceptado")
    linea = next(l for l in texto.splitlines() if l.startswith("|") and _celdas(l)[0] == aceptada["ADR"])
    celdas = _celdas(linea)
    celdas[COLUMNAS_ADR.index("Evidencia")] = SIN
    copia = texto.replace(linea, "| " + " | ".join(celdas) + " |", 1)
    assert _de("V3", violaciones_del_indice(copia, archivos, es_ancestro, existe_ruta)), "borrar la evidencia de un Aceptado no dio V3"
