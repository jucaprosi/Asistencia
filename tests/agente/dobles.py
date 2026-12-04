# ¤agente-enrutador
# ¤seguridad-canal
# ¤¤machine-learning-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Dobles compartidos de las pruebas de la sala agente (T-407). Ningún código de `features/` los importa."""
from __future__ import annotations

from typing import Any, Iterable, Mapping


# ¤agente-enrutador
class DobleSeguridadNulo:
    """Seguridad que no tokeniza: cada método devuelve lo recibido. Solo para pruebas sin PII."""

    def tokenizar(self, texto: str, conversacion_id: str = "", **kwargs: Any) -> str:
        return texto

    def rehidratar(self, texto: str, conversacion_id: str = "") -> str:
        return texto

    def filtrar_salida(self, texto: str, conversacion_id: str = "") -> str:
        return texto

    def tokenizar_estructura(
        self,
        valor: Any,
        conversacion_id: str = "",
        titular_hash: str | None = None,
        campos_pii: Iterable[str] | None = None,
        campos_exentos: Mapping[str, str] | None = None,
    ) -> Any:
        return valor
