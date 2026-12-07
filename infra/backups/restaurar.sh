#!/usr/bin/env bash
# ¤infra-hibrida
# ¤¤devops-engineer
# Script de restauracion desde backup cifrado (RNF-15, S-08).
# Uso: ./restaurar.sh <archivo_cifrado.enc> [clave_o_passphrase]
# La clave tambien puede llegar en BACKUP_ENCRYPTION_KEY; no tiene valor por defecto.
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.

set -euo pipefail

ARCHIVO_CIFRADO="${1:-}"
CLAVE="${2:-${BACKUP_ENCRYPTION_KEY:-}}"
ARCHIVO_DESCIFRADO="${ARCHIVO_CIFRADO%.enc}.restaurado.sql"

# 0. Requisitos: sin clave, sin psql o sin DATABASE_URL no se descifra ni se restaura
if [ -z "${CLAVE}" ]; then
    echo "[ERROR] Falta la clave de cifrado: defina BACKUP_ENCRYPTION_KEY o pasela como segundo argumento." >&2
    exit 1
fi
if ! command -v psql >/dev/null 2>&1; then
    echo "[ERROR] No se encontro psql: no se restaura." >&2
    exit 1
fi
if [ -z "${DATABASE_URL:-}" ]; then
    echo "[ERROR] Falta DATABASE_URL: no se restaura." >&2
    exit 1
fi
export CLAVE

if [ -z "${ARCHIVO_CIFRADO}" ] || [ ! -f "${ARCHIVO_CIFRADO}" ]; then
    echo "[ERROR] Archivo no encontrado: ${ARCHIVO_CIFRADO}" >&2
    exit 1
fi

# El archivo descifrado solo lo lee su dueno y se borra al salir, haya fallo o no
umask 077

limpiar() {
    rm -f "${ARCHIVO_DESCIFRADO}"
}
trap limpiar EXIT

# 1. Verificar checksum si existe
if [ -f "${ARCHIVO_CIFRADO}.sha256" ]; then
    echo "[INFO] Verificando integridad SHA-256..."
    sha256sum -c "${ARCHIVO_CIFRADO}.sha256"
fi

# 2. Descifrar con OpenSSL AES-256: la clave llega por el entorno, nunca como argumento
echo "[INFO] Descifrando backup..."
openssl enc -d -aes-256-cbc -pbkdf2 -iter 100000 -in "${ARCHIVO_CIFRADO}" -out "${ARCHIVO_DESCIFRADO}" -pass env:CLAVE

# 3. Restaurar en la base de datos: psql se detiene en el primer error y set -e corta el guion
echo "[INFO] Aplicando dump a la base de datos..."
psql -v ON_ERROR_STOP=1 "${DATABASE_URL}" < "${ARCHIVO_DESCIFRADO}"

echo "[OK] Restauracion completada con exito."
