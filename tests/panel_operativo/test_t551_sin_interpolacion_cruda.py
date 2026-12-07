# ¤panel-operativo
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-551 A4 y A4b: guarda de fuente sobre todo lo que sirve el panel (features/panel_operativo/estaticos/).

La guarda lee el JavaScript con un lector mínimo de plantillas literales (cadenas, comentarios y ``${…}``
anidados) y comprueba R2, R4, R4b y R4c:

- toda interpolación de una plantilla es ``escaparHtml(…)``, una variable de R4 o un condicional cuyas ramas
  son literales o plantillas que cumplen lo mismo (recursivamente);
- excepciones de R4c: plantillas asignadas a ``textContent``, el argumento de ``getElementById`` y las URLs del
  BFF (``/panel/api/…``), donde cada dato va en ``encodeURIComponent(…)``;
- el lado derecho de ``.innerHTML =`` / ``+=`` es una plantilla, un literal o una variable de R4, sin ``+``;
- ninguna vía de R4b (``outerHTML``, ``insertAdjacentHTML``…) en ``estaticos/``;
- ningún atributo ``on…=`` dentro de una etiqueta y ``data-accion`` solo en ``button`` o ``a`` con ``href``.

``sw.js`` queda fuera de la regla de interpolaciones (no tiene DOM; el cuerpo de la notificación es texto), pero
R4b, R2 y la regla de ``innerHTML`` le aplican.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ESTATICOS = RAIZ / "features" / "panel_operativo" / "estaticos"
SIN_REGLA_DE_INTERPOLACION = {"sw.js"}

FRAGMENTOS_R4 = {"tarjetasHtml", "filas", "mensajesHtml", "listaHtml"}
VIAS_R4B = re.compile(
    r"\bouterHTML\b|\binsertAdjacentHTML\b|\bdocument\s*\.\s*writeln?\b|\bsrcdoc\b|\bcreateContextualFragment\b"
    r"|\bDOMParser\b|\beval\s*\(|\bnew\s+Function\b"
)
MANEJADOR_EN_LINEA = re.compile(r"<[a-zA-Z][^<>]*?\son[a-z]+\s*=", re.S)
ETIQUETA_CON_ACCION = re.compile(r"<([a-zA-Z][a-zA-Z0-9-]*)\b([^<>]*?)\bdata-accion\b([^<>]*)>", re.S)
PREFIJO_URL_BFF = "/panel/api/"


@dataclass
class Plantilla:
    inicio: int
    textos: list[str] = field(default_factory=list)
    expresiones: list[str] = field(default_factory=list)


def _fin_de_cadena(fuente: str, i: int) -> int:
    """``i`` apunta a la comilla de apertura; devuelve el índice siguiente a la de cierre."""
    comilla = fuente[i]
    j = i + 1
    while j < len(fuente):
        if fuente[j] == "\\":
            j += 2
            continue
        if fuente[j] == comilla:
            return j + 1
        j += 1
    raise AssertionError(f"cadena sin cerrar en la posición {i}")


_ANTES_DE_REGEX = set("(,=:[!&|?{};+-*%<>~^")


def _es_inicio_de_regex(fuente: str, i: int) -> bool:
    """Una «/» que no abre comentario empieza una expresión regular si lo anterior no es un valor."""
    j = i - 1
    while j >= 0 and fuente[j] in " \t\r\n":
        j -= 1
    if j < 0 or fuente[j] in _ANTES_DE_REGEX:
        return True
    return bool(re.search(r"\b(return|typeof|case|in|of|void)$", fuente[: j + 1]))


def _fin_de_regex(fuente: str, i: int) -> int:
    """``i`` apunta a la «/» de apertura; devuelve el índice siguiente a las banderas."""
    j = i + 1
    en_clase = False
    while j < len(fuente):
        c = fuente[j]
        if c == "\\":
            j += 2
            continue
        if c == "\n":
            break
        if c == "[":
            en_clase = True
        elif c == "]":
            en_clase = False
        elif c == "/" and not en_clase:
            j += 1
            while j < len(fuente) and fuente[j].isalpha():
                j += 1
            return j
        j += 1
    raise AssertionError(f"expresión regular sin cerrar en la posición {i}")


def _leer_plantilla(fuente: str, i: int, encontradas: list[Plantilla]) -> int:
    """``i`` apunta al acento grave de apertura; registra la plantilla y las anidadas; devuelve el fin."""
    plantilla = Plantilla(inicio=i)
    encontradas.append(plantilla)
    j = i + 1
    texto = []
    while j < len(fuente):
        c = fuente[j]
        if c == "\\":
            texto.append(fuente[j : j + 2])
            j += 2
            continue
        if c == "`":
            plantilla.textos.append("".join(texto))
            return j + 1
        if c == "$" and fuente[j + 1 : j + 2] == "{":
            plantilla.textos.append("".join(texto))
            texto = []
            fin = _fin_de_codigo(fuente, j + 2, encontradas, hasta="}")
            plantilla.expresiones.append(fuente[j + 2 : fin])
            j = fin + 1
            continue
        texto.append(c)
        j += 1
    raise AssertionError(f"plantilla sin cerrar en la posición {i}")


def _fin_de_codigo(fuente: str, i: int, encontradas: list[Plantilla], hasta: str | None = None) -> int:
    """Recorre código desde ``i``. Con ``hasta='}'`` devuelve el índice de la llave que cierra el ``${``."""
    profundidad = 0
    j = i
    while j < len(fuente):
        c = fuente[j]
        if c in "'\"":
            j = _fin_de_cadena(fuente, j)
            continue
        if c == "`":
            j = _leer_plantilla(fuente, j, encontradas)
            continue
        if fuente.startswith("//", j):
            salto = fuente.find("\n", j)
            j = len(fuente) if salto < 0 else salto
            continue
        if fuente.startswith("/*", j):
            j = fuente.index("*/", j) + 2
            continue
        if c == "/" and _es_inicio_de_regex(fuente, j):
            j = _fin_de_regex(fuente, j)
            continue
        if c == "{":
            profundidad += 1
        elif c == "}":
            if hasta == "}" and profundidad == 0:
                return j
            profundidad -= 1
        j += 1
    if hasta:
        raise AssertionError(f"interpolación sin cerrar en la posición {i}")
    return j


def plantillas_de(fuente: str) -> list[Plantilla]:
    encontradas: list[Plantilla] = []
    _fin_de_codigo(fuente, 0, encontradas)
    return encontradas


def _partir_al_nivel_superior(expresion: str, separador: str) -> int:
    """Índice del primer ``separador`` fuera de paréntesis, corchetes, llaves, cadenas y plantillas; -1 si no hay."""
    profundidad = 0
    j = 0
    while j < len(expresion):
        c = expresion[j]
        if c in "'\"":
            j = _fin_de_cadena(expresion, j)
            continue
        if c == "`":
            j = _leer_plantilla(expresion, j, [])
            continue
        if c in "([{":
            profundidad += 1
        elif c in ")]}":
            profundidad -= 1
        elif profundidad == 0 and expresion.startswith(separador, j):
            if separador == "?" and expresion[j + 1 : j + 2] in ("?", "."):
                j += 2
                continue
            return j
        j += 1
    return -1


def _llamada_completa(expresion: str, funcion: str) -> bool:
    """``expresion`` es exactamente ``funcion(…)`` con los paréntesis equilibrados de punta a punta."""
    if not re.match(rf"^{funcion}\s*\(", expresion) or not expresion.endswith(")"):
        return False
    abre = expresion.index("(")
    profundidad = 0
    j = abre
    while j < len(expresion):
        c = expresion[j]
        if c in "'\"":
            j = _fin_de_cadena(expresion, j)
            continue
        if c == "`":
            j = _leer_plantilla(expresion, j, [])
            continue
        if c == "(":
            profundidad += 1
        elif c == ")":
            profundidad -= 1
            if profundidad == 0:
                return j == len(expresion) - 1
        j += 1
    return False


def _es_literal(expresion: str) -> bool:
    return bool(expresion) and expresion[0] in "'\"" and _fin_de_cadena(expresion, 0) == len(expresion)


def _es_plantilla_sola(expresion: str) -> bool:
    return bool(expresion) and expresion[0] == "`" and _leer_plantilla(expresion, 0, []) == len(expresion)


def interpolacion_segura(expresion: str) -> bool:
    """R1, R4 y la recursión de R4c sobre una interpolación de una plantilla que cae en HTML."""
    e = expresion.strip()
    while e.startswith("(") and e.endswith(")") and _llamada_completa("x" + e, "x"):
        e = e[1:-1].strip()
    if _llamada_completa(e, "escaparHtml") or e in FRAGMENTOS_R4:
        return True
    pregunta = _partir_al_nivel_superior(e, "?")
    if pregunta < 0:
        return False
    resto = e[pregunta + 1 :]
    dos_puntos = _partir_al_nivel_superior(resto, ":")
    if dos_puntos < 0:
        return False
    return all(_rama_segura(rama.strip()) for rama in (resto[:dos_puntos], resto[dos_puntos + 1 :]))


def _rama_segura(rama: str) -> bool:
    if _es_literal(rama):
        return True
    if _es_plantilla_sola(rama):
        anidadas: list[Plantilla] = []
        _leer_plantilla(rama, 0, anidadas)
        return all(interpolacion_segura(x) for x in anidadas[0].expresiones)
    return interpolacion_segura(rama)


def _destino(fuente: str, plantilla: Plantilla) -> str:
    """Lo que precede a la plantilla en la misma sentencia: decide si es una excepción de R4c."""
    previo = fuente[max(0, plantilla.inicio - 200) : plantilla.inicio]
    if re.search(r"\.textContent\s*=\s*$", previo):
        return "textContent"
    if re.search(r"getElementById\(\s*$", previo):
        return "getElementById"
    if plantilla.textos and plantilla.textos[0].startswith(PREFIJO_URL_BFF):
        return "url"
    return "html"


def violaciones_de_interpolacion(fuente: str, nombre: str = "app.js") -> list[str]:
    errores = []
    for plantilla in plantillas_de(fuente):
        destino = _destino(fuente, plantilla)
        linea = fuente.count("\n", 0, plantilla.inicio) + 1
        for expresion in plantilla.expresiones:
            if destino in ("textContent", "getElementById"):
                continue
            if destino == "url":
                if not _llamada_completa(expresion.strip(), "encodeURIComponent"):
                    errores.append(f"{nombre}:{linea}: URL del BFF con ${{{expresion.strip()}}} sin encodeURIComponent")
                continue
            if not interpolacion_segura(expresion):
                errores.append(f"{nombre}:{linea}: interpolación cruda ${{{' '.join(expresion.split())[:80]}}}")
    return errores


def violaciones_de_inner_html(fuente: str, nombre: str = "app.js") -> list[str]:
    errores = []
    for asignacion in re.finditer(r"\.innerHTML\s*\+?=(?!=)\s*", fuente):
        j = asignacion.end()
        linea = fuente.count("\n", 0, asignacion.start()) + 1
        if fuente[j] == "`":
            fin = _leer_plantilla(fuente, j, [])
        elif fuente[j] in "'\"":
            fin = _fin_de_cadena(fuente, j)
        else:
            identificador = re.match(r"[A-Za-z_$][\w$]*", fuente[j:])
            if not identificador or identificador.group(0) not in FRAGMENTOS_R4:
                errores.append(f"{nombre}:{linea}: innerHTML recibe algo que no es plantilla, literal ni fragmento de R4")
                continue
            fin = j + identificador.end()
        siguiente = re.match(r"\s*(.)", fuente[fin:], re.S)
        if siguiente and siguiente.group(1) == "+":
            errores.append(f"{nombre}:{linea}: innerHTML con concatenación")
    return errores


def violaciones_de_marcado(fuente: str, nombre: str) -> list[str]:
    errores = []
    for vias in VIAS_R4B.finditer(fuente):
        errores.append(f"{nombre}:{fuente.count(chr(10), 0, vias.start()) + 1}: vía de R4b «{vias.group(0)}»")
    for manejador in MANEJADOR_EN_LINEA.finditer(fuente):
        errores.append(f"{nombre}:{fuente.count(chr(10), 0, manejador.start()) + 1}: manejador en línea")
    for etiqueta in ETIQUETA_CON_ACCION.finditer(fuente):
        nombre_etiqueta = etiqueta.group(1).lower()
        atributos = etiqueta.group(2) + etiqueta.group(3)
        if nombre_etiqueta == "button" or (nombre_etiqueta == "a" and re.search(r"\shref\s*=", atributos)):
            continue
        linea = fuente.count("\n", 0, etiqueta.start()) + 1
        errores.append(f"{nombre}:{linea}: data-accion en <{nombre_etiqueta}>, que no es button ni a con href")
    return errores


def _servidos() -> list[Path]:
    archivos = sorted(ESTATICOS.glob("*.js")) + sorted(ESTATICOS.glob("*.html"))
    assert any(p.name == "app.js" for p in archivos) and any(p.name == "index.html" for p in archivos), archivos
    return archivos


def test_r1_r2_guarda_de_fuente() -> None:
    errores: list[str] = []
    for archivo in _servidos():
        fuente = archivo.read_text(encoding="utf-8")
        errores += violaciones_de_marcado(fuente, archivo.name)
        if archivo.suffix == ".js":
            errores += violaciones_de_inner_html(fuente, archivo.name)
            if archivo.name not in SIN_REGLA_DE_INTERPOLACION:
                errores += violaciones_de_interpolacion(fuente, archivo.name)
    assert errores == [], f"{len(errores)} violaciones de T-551:\n" + "\n".join(errores)


def test_r4c_excepciones() -> None:
    # La guarda acepta el código correcto de R4c…
    correcto = (
        "const t = String(v).replace(/'/g, '&#39;').replace(/`/g, '&#96;').replace(/\"/g, '&quot;');\n"
        "await apiFetch(`/panel/api/handoffs/${encodeURIComponent(id)}/tomar`, { method: 'POST' });\n"
        "etiqueta.textContent = `${sesionActiva.rol.toUpperCase()} (${sesionActiva.usuario_id.substring(0, 8)})`;\n"
        "const nota = document.getElementById(`nota-${id}`);\n"
        "contenedor.innerHTML = `<div>${error ? `<p class=\"alerta\">${escaparHtml(error)}</p>` : ''}${filas}</div>`;\n"
    )
    assert violaciones_de_interpolacion(correcto) == [], violaciones_de_interpolacion(correcto)
    assert violaciones_de_inner_html(correcto) == [], violaciones_de_inner_html(correcto)
    # …y rechaza una URL con el id sin codificar, una rama cruda y la concatenación.
    assert violaciones_de_interpolacion("apiFetch(`/panel/api/handoffs/${id}/tomar`);"), "aceptó un ${id} sin codificar"
    assert violaciones_de_interpolacion("c.innerHTML = `${ok ? `<b>${dato}</b>` : ''}`;"), "aceptó una rama cruda"
    assert violaciones_de_inner_html("c.innerHTML = '<div>' + err.message + '</div>';"), "aceptó una concatenación"

    # En app.js, toda URL del BFF con datos los codifica, y están las cinco llamadas con id de R4c.
    fuente = (ESTATICOS / "app.js").read_text(encoding="utf-8")
    urls = [p for p in plantillas_de(fuente) if p.textos and p.textos[0].startswith(PREFIJO_URL_BFF) and p.expresiones]
    finales = sorted(p.textos[-1] for p in urls)
    assert finales == sorted(["/tomar", "", "/responder", "/devolver", "/resolver"]), f"llamadas con id: {finales}"
    crudas = [e for p in urls for e in p.expresiones if not _llamada_completa(e.strip(), "encodeURIComponent")]
    assert crudas == [], f"ids en la URL sin encodeURIComponent: {crudas}"
