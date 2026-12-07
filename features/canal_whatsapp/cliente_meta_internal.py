# ¤canal-whatsapp
# ¤¤integration-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Cliente de la Cloud API de Meta (T-432): un intento por llamada y errores sin datos sensibles."""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Iterable

import httpx

_PATRON_MEDIO_ID = re.compile(r"[A-Za-z0-9_.-]{1,128}")
_SIN_RESPUESTA = "Meta no respondió"
_NO_UTILIZABLE = "Meta respondió algo no utilizable"


# ¤canal-whatsapp
class ErrorClienteMeta(Exception):
    """Fallo del cliente; su mensaje no lleva cuerpo, payload, URL ni token.

    ``reintentable`` es ``True`` solo si Meta no llegó a recibir la petición o la rechazó sin procesarla (T-440 R7).
    """

    def __init__(self, mensaje: str, *, reintentable: bool = False) -> None:
        super().__init__(mensaje)
        self.reintentable = reintentable


# ¤canal-whatsapp
class ClienteMeta:
    """Envía mensajes y descarga medios. Los reintentos son de quien lo llama."""

    def __init__(
        self,
        token_acceso: str,
        numero_id: str,
        *,
        version_api: str = "v21.0",
        base_url: str = "https://graph.facebook.com",
        timeout_s: float = 10.0,
        dominios_medios: Iterable[str] = ("fbsbx.com", "facebook.com", "whatsapp.net"),
        max_bytes: int = 16 * 1024 * 1024,
        transporte: httpx.BaseTransport | None = None,
    ) -> None:
        # La biblioteca registra URL completas (INFO) y trazas (DEBUG): vale para todo el proceso.
        for nombre in ("httpx", "httpcore"):
            logging.getLogger(nombre).setLevel(logging.WARNING)
        self._cabeceras = {"Authorization": f"Bearer {token_acceso}"}
        self._raiz = f"{base_url}/{version_api}"
        self._numero_id = numero_id
        self._timeout_s = timeout_s
        self._dominios = tuple(dominios_medios)
        self._max_bytes = max_bytes
        self._http = httpx.Client(transport=transporte, follow_redirects=False)

    def __repr__(self) -> str:
        return "ClienteMeta(...)"

    def enviar(self, payload: dict[str, Any]) -> dict[str, Any]:
        datos = self._json("POST", f"{self._raiz}/{self._numero_id}/messages", json=payload)
        try:
            mensaje_id = datos["messages"][0]["id"]
        except (KeyError, IndexError, TypeError):
            raise ErrorClienteMeta(_NO_UTILIZABLE) from None
        if not isinstance(mensaje_id, str) or not mensaje_id:
            raise ErrorClienteMeta(_NO_UTILIZABLE)
        return datos

    def obtener_url_medio(self, medio_id: str) -> dict[str, str]:
        if not _PATRON_MEDIO_ID.fullmatch(medio_id) or medio_id in (".", ".."):
            raise ErrorClienteMeta("medio_id_invalido")
        datos = self._json("GET", f"{self._raiz}/{medio_id}")
        url = datos.get("url") if isinstance(datos, dict) else None
        if not isinstance(url, str) or not url:
            raise ErrorClienteMeta(_NO_UTILIZABLE)
        return {"url": url, "mime_type": str(datos.get("mime_type") or "")}

    def descargar_bytes(self, url: str) -> bytes:
        # El token solo sale hacia https y los dominios permitidos; se valida antes de pedir.
        try:
            destino = httpx.URL(url)
            esquema, host = destino.scheme, destino.host
        except Exception:
            raise ErrorClienteMeta("url_no_permitida") from None
        if esquema != "https" or not any(host == d or host.endswith("." + d) for d in self._dominios):
            raise ErrorClienteMeta("url_no_permitida")
        return self._pedir("GET", destino, max_bytes=self._max_bytes)

    def _json(self, metodo: str, url: str, **kwargs: Any) -> Any:
        cuerpo = self._pedir(metodo, url, **kwargs)
        try:
            return json.loads(cuerpo)
        except ValueError:
            raise ErrorClienteMeta(_NO_UTILIZABLE) from None

    def _pedir(
        self, metodo: str, url: str | httpx.URL, *, max_bytes: int | None = None, **kwargs: Any
    ) -> bytes:
        """Una petición. Lee por trozos y corta al pasar ``max_bytes``."""
        try:
            with self._http.stream(
                metodo, url, headers=self._cabeceras, timeout=self._timeout_s, **kwargs
            ) as respuesta:
                if not respuesta.is_success:
                    raise ErrorClienteMeta(
                        f"Meta respondió con el estado {respuesta.status_code}",
                        reintentable=respuesta.status_code in (429, 503),
                    )
                cuerpo = bytearray()
                for trozo in respuesta.iter_bytes():
                    cuerpo += trozo
                    if max_bytes is not None and len(cuerpo) > max_bytes:
                        raise ErrorClienteMeta("medio_demasiado_grande")
                return bytes(cuerpo)
        except ErrorClienteMeta:
            raise
        except (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout):
            # La petición no salió hacia Meta (PoolTimeout salta antes de escribirla): repetirla no duplica (R7).
            raise ErrorClienteMeta(_SIN_RESPUESTA, reintentable=True) from None
        except Exception:
            # El mensaje de la biblioteca puede traer la URL o la cabecera.
            raise ErrorClienteMeta(_SIN_RESPUESTA) from None
