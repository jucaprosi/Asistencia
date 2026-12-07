# ¤infra-hibrida
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-492: las copias de seguridad caducan a los 7 días (RNF-15). Pruebas estáticas, más una ejecución real de backup.sh si hay bash."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
SETUP = RAIZ / "infra" / "gcp" / "setup_cloud_sql.sh"
BACKUP = RAIZ / "infra" / "backups" / "backup.sh"
README = RAIZ / "infra" / "backups" / "README.md"
PATRON_COPIAS = "dump_glamping_*.sql.enc"


# ¤infra-hibrida
def _lineas(ruta: Path) -> list[str]:
    """Líneas del guion sin comentarios y con las continuaciones (barra invertida y salto de línea) unidas."""
    texto = re.sub(r"\\\n\s*", " ", ruta.read_text(encoding="utf-8"))
    return [linea.strip() for linea in texto.splitlines() if linea.strip() and not linea.strip().startswith("#")]


# ¤infra-hibrida
def test_r1_banderas() -> None:
    """R1: las dos banderas van DENTRO de la sentencia `gcloud sql instances create`."""
    creaciones = [l for l in _lineas(SETUP) if re.match(r"gcloud\s+sql\s+instances\s+create\b", l)]
    assert creaciones, "falta la sentencia gcloud sql instances create"
    for sentencia in creaciones:
        assert re.search(r"--retained-backups-count=7(?!\d)", sentencia), "falta --retained-backups-count=7 en el create"
        assert re.search(r"--retained-transaction-log-days=7(?!\d)", sentencia), (
            "falta --retained-transaction-log-days=7 en el create"
        )


# ¤infra-hibrida
def test_r2_rotacion() -> None:
    """R2 (estático): todo borrado con find parte del destino, a un nivel, solo archivos de su patrón con más de 7 días."""
    lineas = _lineas(BACKUP)
    finds = [l for l in lineas if re.search(r"\bfind\b", l)]
    assert finds, "backup.sh no borra copias vencidas"
    for sentencia in finds:
        assert re.search(r"\bfind\s+\"?\$\{?DESTINO\}?\"?\s", sentencia), f"find no parte de DESTINO: {sentencia}"
        assert "-maxdepth 1" in sentencia, f"el borrado debe limitarse al nivel del destino: {sentencia}"
        assert re.search(r"-mtime\s+\+7(?!\d)", sentencia), f"falta -mtime +7: {sentencia}"
        assert re.search(r"-type\s+f\b", sentencia), f"el borrado debe limitarse a archivos: {sentencia}"
        assert re.search(r"-name\s+['\"]" + re.escape(PATRON_COPIAS) + r"['\"]", sentencia), (
            f"el borrado debe limitarse al patrón de copias cifradas: {sentencia}"
        )
    for linea in lineas:
        assert not re.search(r"\brm\b.*(-[a-z]*r[a-z]*\b|\$\{?DESTINO\}?\"?/?\*)", linea) or "ARCHIVO_DUMP" in linea, (
            f"borrado amplio del destino: {linea}"
        )


# ¤infra-hibrida
def test_r2_borra_el_sha256_de_cada_copia_vencida() -> None:
    """R2 (reserva estática): una orden borra el .sha256 de la copia vencida que recorre."""
    lineas = _lineas(BACKUP)
    assert any(
        re.search(r"\brm\b", l) and re.search(r"\$\{?(?!DESTINO|ARCHIVO_)[A-Z_]+\}?\.sha256", l) for l in lineas
    ), "backup.sh no borra el .sha256 de cada copia vencida"


# ¤infra-hibrida
def test_r2_ejecucion_real() -> None:
    """R2 (dinámico, si hay bash y openssl): la copia vieja y su .sha256 se borran; lo nuevo y lo ajeno se quedan."""
    bash = shutil.which("bash")
    if bash is None or (os.name == "nt" and "system32" in bash.lower()):
        pytest.skip("no hay un bash utilizable; rige la reserva estática")
    if shutil.which("openssl") is None:
        pytest.skip("no hay openssl; rige la reserva estática")
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as herramientas:
        destino = Path(tmp)
        # pg_dump falso: el guion exige pg_dump y DATABASE_URL antes de volcar; así llega a la rotación.
        falso = Path(herramientas) / "pg_dump"
        falso.write_bytes(b'#!/bin/sh\necho "SELECT 1;"\n')
        falso.chmod(0o755)
        vieja = destino / "dump_glamping_20200101_000000Z.sql.enc"
        vieja_sha = destino / "dump_glamping_20200101_000000Z.sql.enc.sha256"
        nueva = destino / "dump_glamping_20990101_000000Z.sql.enc"
        nueva_sha = destino / "dump_glamping_20990101_000000Z.sql.enc.sha256"
        ajeno = destino / "notas_viejas.txt"
        for ruta in (vieja, vieja_sha, nueva, nueva_sha, ajeno):
            ruta.write_text("x", encoding="utf-8")
        for ruta in (vieja, vieja_sha, ajeno):
            os.utime(ruta, (1577836800, 1577836800))  # 2020-01-01
        entorno = dict(os.environ)
        entorno["PATH"] = herramientas + os.pathsep + entorno.get("PATH", "")
        entorno["DATABASE_URL"] = "postgresql://ficticia.invalid/prueba"
        entorno["BACKUP_ENCRYPTION_KEY"] = "clave-de-prueba"
        ejecucion = subprocess.run(
            [bash, BACKUP.as_posix(), destino.as_posix()], env=entorno, capture_output=True, text=True, timeout=60
        )
        assert ejecucion.returncode == 0, f"backup.sh salió con {ejecucion.returncode}: {ejecucion.stderr.strip()}"
        assert not vieja.exists(), "la copia vencida sigue en el destino"
        assert not vieja_sha.exists(), "el .sha256 de la copia vencida sigue en el destino"
        assert nueva.exists() and nueva_sha.exists(), "se borró una copia vigente o su .sha256"
        assert ajeno.exists(), "se borró un archivo ajeno a las copias"


# ¤infra-hibrida
def test_r3_documento() -> None:
    """R3: el README fija la rotación, la instancia existente y la regla de restauración."""
    texto = README.read_text(encoding="utf-8")
    plano = re.sub(r"\s+", " ", texto)
    for frase in ("no se editan", "caducan a los 7 días", "se repiten los borrados"):
        assert frase in texto, f"el README no contiene «{frase}»"
    parches = [l for l in texto.splitlines() if "instances patch" in l]
    assert any(
        re.search(r"--retained-backups-count=7(?!\d)", l) and re.search(r"--retained-transaction-log-days=7(?!\d)", l)
        for l in parches
    ), "el README no trae gcloud sql instances patch con las dos banderas de retención"
    assert (
        "se vuelven a aplicar los borrados hechos después de la fecha de la copia" in plano
        and "criptoborrado" in plano
        and "purgas por plazo de retención" in plano
    ), "el README no trae el texto de los borrados tras restaurar"
