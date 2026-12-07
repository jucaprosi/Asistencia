#!/usr/bin/env bash
# ¤infra-hibrida
# ¤¤devops-engineer
# Script de backup cifrado para base de datos y volumenes criticos (RNF-15, S-08).
# Uso: ./backup.sh [directorio_salida] [clave_o_passphrase]
# La clave tambien puede llegar en BACKUP_ENCRYPTION_KEY; no tiene valor por defecto.
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.

set -euo pipefail

DESTINO="${1:-/var/backups/glamping}"
FECHA="$(date -u +"%Y%m%d_%H%M%SZ")"
ARCHIVO_DUMP="${DESTINO}/dump_glamping_${FECHA}.sql"
ARCHIVO_CIFRADO="${ARCHIVO_DUMP}.enc"
CLAVE="${2:-${BACKUP_ENCRYPTION_KEY:-}}"
COMPLETADO=0

# 0. Requisitos: sin clave, sin pg_dump o sin DATABASE_URL no hay copia
if [ -z "${CLAVE}" ]; then
    echo "[ERROR] Falta la clave de cifrado: defina BACKUP_ENCRYPTION_KEY o pasela como segundo argumento." >&2
    exit 1
fi
if ! command -v pg_dump >/dev/null 2>&1; then
    echo "[ERROR] No se encontro pg_dump: no se genera ninguna copia." >&2
    exit 1
fi
if [ -z "${DATABASE_URL:-}" ]; then
    echo "[ERROR] Falta DATABASE_URL: no se genera ninguna copia." >&2
    exit 1
fi
export CLAVE

# Los archivos que crea el guion solo los lee su dueno
umask 077

# Al salir se borra el volcado en claro y, si algo fallo, la copia incompleta
limpiar() {
    rm -f "${ARCHIVO_DUMP}"
    if [ "${COMPLETADO}" -ne 1 ]; then
        rm -f "${ARCHIVO_CIFRADO}" "${ARCHIVO_CIFRADO}.sha256"
    fi
}
trap limpiar EXIT

mkdir -p "${DESTINO}"

echo "[INFO] Iniciando backup de produccion: ${FECHA}"

# 1. Volcado de PostgreSQL: si pg_dump falla, set -e detiene el guion y limpiar borra lo parcial
pg_dump "${DATABASE_URL}" --clean --if-exists --no-owner --no-privileges > "${ARCHIVO_DUMP}"

# 2. Cifrado simétrico AES-256 (OpenSSL): la clave llega por el entorno, nunca como argumento
openssl enc -aes-256-cbc -salt -pbkdf2 -iter 100000 -in "${ARCHIVO_DUMP}" -out "${ARCHIVO_CIFRADO}" -pass env:CLAVE

# 3. Eliminar dump en texto plano
rm -f "${ARCHIVO_DUMP}"

# 4. Registrar checksum SHA-256
sha256sum "${ARCHIVO_CIFRADO}" > "${ARCHIVO_CIFRADO}.sha256"
COMPLETADO=1

# 5. Rotacion: las copias cifradas de mas de 7 dias caducan, cada una con su .sha256 (solo las que este script produce)
find "${DESTINO}" -maxdepth 1 -type f -name 'dump_glamping_*.sql.enc' -mtime +7 -print0 |
    while IFS= read -r -d '' VENCIDA; do
        rm -f -- "${VENCIDA}" "${VENCIDA}.sha256"
    done

echo "[OK] Backup cifrado generado exitosamente en: ${ARCHIVO_CIFRADO}"
