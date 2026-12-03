# ¤seguridad-canal
# ¤¤security-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Identificador estable de un teléfono con clave secreta (T-462, RF-SEC-05).

La clave es independiente de la bóveda de PII. Ni el número ni la clave se registran.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
from typing import Any, Mapping

from features.seguridad.identidad_internal import normalizar_numero

VARIABLE_CLAVE = "ID_USUARIO_KEY"
LARGO_IDENTIFICADOR = 32
RX_MARCADOR_SIN_RESOLVER = re.compile(r"\$\{[^}]*\}")
# Sin dígitos: el filtro de PII tomaría algunos hexadecimales por teléfonos.
HEX_A_LETRAS = str.maketrans("0123456789abcdef", "abcdefghijklmnop")
# Respaldo sin clave configurada: una por proceso, compartida por todos los servicios.
_CLAVE_DEL_PROCESO = secrets.token_bytes(32)


# ¤seguridad-canal
def _es_clave(valor: Any) -> bool:
    """Un valor vacío, de solo espacios o un marcador sin resolver no es una clave."""
    if not isinstance(valor, str) or not valor.strip():
        return False
    return RX_MARCADOR_SIN_RESOLVER.fullmatch(valor.strip()) is None


# ¤seguridad-canal
class IdentificadorDeNumeros:
    """Calcula HMAC-SHA256 del número normalizado y lo expresa solo con letras."""

    def __init__(self, config: Mapping[str, Any] | None = None) -> None:
        candidatas = ((config or {}).get("clave"), os.environ.get(VARIABLE_CLAVE))
        clave = next((valor for valor in candidatas if _es_clave(valor)), None)
        self.clave_efimera = clave is None
        self._clave = _CLAVE_DEL_PROCESO if clave is None else clave.encode("utf-8")

    def identificador(self, numero: str) -> str:
        """Primeros 32 caracteres del HMAC, con ``0-9a-f`` traducido a ``a-p``."""
        mensaje = normalizar_numero(numero).encode("utf-8")
        resumen = hmac.new(self._clave, mensaje, hashlib.sha256).hexdigest()
        return resumen[:LARGO_IDENTIFICADOR].translate(HEX_A_LETRAS)


# ¤seguridad-canal
def crear_identificador_de_numeros(
    config: Mapping[str, Any] | None = None,
) -> IdentificadorDeNumeros:
    """Crea el calculador a partir de la sección ``identificadores``."""
    return IdentificadorDeNumeros(config)
