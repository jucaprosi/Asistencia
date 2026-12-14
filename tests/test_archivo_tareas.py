# ¤tareas-glamping
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-564 (docs/spec/tareas/T-564.md): archivar las fichas selladas de TASKS.md sin perder prompts ni trazabilidad.

Casos A1 a A12 de la Aceptación. Las pruebas llaman a las funciones reales; las que comparan salidas copian el TASKS.md
real a tmp_path y apuntan las fuentes a esa copia, sin tocar el árbol.
"""
from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import tomllib
from pathlib import Path
from types import ModuleType

import pytest

from tests.conftest import RAIZ
from tests.test_tareas_sin_colision import _por_ola, _tareas


def _cargar(nombre: str) -> ModuleType:
    especificacion = importlib.util.spec_from_file_location(f"t564_{nombre}", RAIZ / "scripts" / f"{nombre}.py")
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


trazabilidad = _cargar("generar_trazabilidad")
prompts = _cargar("generar_prompts")
archivador = _cargar("archivar_selladas")
SHA_FALSO = "a" * 40
# Enmienda posterior al sello (CTO, 2026-12-13): A2, A3 y A10 parten de TASKS.md tal como estaba en main al fusionar
# T-564 (PR #70), antes del archivado real; el estado vivo se vacía de selladas con el movimiento y las dejaría sin objeto.
INSTANTANEA = "d925fdf1269cac5ebf2ab84c3af5e7dd39fbe135"
SELLADAS_EN_INSTANTANEA = 91


def _ficha(identificador: str, ola: int, estado: str = "pendiente", depende_de: tuple[str, ...] = (),
           sellada_en: str | None = None, limites: bool = False) -> str:
    lineas = [
        f"### {identificador} — ficha de prueba {identificador}",
        "`¤tareas-glamping`",
        "```toml",
        f'id = "{identificador}"',
        f"ola = {ola}",
        "fase = 1",
        f'estado = "{estado}"',
        'sala = "pasillo_central"',
        'rol = "¤¤qa-engineer"',
        'requisitos = ["RF-GW-01"]',
        f"depende_de = {json.dumps(list(depende_de))}",
        "bloqueada_por = []",
        f'propiedad = ["scripts/prueba_{identificador.lower()}.py"]',
        'arbitro = "tests/test_archivo_tareas.py"',
    ]
    if sellada_en:
        lineas.append(f'sellada_en = "{sellada_en}"')
    if limites:
        lineas += ["[limites]", '"tests/test_x.py" = "solo una constante"']
    lineas += ["```", f"Entregables: los de {identificador}.", ""]
    return "\n".join(lineas)


def _tasks(*fichas: str) -> str:
    return "# TASKS de prueba\n`¤tareas-glamping`\n\n## Ola 5 — prueba\n\n" + "\n".join(fichas) + "\n---\n\n## Final\n\nTexto.\n"


def _archivo(*fichas_por_ola: tuple[int, str]) -> str:
    secciones = "".join(f"## Ola {ola}\n\n{ficha}\n" for ola, ficha in fichas_por_ola)
    return archivador.CABECERA + secciones + archivador.PIE


def _escribir(ruta: Path, texto: str) -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(texto.encode("utf-8"))
    return ruta


def _ids(texto: str) -> list[str]:
    return re.findall(r'^id = "([^"]+)"', texto, flags=re.M)


def _tasks_de_instantanea() -> str:
    salida = subprocess.run(
        ["git", "-C", str(RAIZ), "show", f"{INSTANTANEA}:governance/tareas/TASKS.md"], capture_output=True,
    )
    if salida.returncode != 0:
        pytest.fail(
            f"falta el commit {INSTANTANEA[:12]} (TASKS.md antes del archivado): la copia es superficial o no lo tiene; "
            f"haz git fetch --unshallow origin. git dijo: {salida.stderr.decode('utf-8', 'replace').strip()}"
        )
    return salida.stdout.decode("utf-8")


def _selladas(texto: str) -> list[str]:
    bloques = [tomllib.loads(b) for b in re.findall(r"```toml\n(.*?)```", texto, flags=re.S)]
    return [b["id"] for b in bloques if b.get("estado") == "sellada"]


def _copia_real(tmp_path: Path) -> tuple[Path, Path]:
    """Copia en tmp_path la instantánea de TASKS.md y un archivo de selladas vacío; exige que la instantánea tenga sus selladas."""
    texto = _tasks_de_instantanea()
    selladas = _selladas(texto)
    assert len(selladas) >= SELLADAS_EN_INSTANTANEA, f"la instantánea solo tiene {len(selladas)} selladas; se esperaban {SELLADAS_EN_INSTANTANEA}"
    tasks = _escribir(tmp_path / "TASKS.md", texto)
    archivo = _escribir(tmp_path / "archivo" / "SELLADAS.md", archivador.CABECERA + archivador.PIE)
    return tasks, archivo


def _archivar_en_disco(tasks: Path, archivo: Path) -> None:
    nuevo_tasks, nuevo_archivo = archivador.archivar(
        tasks.read_bytes().decode("utf-8"), archivo.read_bytes().decode("utf-8"), lambda _id: SHA_FALSO,
    )
    _escribir(tasks, nuevo_tasks)
    _escribir(archivo, nuevo_archivo)


# A1 (RQ-03)
def test_dependencia_resuelve_en_el_archivo(tmp_path: Path) -> None:
    tasks = _escribir(tmp_path / "TASKS.md", _tasks(_ficha("T-2", 2, depende_de=("T-1",))))
    archivo = _escribir(tmp_path / "SELLADAS.md", _archivo((1, _ficha("T-1", 1, "sellada", sellada_en="abc1234"))))
    bloques = trazabilidad.bloques_de_tareas((tasks, archivo))
    ids = {bloque["id"] for bloque in bloques}
    sin_resolver = [d for bloque in bloques for d in bloque["depende_de"] if d not in ids]
    assert {"T-1", "T-2"} <= ids, f"bloques_de_tareas no leyó el archivo: {sorted(ids)}"
    assert not sin_resolver, sin_resolver


# A2 (RQ-04)
def test_prompts_iguales_tras_archivar(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    tasks, archivo = _copia_real(tmp_path)
    original = prompts.tareas
    monkeypatch.setattr(prompts, "tareas", lambda fuentes=None: original((tasks, archivo)))
    antes = prompts.generar()
    _archivar_en_disco(tasks, archivo)
    despues = prompts.generar()
    esperados = len(re.findall(r"^### T-\d+ — ", _tasks_de_instantanea(), flags=re.M))
    assert len(antes) == esperados, f"la instantánea dio {len(antes)} prompts; tiene {esperados} fichas T-<n>"
    perdidos = sorted(set(antes) - set(despues))
    distintos = sorted(n for n in set(antes) & set(despues) if antes[n] != despues[n])
    assert not perdidos and not distintos and set(despues) == set(antes), f"perdidos {perdidos[:10]} (de {len(perdidos)}), distintos {distintos[:10]}"


# A3 (RQ-04)
def test_trazabilidad_igual_tras_archivar(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    tasks, archivo = _copia_real(tmp_path)
    original = trazabilidad.tareas_por_id
    monkeypatch.setattr(trazabilidad, "tareas_por_id", lambda fuentes=None: original((tasks, archivo)))
    antes = trazabilidad.construir()
    _archivar_en_disco(tasks, archivo)
    despues = trazabilidad.construir()
    distintas = [(a, d) for a, d in zip(antes.splitlines(), despues.splitlines()) if a != d]
    assert antes == despues, f"{len(distintas)} filas cambian; primeras: {distintas[:3]}"


# A4 (RQ-02)
def test_archivar_solo_selladas_con_sello() -> None:
    tasks = _tasks(_ficha("T-1", 5, "sellada"), _ficha("T-2", 5, "sellada"), _ficha("T-3", 5))
    sellos = {"T-1": "abc1234", "T-3": "def5678"}
    nuevo_tasks, nuevo_archivo = archivador.archivar(tasks, archivador.CABECERA + archivador.PIE, sellos.get)
    assert _ids(nuevo_archivo) == ["T-1"]
    assert 'sellada_en = "abc1234"' in nuevo_archivo
    assert _ids(nuevo_tasks) == ["T-2", "T-3"]


def _git(repo: Path, *argumentos: str) -> str:
    salida = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=prueba", "-c", "user.email=prueba@example.invalid", *argumentos],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    return salida.stdout.strip()


# A5a (RQ-02)
def test_archivo_rechaza_sello_fuera_de_main_y_vivas(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "base")
    en_main = _git(repo, "rev-parse", "HEAD")
    _git(repo, "update-ref", "refs/remotes/origin/main", en_main)
    _git(repo, "checkout", "-q", "-b", "rama-sin-fusionar")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "fuera de main")
    fuera = _git(repo, "rev-parse", "HEAD")
    texto = _archivo(
        (1, _ficha("T-1", 1, "sellada", sellada_en=fuera)),
        (2, _ficha("T-2", 2, "pendiente", sellada_en=en_main)),
        (3, _ficha("T-3", 3, "sellada", sellada_en=en_main)),
    )
    violaciones = archivador.validar_archivo(texto, archivador.ancestro_en_git(repo))
    assert len(violaciones) == 2, violaciones
    assert any(v.startswith("T-1:") for v in violaciones) and any(v.startswith("T-2:") for v in violaciones), violaciones


# A5b (RQ-01, RQ-02)
def test_arbol_real_conserva_tasks_y_archivo_valido() -> None:
    assert trazabilidad.TASKS == RAIZ / "governance" / "tareas" / "TASKS.md" and trazabilidad.TASKS.is_file()
    assert trazabilidad.ARCHIVO.is_file(), f"falta {trazabilidad.ARCHIVO}"
    texto = trazabilidad.ARCHIVO.read_bytes().decode("utf-8")
    assert texto.startswith(archivador.CABECERA), "el archivo de selladas no empieza por su cabecera"
    try:
        es_ancestro = archivador.ancestro_en_git(RAIZ)
    except RuntimeError as error:
        pytest.fail(str(error))
    assert archivador.validar_archivo(texto, es_ancestro) == []
    comunes = set(_ids(trazabilidad.TASKS.read_bytes().decode("utf-8"))) & set(_ids(texto))
    assert not comunes, f"ids en TASKS.md y en el archivo: {sorted(comunes)}"


# A6 (RQ-05)
def test_maximo_por_ola_cuenta_el_archivo(tmp_path: Path) -> None:
    tasks = _escribir(tmp_path / "TASKS.md", _tasks(*(_ficha(f"T-1{n}", 5) for n in range(1, 5))))
    archivo = _escribir(tmp_path / "SELLADAS.md", _archivo((5, _ficha("T-10", 5, "sellada", sellada_en="abc1234"))))
    del_ola = _por_ola(_tareas(fuentes=(tasks, archivo))).get(5, [])
    assert len(del_ola) == 5, f"_tareas() ve {len(del_ola)} fichas de la ola 5: {[t['id'] for t in del_ola]}"
    assert len(del_ola) > 4


# A7 (RQ-05)
def test_ids_de_tareas_incluye_el_archivo(tmp_path: Path) -> None:
    tasks = _escribir(tmp_path / "TASKS.md", _tasks(_ficha("T-1", 5)))
    archivo = _escribir(tmp_path / "SELLADAS.md", _archivo((3, _ficha("T-9", 3, "sellada", sellada_en="abc1234"))))
    ids = trazabilidad.ids_de_tareas((tasks, archivo))
    assert "T-9" in ids, ids


# A8 (R6)
def test_archivar_es_idempotente() -> None:
    tasks = _tasks(_ficha("T-1", 5, "sellada"), _ficha("T-2", 5, "sellada", limites=True), _ficha("T-3", 5))
    primera = archivador.archivar(tasks, archivador.CABECERA + archivador.PIE, lambda _id: "abc1234")
    assert archivador.archivar(*primera, lambda _id: "abc1234") == primera
    bloques = [tomllib.loads(b) for b in re.findall(r"```toml\n(.*?)```", primera[1], flags=re.S)]
    assert [b.get("sellada_en") for b in bloques] == ["abc1234", "abc1234"], "sellada_en debe quedar fuera de [limites]"
    ya_sellada = _tasks(_ficha("T-4", 5, "sellada", sellada_en="abc1234"))
    _, archivo = archivador.archivar(ya_sellada, archivador.CABECERA + archivador.PIE, lambda _id: "abc1234")
    assert archivo.count("sellada_en = ") == 1, "sellada_en duplicado en una ficha que ya lo tenía"


def _decision_resuelve(celda: str, es_ancestro) -> bool:
    adrs = re.findall(r"ADR-(\d{4})", celda)
    shas = re.findall(r"\b[0-9a-f]{7,40}\b", celda)
    if not adrs and not shas:
        return False
    return all(list((RAIZ / "docs" / "adr").glob(f"ADR-{n}-*.md")) for n in adrs) and all(es_ancestro(s) for s in shas)


def _tabla(seccion: str) -> tuple[list[str], list[list[str]]]:
    filas = [[c.strip() for c in linea.strip().strip("|").split("|")] for linea in seccion.splitlines() if linea.startswith("|")]
    assert filas, "sección sin tabla"
    return filas[0], [f for f in filas[1:] if not all(re.fullmatch(r":?-+:?", c) for c in f)]


# A9 (RQ-07)
def test_trampas_y_retirados_bien_formado() -> None:
    ruta = RAIZ / "docs" / "TRAMPAS_Y_RETIRADOS.md"
    assert ruta.is_file(), f"falta {ruta.relative_to(RAIZ).as_posix()}"
    es_ancestro = archivador.ancestro_en_git(RAIZ)
    assert not _decision_resuelve("ADR-9999", es_ancestro), "una Decisión con un ADR sin archivo no puede resolver"
    texto = ruta.read_bytes().decode("utf-8")
    titulos = re.findall(r"^## (.+)$", texto, flags=re.M)
    assert titulos == ["Trampas del entorno", "Retirado (no recrear)"], titulos
    trampas, retirado = re.split(r"^## .+$", texto, flags=re.M)[1:]
    cabecera, filas_trampas = _tabla(trampas)
    assert cabecera == ["Trampa", "Síntoma", "Qué hacer", "Aporta", "Fecha"], cabecera
    assert len(filas_trampas) >= 5, f"{len(filas_trampas)} trampas; el contenido inicial pide al menos 5"
    cabecera, filas_retirado = _tabla(retirado)
    assert cabecera == ["Qué", "Fecha", "Decisión", "En su lugar"], cabecera
    sin_resolver = [f[0] for f in filas_retirado if not _decision_resuelve(f[2], es_ancestro)]
    assert not sin_resolver, f"Decisión sin ADR existente ni sha de main: {sin_resolver}"
    decisiones = " ".join(f[2] for f in filas_retirado)
    assert "ADR-0007" in decisiones and "ADR-0003" in decisiones, "faltan la sala operaciones (ADR-0007) o las librerías no oficiales (ADR-0003)"


# A10 (RQ-04)
def test_check_no_escribe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    tasks, archivo = _copia_real(tmp_path)
    monkeypatch.setattr(archivador, "TASKS", tasks)
    monkeypatch.setattr(archivador, "ARCHIVO", archivo)
    antes = (tasks.read_bytes(), archivo.read_bytes())
    sellos = {identificador: "abc1234" for identificador in _selladas(tasks.read_bytes().decode("utf-8"))[:3]}
    assert len(sellos) == 3, sellos
    assert archivador.main(["--check"], sello=sellos.get) == 0
    assert re.search(r"\b3 fichas\b", capsys.readouterr().out)
    assert (tasks.read_bytes(), archivo.read_bytes()) == antes, "--check escribió en los archivos"


# A11 (R3)
def test_id_en_los_dos_archivos_es_error(tmp_path: Path) -> None:
    tasks = _escribir(tmp_path / "TASKS.md", _tasks(_ficha("T-7", 5)))
    archivo = _escribir(tmp_path / "SELLADAS.md", _archivo((5, _ficha("T-7", 5, "sellada", sellada_en="abc1234"))))
    try:
        trazabilidad.bloques_de_tareas((tasks, archivo))
    except ValueError as error:
        assert "T-7" in str(error), str(error)
    else:
        raise AssertionError("un id en TASKS.md y en el archivo tiene que dar ValueError con el id")


# A12 (R3)
def test_sin_archivo_lee_solo_tasks(tmp_path: Path) -> None:
    tasks = _escribir(tmp_path / "TASKS.md", _tasks(_ficha("T-1", 5), _ficha("T-2", 5)))
    ids = [b["id"] for b in trazabilidad.bloques_de_tareas((tasks, tmp_path / "no_existe" / "SELLADAS.md"))]
    assert ids == ["T-1", "T-2"]
