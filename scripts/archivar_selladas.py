# ¤tareas-glamping
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Pasa las fichas selladas con sello comprobable de governance/tareas/TASKS.md a governance/tareas/archivo/SELLADAS.md.

T-564 (docs/spec/tareas/T-564.md). TASKS.md conserva su ruta y sigue siendo el backlog vivo. Una ficha pasa al archivo
solo si su bloque dice `estado = "sellada"` y `sello(id)` da el sha del commit de main que la selló; ese sha queda en la
ficha archivada como `sellada_en`. Con --check informa cuántas fichas movería y no escribe nada.
"""
from __future__ import annotations

import re
import subprocess
import sys
import tomllib
from collections.abc import Callable
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TASKS = RAIZ / "governance" / "tareas" / "TASKS.md"
ARCHIVO = RAIZ / "governance" / "tareas" / "archivo" / "SELLADAS.md"
CABECERA = """# Archivo de fichas selladas
`¤tareas-glamping`

> Fichas que salieron de [`TASKS.md`](../TASKS.md) porque están selladas y su sello se comprueba: `estado = "sellada"` y `sellada_en`, el sha del commit de `main` que las selló. Las mueve `scripts/archivar_selladas.py` sin cambiar su texto, salvo la línea `sellada_en`. `TASKS.md` sigue siendo el backlog vivo; los lectores de fichas consultan los dos archivos. No se edita a mano.

"""
PIE = """## Fin del archivo

`¤tareas-glamping/`

---

© 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""
PATRON_SHA = re.compile(r"[0-9a-f]{7,40}")


# ¤tareas-glamping
def _bloque_toml(lineas: list[str]) -> tuple[int, int] | None:
    """Índices de la línea ```toml y de su cierre dentro de una ficha, o None."""
    for inicio, linea in enumerate(lineas):
        if linea == "```toml":
            for fin in range(inicio + 1, len(lineas)):
                if lineas[fin] == "```":
                    return inicio, fin
    return None


# ¤tareas-glamping
def _datos(lineas: list[str]) -> dict | None:
    limites = _bloque_toml(lineas)
    if limites is None:
        return None
    datos = tomllib.loads("\n".join(lineas[limites[0] + 1:limites[1]]) + "\n")
    return datos if "id" in datos else None


# ¤tareas-glamping
def _con_sello(lineas: list[str], sha: str) -> list[str]:
    """La ficha con `sellada_en` al final de su bloque toml, antes de la primera tabla (`[limites]`) si la hay."""
    inicio, fin = _bloque_toml(lineas)  # type: ignore[misc]
    if any(linea.startswith("sellada_en = ") for linea in lineas[inicio + 1:fin]):
        return list(lineas)
    destino = next((i for i in range(inicio + 1, fin) if lineas[i].startswith("[")), fin)
    return [*lineas[:destino], f'sellada_en = "{sha}"', *lineas[destino:]]


# ¤tareas-glamping
def _secciones(lineas: list[str]) -> list[tuple[int, int]]:
    """Tramos [inicio, fin) de cada `## ` hasta el siguiente `## ` o el final."""
    inicios = [i for i, linea in enumerate(lineas) if linea.startswith("## ")]
    return [(inicio, inicios[n + 1] if n + 1 < len(inicios) else len(lineas)) for n, inicio in enumerate(inicios)]


# ¤tareas-glamping
def _fichas(lineas: list[str], desde: int, hasta: int) -> list[tuple[int, int]]:
    """Tramos [inicio, fin) del texto de cada ficha `### ` con bloque toml, sin las líneas en blanco ni `---` finales."""
    resultado: list[tuple[int, int]] = []
    titulos = [i for i in range(desde, hasta) if lineas[i].startswith("### ")]
    for n, inicio in enumerate(titulos):
        fin = titulos[n + 1] if n + 1 < len(titulos) else hasta
        while fin > inicio + 1 and lineas[fin - 1].strip() in ("", "---"):
            fin -= 1
        if _datos(lineas[inicio:fin]) is not None:
            resultado.append((inicio, fin))
    return resultado


# ¤tareas-glamping
def _leer_archivo(archivo: str) -> tuple[str, dict[int, list[str]], dict[int, list[str]]]:
    """Separa el archivo en cabecera, introducciones por ola y fichas por ola (texto de cada ficha, sin espacios finales)."""
    lineas = archivo.split("\n")
    secciones = _secciones(lineas)
    cabecera = "\n".join(lineas[:secciones[0][0]]) if secciones else archivo
    intros: dict[int, list[str]] = {}
    fichas: dict[int, list[str]] = {}
    for inicio, fin in secciones:
        ola = re.fullmatch(r"## Ola (\d+)", lineas[inicio])
        if not ola:
            continue
        numero = int(ola.group(1))
        propias = _fichas(lineas, inicio + 1, fin)
        primera = propias[0][0] if propias else fin
        intro = "\n".join(lineas[inicio + 1:primera]).strip()
        if intro:
            intros.setdefault(numero, []).append(intro)
        fichas.setdefault(numero, []).extend("\n".join(lineas[a:b]) for a, b in propias)
    return cabecera.rstrip("\n") + "\n\n", intros, fichas


# ¤tareas-glamping
def _escribir_archivo(cabecera: str, intros: dict[int, list[str]], fichas: dict[int, list[str]]) -> str:
    partes = [cabecera]
    for ola in sorted(set(intros) | set(fichas)):
        bloques = [*intros.get(ola, []), *fichas.get(ola, [])]
        partes.append(f"## Ola {ola}\n\n" + "\n\n".join(bloques) + "\n\n")
    partes.append(PIE)
    return "".join(partes)


# ¤tareas-glamping
def archivar(tasks: str, archivo: str, sello: Callable[[str], str | None]) -> tuple[str, str]:
    """Devuelve (tasks_nuevo, archivo_nuevo). `sello(id)` da el sha del commit de sellado, o None."""
    lineas = tasks.split("\n")
    quitar: set[int] = set()
    cabecera, intros, fichas = _leer_archivo(archivo)
    for inicio_seccion, fin_seccion in _secciones(lineas):
        propias = _fichas(lineas, inicio_seccion + 1, fin_seccion)
        movidas = 0
        for inicio, fin in propias:
            datos = _datos(lineas[inicio:fin])
            sha = sello(datos["id"]) if datos.get("estado") == "sellada" else None  # type: ignore[union-attr]
            if not sha:
                continue
            fichas.setdefault(int(datos["ola"]), []).append("\n".join(_con_sello(lineas[inicio:fin], sha)))  # type: ignore[index]
            movidas += 1
            antes = inicio
            while antes > inicio_seccion + 1 and lineas[antes - 1].strip() == "":
                antes -= 1
            quitar.update(range(antes, fin))
        if propias and movidas == len(propias):
            intro = "\n".join(lineas[inicio_seccion + 1:propias[0][0]]).strip()
            ola = min(int(_datos(lineas[a:b])["ola"]) for a, b in propias)  # type: ignore[index]
            texto = f"Sección original de `TASKS.md`: «{lineas[inicio_seccion].removeprefix('## ')}»."
            intros.setdefault(ola, []).append(f"{texto}\n\n{intro}" if intro else texto)
            quitar.update(range(inicio_seccion, fin_seccion))
    tasks_nuevo = "\n".join(linea for i, linea in enumerate(lineas) if i not in quitar)
    return tasks_nuevo, _escribir_archivo(cabecera, intros, fichas)


# ¤tareas-glamping
def sello_en_git(raiz: Path) -> Callable[[str], str | None]:
    """sello(id): el primer commit de origin/main que puso `estado = "sellada"` en el bloque de esa ficha, o None."""
    def sello(identificador: str) -> str | None:
        rango = f'/^id = "{identificador}"/,+4:governance/tareas/TASKS.md'
        salida = subprocess.run(
            ["git", "-C", str(raiz), "log", "origin/main", "--format=commit %H", "-L", rango],
            capture_output=True, text=True, encoding="utf-8",
        )
        if salida.returncode != 0:
            return None
        commit = encontrado = None
        for linea in salida.stdout.splitlines():
            if linea.startswith("commit "):
                commit = linea.split()[1]
            elif linea.strip() == '+estado = "sellada"' and commit:
                encontrado = commit
        return encontrado
    return sello


# ¤tareas-glamping
def ancestro_en_git(raiz: Path) -> Callable[[str], bool]:
    """es_ancestro(sha): True si el commit es ancestro de origin/main. Sin la referencia origin/main, falla con un mensaje."""
    referencia = subprocess.run(["git", "-C", str(raiz), "rev-parse", "--verify", "--quiet", "origin/main"], capture_output=True)
    if referencia.returncode != 0:
        raise RuntimeError(f"{raiz} no tiene la referencia origin/main: haz git fetch antes de validar el archivo")

    def es_ancestro(sha: str) -> bool:
        return subprocess.run(["git", "-C", str(raiz), "merge-base", "--is-ancestor", sha, "origin/main"], capture_output=True).returncode == 0
    return es_ancestro


# ¤tareas-glamping
def validar_archivo(texto: str, es_ancestro: Callable[[str], bool]) -> list[str]:
    """Una violación por ficha del archivo que no es sellada o cuyo `sellada_en` no es un sha ancestro de origin/main."""
    violaciones: list[str] = []
    for bloque in re.findall(r"```toml\n(.*?)```", texto, flags=re.S):
        datos = tomllib.loads(bloque)
        identificador = datos.get("id", "<sin id>")
        sha = datos.get("sellada_en", "")
        if datos.get("estado") != "sellada":
            violaciones.append(f"{identificador}: estado {datos.get('estado')!r}, no sellada")
        elif not PATRON_SHA.fullmatch(str(sha)):
            violaciones.append(f"{identificador}: sellada_en {sha!r} no es un sha de 7 a 40 caracteres hexadecimales")
        elif not es_ancestro(sha):
            violaciones.append(f"{identificador}: sellada_en {sha} no es ancestro de origin/main")
    return violaciones


# ¤tareas-glamping
def _ids(texto: str) -> list[str]:
    return re.findall(r'^id = "([^"]+)"', texto, flags=re.M)


# ¤tareas-glamping
def main(argv: list[str] | None = None, sello: Callable[[str], str | None] | None = None) -> int:
    """sello=None usa sello_en_git(RAIZ); las pruebas inyectan uno falso. --check: informa y no escribe."""
    argumentos = sys.argv[1:] if argv is None else argv
    sello = sello or sello_en_git(RAIZ)
    tasks = TASKS.read_bytes().decode("utf-8")
    archivo = ARCHIVO.read_bytes().decode("utf-8") if ARCHIVO.exists() else CABECERA + PIE
    tasks_nuevo, archivo_nuevo = archivar(tasks, archivo, sello)
    movidas = len(_ids(archivo_nuevo)) - len(_ids(archivo))
    print(f"{movidas} fichas selladas con sello pasan a {ARCHIVO.relative_to(RAIZ).as_posix() if ARCHIVO.is_relative_to(RAIZ) else ARCHIVO}")
    if "--check" in argumentos:
        return 0
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    TASKS.write_bytes(tasks_nuevo.encode("utf-8"))
    ARCHIVO.write_bytes(archivo_nuevo.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
