# ¤infra-hibrida
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-500: el respaldo falla cerrado (RNF-15). Pruebas estáticas: no ejecutan los guiones."""
from __future__ import annotations

import re
from pathlib import Path

BACKUPS = Path(__file__).resolve().parents[1] / "infra" / "backups"
GUIONES = ("backup.sh", "restaurar.sh")
SALIDA_CON_ERROR = re.compile(r"\bexit\s+[1-9]")


# ¤infra-hibrida
def _lineas(nombre: str) -> list[str]:
    """Líneas del guion sin comentarios y con las continuaciones unidas."""
    texto = (BACKUPS / nombre).read_text(encoding="utf-8").replace("\\\n", " ")
    return [linea.strip() for linea in texto.splitlines() if not linea.strip().startswith("#")]


# ¤infra-hibrida
def _bloque(lineas: list[str], inicio: int) -> str:
    """La sentencia que empieza en ``inicio``: un ``if``, un grupo ``{ }`` o una sola línea."""
    primera = lineas[inicio]
    if re.match(r"(el)?if\b", primera) and not re.search(r"\bfi\b", primera):
        cierre = r"^fi\b"
    elif primera.endswith("{"):
        cierre = r"^\}"
    else:
        return primera
    for fin in range(inicio + 1, len(lineas)):
        if re.match(cierre, lineas[fin]):
            return "\n".join(lineas[inicio : fin + 1])
    return "\n".join(lineas[inicio:])


# ¤infra-hibrida
def _guarda(lineas: list[str], condicion: str) -> int | None:
    """Índice de la primera comprobación que cumple ``condicion`` y sale con error."""
    for indice, linea in enumerate(lineas):
        if re.search(condicion, linea):
            if ":?" in linea or SALIDA_CON_ERROR.search(_bloque(lineas, indice)):
                return indice
    return None


# ¤infra-hibrida
def _primera_orden(lineas: list[str], ordenes: str) -> int:
    patron = re.compile(rf"^(?:if\s+!?\s*)?(?:{ordenes})\b")
    return next((i for i, linea in enumerate(lineas) if patron.match(linea)), len(lineas))


# ¤infra-hibrida
def _falta(nombre: str) -> str:
    return rf"-z\s+\"?\$\{{?{nombre}\b|\$\{{{nombre}:\?"


# ¤infra-hibrida
def _sin_orden(nombre: str) -> str:
    return rf"!\s*command\s+-v\s+{nombre}\b|command\s+-v\s+{nombre}\b[^|]*\|\|"


# ¤infra-hibrida
def test_r1_sin_defecto() -> None:
    for nombre in GUIONES:
        for linea in _lineas(nombre):
            if "BACKUP_ENCRYPTION_KEY" in linea or "CLAVE" in linea:
                hallado = re.search(r":[-=](?![}$\"'])[^}]+", linea)
                assert hallado is None, f"{nombre}: la clave tiene un valor por defecto"


# ¤infra-hibrida
def test_r1_clave_vacia() -> None:
    for nombre in GUIONES:
        lineas = _lineas(nombre)
        guarda = _guarda(lineas, _falta("CLAVE"))
        assert guarda is not None, f"{nombre}: no comprueba que la clave esté vacía ni sale con error"
        assert guarda < _primera_orden(lineas, "mkdir|pg_dump|openssl"), f"{nombre}: comprueba tarde"


# ¤infra-hibrida
def test_r2_requisitos() -> None:
    lineas = _lineas("backup.sh")
    assert _guarda(lineas, _sin_orden("pg_dump")) is not None, "no falla sin pg_dump"
    assert _guarda(lineas, _falta("DATABASE_URL")) is not None, "no falla sin DATABASE_URL"
    assert any(re.match(r"set\s+-\w*e", linea) for linea in lineas), "un fallo de pg_dump no detiene"


# ¤infra-hibrida
def test_r3_sin_sintetico() -> None:
    for nombre in GUIONES:
        texto = (BACKUPS / nombre).read_text(encoding="utf-8").casefold()
        for prohibido in ("select 1", "sintético", "sintetico"):
            assert prohibido not in texto, f"{nombre}: contiene {prohibido!r}"


# ¤infra-hibrida
def test_r4_clave_por_entorno() -> None:
    for nombre in GUIONES:
        texto = "\n".join(_lineas(nombre))
        assert "-pass env:" in texto, f"{nombre}: la clave no llega por el entorno"
        assert not re.search(r"\bpass:", texto), f"{nombre}: la clave va como argumento"


# ¤infra-hibrida
def test_r5_limpieza() -> None:
    for nombre, opcion in (("backup.sh", "-in"), ("restaurar.sh", "-out")):
        lineas = _lineas(nombre)
        cifrado = next((linea for linea in lineas if linea.startswith("openssl ")), "")
        claro = re.search(rf"\s{opcion}\s+\"?\$\{{?(\w+)", cifrado)
        assert claro, f"{nombre}: no se reconoce el archivo en claro"
        trampa = next((linea for linea in lineas if re.match(r"trap\s.*\bEXIT\b", linea)), None)
        assert trampa, f"{nombre}: no hay trap de salida"
        cuerpo = trampa
        for indice, linea in enumerate(lineas):
            funcion = re.match(r"(?:function\s+)?(\w+)\s*\(\)\s*\{", linea)
            if funcion and re.search(rf"\b{funcion.group(1)}\b", trampa):
                cuerpo += "\n" + _bloque(lineas, indice)
        assert re.search(rf"\brm\b[^\n;]*\$\{{?{claro.group(1)}\b", cuerpo), f"{nombre}: no borra el claro"
        mascara = next((i for i, linea in enumerate(lineas) if linea == "umask 077"), None)
        assert mascara is not None, f"{nombre}: falta umask 077"
        assert mascara < _primera_orden(lineas, "pg_dump|openssl"), f"{nombre}: umask llega tarde"


# ¤infra-hibrida
def test_r6_sin_secretos() -> None:
    secreto = re.compile(r"\$\{?(CLAVE|BACKUP_ENCRYPTION_KEY|DATABASE_URL|2)(?![\w])")
    for nombre in GUIONES:
        for linea in _lineas(nombre):
            for mensaje in re.findall(r"\b(?:echo|printf)\b[^;|}]*(?:\$\{[^}]*\}[^;|}]*)*", linea):
                assert not secreto.search(mensaje), f"{nombre}: un mensaje imprime un secreto"


# ¤infra-hibrida
def test_r7_procedimiento() -> None:
    readme = (BACKUPS / "README.md").read_text(encoding="utf-8")
    secciones = [" ".join(s.split()).casefold() for s in re.split(r"(?m)^## ", readme)[1:]]
    palabras = ("localizar", "borrar", "volver a cifrar", "secret manager", "restaura", "historial")
    assert any(all(p in s for p in palabras) for s in secciones), "falta la sección del procedimiento"


# ¤infra-hibrida
def test_r8_sin_exito_fingido() -> None:
    lineas = _lineas("restaurar.sh")
    descifrado = _primera_orden(lineas, "openssl")
    for condicion in (_sin_orden("psql"), _falta("DATABASE_URL")):
        guarda = _guarda(lineas, condicion)
        assert guarda is not None and guarda < descifrado, "no comprueba psql y DATABASE_URL antes"
    restaura = [i for i, linea in enumerate(lineas) if re.match(r"(?:if\s+!?\s*)?psql\s", linea)]
    assert len(restaura) == 1, "debe haber una sola llamada a psql"
    assert "ON_ERROR_STOP=1" in lineas[restaura[0]], "psql sigue tras un error"
    abiertos = 0
    for linea in lineas[: restaura[0]]:
        abiertos += bool(re.match(r"if\b", linea)) - bool(re.search(r"(?:^|;\s*)fi\b", linea))
    assert abiertos == 0, "la restauración es opcional: hay una rama que no restaura"
    exitos = [i for i, linea in enumerate(lineas) if linea.startswith("echo") and "[OK]" in linea]
    assert exitos and min(exitos) > restaura[0], "anuncia éxito antes de restaurar"


# ¤infra-hibrida
def test_r9_busqueda() -> None:
    readme = " ".join((BACKUPS / "README.md").read_text(encoding="utf-8").split())
    for literal in ("2026-12-02", "dump_glamping", "Cloud SQL", "no se hallaron", "Docker no se revisó"):
        assert literal in readme, f"el README no registra {literal!r}"


# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
