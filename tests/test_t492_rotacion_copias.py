# ¤infra-hibrida
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-492: las copias de seguridad caducan a los 7 días (RNF-15). Pruebas estáticas: no ejecutan los guiones."""
from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SETUP = RAIZ / "infra" / "gcp" / "setup_cloud_sql.sh"
BACKUP = RAIZ / "infra" / "backups" / "backup.sh"
README = RAIZ / "infra" / "backups" / "README.md"
PATRON_COPIAS = "dump_glamping_*.sql.enc"


# ¤infra-hibrida
def _lineas(ruta: Path) -> list[str]:
    """Líneas del guion sin comentarios y con las continuaciones unidas."""
    texto = ruta.read_text(encoding="utf-8").replace("\\n", " ")
    return [linea.strip() for linea in texto.splitlines() if not linea.strip().startswith("#")]


# ¤infra-hibrida
def test_r1_banderas() -> None:
    """R1: Cloud SQL retiene 7 copias y 7 días de registros."""
    codigo = "\n".join(_lineas(SETUP))
    assert re.search(r"--retained-backups-count=7(?!\d)", codigo), "falta --retained-backups-count=7"
    assert re.search(r"--retained-transaction-log-days=7(?!\d)", codigo), "falta --retained-transaction-log-days=7"


# ¤infra-hibrida
def test_r2_rotacion() -> None:
    """R2: borra copias cifradas de más de 7 días, solo las de su patrón, y ningún otro archivo."""
    lineas = _lineas(BACKUP)
    borrados = [l for l in lineas if re.search(r"\bfind\b", l) and "-delete" in l]
    assert borrados, "backup.sh no borra copias vencidas"
    sentencia = borrados[0]
    assert re.search(r"\bfind\s+\"?\$\{?DESTINO\}?\"?\s", sentencia), "find no parte de DESTINO"
    assert "-maxdepth 1" in sentencia, "el borrado debe limitarse al nivel del destino"
    assert re.search(r"-mtime\s+\+7(?!\d)", sentencia), "falta -mtime +7"
    assert re.search(r"-type\s+f\b", sentencia), "el borrado debe limitarse a archivos"
    assert re.search(r"-name\s+['\"]" + re.escape(PATRON_COPIAS) + r"['\"]", sentencia), (
        "el borrado debe limitarse al patrón de copias cifradas"
    )
    for linea in lineas:
        assert not re.search(r"\brm\b.*(-[a-z]*r[a-z]*\b|\$\{?DESTINO\}?\"?/?\*)", linea) or "ARCHIVO_DUMP" in linea, (
            f"borrado amplio del destino: {linea}"
        )


# ¤infra-hibrida
def test_r3_documento() -> None:
    """R3: el README fija la rotación y la regla de restauración."""
    texto = README.read_text(encoding="utf-8")
    for frase in ("no se editan", "7 días", "se repiten los borrados"):
        assert frase in texto, f"el README no contiene «{frase}»"
