# ¤comisiones
# ¤¤backend-developer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Dobles de prueba para la sala comisiones (seguridad y observabilidad)."""
from __future__ import annotations

from typing import Any

from features.seguridad.seguridad_service import EventoAuditoria, Rol


# ¤comisiones
class DobleSeguridad:
    """Doble de seguridad con las firmas de la compuerta real (T-453)."""

    def __init__(self) -> None:
        self.autorizaciones: list[tuple[Any, str]] = []
        self.auditorias: list[tuple[str, str, str | None, EventoAuditoria]] = []

    def exigir_autorizacion(self, rol: Rol | str, herramienta: str) -> None:
        self.autorizaciones.append((rol, herramienta))

    def auditar(self, evento: EventoAuditoria, *sobrantes: Any) -> None:
        if sobrantes or not isinstance(evento, EventoAuditoria):
            raise AssertionError("auditar recibe un único EventoAuditoria, como la compuerta real")
        self.auditorias.append((evento.actor_token, evento.accion, evento.herramienta, evento))


# ¤comisiones
class DobleObservabilidad:
    """Doble de observabilidad para registrar eventos y trazas."""

    def __init__(self) -> None:
        self.eventos: list[tuple[str, dict[str, Any]]] = []

    def registrar_evento(self, nombre: str, datos: dict[str, Any]) -> None:
        self.eventos.append((nombre, datos))
