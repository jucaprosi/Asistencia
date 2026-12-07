# ¤infra-hibrida
# ¤¤devops-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Comprueba que el certificado del arnés existe y es legible (T-549 R2). Exit 0 si vale; 1 con el motivo.

No juzga el veredicto: el paso del arnés ya falla si el arnés falla. Solo exige que el archivo exista, sea JSON
y que su campo ``veredicto`` sea uno de los que escribe ``scripts/arnes_glamping.py``.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

VEREDICTOS = ("APROBADO", "APROBADO_CON_OMISIONES", "RECHAZADO")


# ¤infra-hibrida
def comprobar(ruta: Path) -> str | None:
    """None si el certificado vale; si no, el motivo."""
    if not ruta.is_file():
        return f"no existe el certificado {ruta}"
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return f"el certificado {ruta} no es JSON legible ({type(exc).__name__})"
    if not isinstance(datos, dict) or "veredicto" not in datos:
        return f"el certificado {ruta} no tiene el campo veredicto"
    if datos["veredicto"] not in VEREDICTOS:
        return f"veredicto desconocido en {ruta}: {datos['veredicto']!r} (se espera uno de {', '.join(VEREDICTOS)})"
    return None


# ¤infra-hibrida
def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("uso: python scripts/comprobar_certificado.py <ruta del .test_verdict.json>")
        return 1
    motivo = comprobar(Path(argv[0]))
    if motivo:
        print(f"certificado inválido: {motivo}")
        return 1
    print(f"certificado presente: {argv[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
