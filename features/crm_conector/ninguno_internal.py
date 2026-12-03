# ¤crm-conector
# ¤¤integration-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Conector sin proveedor: ninguna operación finge un éxito (T-456, RF-CRM-02)."""
from __future__ import annotations

from typing import Any, Mapping, NoReturn

from features.crm_conector.base_internal import CRMConnector
from features.crm_conector.tipos import CRMNoDisponible

__all__ = ["SinCRM"]


# ¤crm-conector
def _sin_proveedor() -> NoReturn:
    raise CRMNoDisponible("No hay un CRM conectado.")


# ¤crm-conector
class SinCRM(CRMConnector):
    """Modo explícito sin CRM: toda operación remota lanza CRMNoDisponible."""

    def buscar_contacto(
        self,
        email: str | None = None,
        telefono: str | None = None,
        *,
        email_token: str | None = None,
        telefono_token: str | None = None,
    ) -> NoReturn:
        _sin_proveedor()

    def crear_contacto(self, contacto: Any) -> NoReturn:
        _sin_proveedor()

    def crear_oportunidad(self, oportunidad: Any) -> NoReturn:
        _sin_proveedor()

    def actualizar_oportunidad(self, oportunidad_id: str, datos: Mapping[str, Any]) -> NoReturn:
        _sin_proveedor()

    def publicar_venta(self, venta: Mapping[str, Any]) -> NoReturn:
        _sin_proveedor()

    def publicar_anulacion(self, venta: Mapping[str, Any]) -> NoReturn:
        _sin_proveedor()

    def enviar_mensaje(self, conversacion_id: str, texto: str) -> NoReturn:
        _sin_proveedor()
