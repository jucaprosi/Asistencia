# ¤web-huespedes
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Árbitro de T-418 (RF-WEB-01): contraste AA del token `--aviso` de la web pública.

Lee `base.html` y `docs/FRONTEND.md` como texto, sin importar código de las salas,
y calcula el contraste con la fórmula de luminancia relativa de WCAG 2.1.
"""
from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent.parent
RUTA_TEMPLATES = RAIZ / "features" / "web_huespedes" / "templates"
RUTA_BASE = RUTA_TEMPLATES / "base.html"
RUTA_FRONTEND = RAIZ / "docs" / "FRONTEND.md"

MARCA_OSCURO = "prefers-color-scheme: dark"
AVISO_OSCURO = "#FFB74D"
AVISO_ANTERIOR = "#B26A00"
CONTRASTE_MINIMO_AA = 4.5


# ¤web-huespedes
def _bloques_de_tema() -> tuple[str, str]:
    """Devuelve (claro, oscuro) de base.html, sin comentarios CSS."""
    texto = re.sub(r"/\*.*?\*/", "", RUTA_BASE.read_text(encoding="utf-8"), flags=re.DOTALL)
    partes = texto.split(MARCA_OSCURO)
    assert len(partes) == 2, f"base.html debe tener un solo bloque '{MARCA_OSCURO}'"
    return partes[0], partes[1]


# ¤web-huespedes
def _declaraciones(bloque: str, token: str) -> list[str]:
    """Valores declarados para el token en el bloque, en orden de aparición."""
    return [v.strip() for v in re.findall(rf"{re.escape(token)}\s*:\s*([^;}}]*)", bloque)]


# ¤web-huespedes
def _valor_vigente(bloque: str, token: str) -> str:
    """Valor que gana por la cascada (la última declaración), en mayúsculas."""
    valores = _declaraciones(bloque, token)
    assert valores, f"base.html no declara {token} en el bloque esperado"
    return valores[-1].upper()


# ¤web-huespedes
def _fila_aviso_de_frontend() -> tuple[str, str]:
    """Devuelve (claro, oscuro) de la fila `--aviso` de la tabla de tokens."""
    filas = [
        [celda.strip().strip("`").upper() for celda in linea.strip().strip("|").split("|")]
        for linea in RUTA_FRONTEND.read_text(encoding="utf-8").splitlines()
        if re.match(r"\|\s*`--aviso`\s*\|", linea)
    ]
    assert len(filas) == 1, f"FRONTEND.md debe tener una sola fila `--aviso`, hay {len(filas)}"
    assert len(filas[0]) >= 3, "la fila `--aviso` debe traer las columnas claro y oscuro"
    return filas[0][1], filas[0][2]


# ¤web-huespedes
def _luminancia(color: str) -> float:
    """Luminancia relativa de WCAG 2.1 para un color #RRGGBB."""
    assert re.fullmatch(r"#[0-9A-Fa-f]{6}", color), f"color no es #RRGGBB: {color!r}"
    canales = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in canales]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


# ¤web-huespedes
def _contraste(uno: str, otro: str) -> float:
    """Razón de contraste de WCAG 2.1 entre dos colores."""
    menor, mayor = sorted((_luminancia(uno), _luminancia(otro)))
    return (mayor + 0.05) / (menor + 0.05)


# ¤web-huespedes
def test_r1_el_valor_claro_es_el_de_frontend() -> None:
    """R1: el `--aviso` claro de base.html es el de la columna claro de FRONTEND.md."""
    claro, _ = _bloques_de_tema()
    esperado, _ = _fila_aviso_de_frontend()
    actual = _valor_vigente(claro, "--aviso")
    assert actual == esperado, f"--aviso claro es {actual}; FRONTEND.md dice {esperado}"


# ¤web-huespedes
def test_r2_el_contraste_claro_sobre_el_fondo_claro_es_aa() -> None:
    """R2: contraste de al menos 4,5:1 entre `--aviso` y `--fondo` del tema claro."""
    claro, _ = _bloques_de_tema()
    aviso = _valor_vigente(claro, "--aviso")
    fondo = _valor_vigente(claro, "--fondo")
    razon = _contraste(aviso, fondo)
    assert razon >= CONTRASTE_MINIMO_AA, (
        f"contraste de {aviso} sobre {fondo}: {razon:.2f}:1, mínimo AA {CONTRASTE_MINIMO_AA}:1"
    )


# ¤web-huespedes
def test_r3_el_valor_oscuro_no_cambia() -> None:
    """R3: el `--aviso` oscuro sigue siendo #FFB74D, igual que en FRONTEND.md."""
    _, oscuro = _bloques_de_tema()
    _, documentado = _fila_aviso_de_frontend()
    actual = _valor_vigente(oscuro, "--aviso")
    assert actual == AVISO_OSCURO, f"--aviso oscuro es {actual}; debe seguir en {AVISO_OSCURO}"
    assert actual == documentado, f"--aviso oscuro es {actual}; FRONTEND.md dice {documentado}"


# ¤web-huespedes
def test_r4_una_sola_declaracion_por_tema_y_sin_el_literal_anterior() -> None:
    """R4: una declaración de `--aviso` por tema y ninguna plantilla con el valor anterior."""
    claro, oscuro = _bloques_de_tema()
    for tema, bloque in (("claro", claro), ("oscuro", oscuro)):
        valores = _declaraciones(bloque, "--aviso")
        assert len(valores) == 1, f"tema {tema}: --aviso se declara {len(valores)} veces: {valores}"

    plantillas = [p for p in RUTA_TEMPLATES.rglob("*") if p.is_file()]
    assert RUTA_BASE in plantillas, "no se encontraron las plantillas de la web pública"
    con_literal = [
        p.name for p in plantillas
        if AVISO_ANTERIOR.lower() in p.read_text(encoding="utf-8").lower()
    ]
    assert not con_literal, f"plantillas con el literal {AVISO_ANTERIOR}: {con_literal}"
