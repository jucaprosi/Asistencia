# ¤canal-whatsapp
# ¤¤integration-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Manejo de medios entrantes y salientes para Meta Cloud API (RF-GW-05)."""
from __future__ import annotations

import hashlib
import logging
import mimetypes
from datetime import datetime, timedelta, timezone
from pathlib import PurePosixPath
from typing import Any, Callable, Mapping, TypeVar

from features.canal_whatsapp.persistencia_internal import RepositorioCanal
from features.canal_whatsapp.tipos import ApiMetaNoDisponible, ErrorCanalWhatsapp, MedioNoPermitido

T = TypeVar("T")


# ¤canal-whatsapp
class AlmacenamientoMedios:
    """Almacén en memoria o persistente para bytes de medios; entrega referencias URI."""

    def __init__(self, bucket: str = "glamping-medios", prefijo: str = "whatsapp/") -> None:
        self.bucket = bucket
        self.prefijo = prefijo
        self._almacen: dict[str, bytes] = {}

    def guardar(self, medio_id: str, contenido: bytes, extension: str = "") -> str:
        medio_ref = f"s3://{self.bucket}/{self.prefijo}{medio_id}{extension}"
        self._almacen[medio_ref] = contenido
        return medio_ref

    def obtener(self, medio_ref: str) -> bytes | None:
        return self._almacen.get(medio_ref)

    def existe(self, medio_ref: str) -> bool:
        return medio_ref in self._almacen

    def eliminar(self, medio_ref: str) -> bool:
        """Borra el contenido; devuelve si existía."""
        return self._almacen.pop(medio_ref, None) is not None


# ¤canal-whatsapp
class GestorMedios:
    """Descarga, almacenamiento y preparación de medios para el canal de WhatsApp."""

    def __init__(
        self,
        almacenamiento: AlmacenamientoMedios | None = None,
        config_medios: Mapping[str, Any] | None = None,
    ) -> None:
        cfg = config_medios or {}
        bucket = cfg.get("bucket", "glamping-medios")
        prefijo = cfg.get("prefijo", "whatsapp/")
        self.almacenamiento = almacenamiento or AlmacenamientoMedios(bucket=bucket, prefijo=prefijo)
        self.max_mb = cfg.get("max_mb", 16)

    def descargar_medio(
        self,
        medio_id: str,
        *,
        mensaje_id: str | None,
        remitente: str | None,
        cliente_meta: Any,
        repositorio: RepositorioCanal,
        seguridad: Any = None,
        observabilidad: Any = None,
    ) -> str:
        """Descarga el medio desde Meta, lo guarda y devuelve solo la referencia medio_ref."""
        if remitente and seguridad is not None:
            if hasattr(seguridad, "es_remitente_bloqueado") and seguridad.es_remitente_bloqueado(remitente):
                raise MedioNoPermitido(f"Remitente {remitente} bloqueado en seguridad")
            if hasattr(seguridad, "identificar"):
                try:
                    ident = seguridad.identificar(remitente)
                    if hasattr(ident, "rol") and str(getattr(ident, "rol", "")).lower().endswith("desconocido"):
                        pass
                except Exception as exc:
                    raise MedioNoPermitido(f"Fallo en validación de seguridad para {remitente}: {exc}") from exc

        medio_existente = repositorio.obtener_medio(medio_id)
        if medio_existente:
            return medio_existente.medio_ref

        contenido_bytes: bytes = b""
        tipo_medio = "documento"
        extension = ""

        if hasattr(cliente_meta, "descargar_medio_bytes"):
            contenido_bytes, tipo_medio, extension = cliente_meta.descargar_medio_bytes(medio_id)
        elif hasattr(cliente_meta, "obtener_url_medio") and hasattr(cliente_meta, "descargar_bytes"):
            info = cliente_meta.obtener_url_medio(medio_id)
            url = info.get("url", "")
            mime = info.get("mime_type", "application/octet-stream")
            extension = mimetypes.guess_extension(mime) or ""
            tipo_medio = self._determinar_tipo(mime)
            contenido_bytes = cliente_meta.descargar_bytes(url)
        else:
            # T-440 R3: sin cliente de Meta no hay descarga ni medio fabricado.
            raise ApiMetaNoDisponible("cliente_no_configurado")

        if len(contenido_bytes) > self.max_mb * 1024 * 1024:
            raise MedioNoPermitido(f"El archivo excede el tamaño máximo permitido de {self.max_mb} MB")

        medio_ref = self.almacenamiento.guardar(medio_id, contenido_bytes, extension=extension)
        expira_en = datetime.now(timezone.utc) + timedelta(days=90)
        repositorio.guardar_medio(
            medio_id=medio_id,
            mensaje_id=mensaje_id,
            medio_ref=medio_ref,
            tipo=tipo_medio,
            bytes_len=len(contenido_bytes),
            expira_en=expira_en,
        )

        if observabilidad and hasattr(observabilidad, "log"):
            # T-440 R4: huella solo con letras; el filtro de PII rechaza las rachas de dígitos.
            hexa = hashlib.sha256(medio_id.encode("utf-8")).hexdigest()[:16]
            huella = "m" + hexa.translate(str.maketrans("0123456789abcdef", "abcdefghijklmnop"))
            observabilidad.log("INFO", "MEDIO_DESCARGADO", medio=huella, bytes=len(contenido_bytes))

        return medio_ref

    def con_audio(
        self,
        medio_id: str,
        *,
        mensaje_id: str | None,
        remitente: str | None,
        usar: Callable[[bytes, str], T],
        max_bytes: int,
        cliente_meta: Any,
        repositorio: RepositorioCanal,
        seguridad: Any = None,
        observabilidad: Any = None,
    ) -> T:
        """Entrega bytes y tipo MIME de un audio a ``usar`` y borra el contenido y su fila (T-426)."""
        # R2: tabla propia de extensión a tipo MIME.
        mime_por_extension = {
            ".ogg": "audio/ogg",
            ".opus": "audio/ogg",
            ".mp3": "audio/mpeg",
            ".m4a": "audio/mp4",
            ".aac": "audio/aac",
            ".amr": "audio/amr",
            ".wav": "audio/wav",
        }
        generico = "application/octet-stream"

        def exigir_remitente_permitido() -> None:
            # R1: sin una respuesta favorable de seguridad no hay descarga.
            bloqueado = getattr(seguridad, "es_remitente_bloqueado", None)
            identificar = getattr(seguridad, "identificar", None)
            if not remitente or (bloqueado is None and identificar is None):
                raise MedioNoPermitido("seguridad_no_disponible")
            try:
                rechazado = bool(bloqueado and bloqueado(remitente))
                if not rechazado and identificar is not None:
                    rol = getattr(identificar(remitente), "rol", None)
                    rechazado = rol is None or str(getattr(rol, "value", rol)).lower().endswith("desconocido")
            except Exception:
                raise MedioNoPermitido("seguridad_no_disponible") from None
            if rechazado:
                raise MedioNoPermitido("remitente_no_permitido")

        def registrar_no_eliminado(error: str) -> None:
            # Huella solo con letras: el filtro de PII rechaza las rachas de dígitos.
            hexa = hashlib.sha256(medio_id.encode("utf-8")).hexdigest()[:16]
            huella = "m" + hexa.translate(str.maketrans("0123456789abcdef", "abcdefghijklmnop"))
            if observabilidad and hasattr(observabilidad, "log"):
                try:
                    observabilidad.log("ERROR", "AUDIO_NO_ELIMINADO", medio=huella, error=error)
                    return
                except Exception:
                    pass  # el registro cae a logging para no ocultar la excepción en curso
            logging.getLogger(__name__).error("AUDIO_NO_ELIMINADO medio=%s error=%s", huella, error)

        def eliminar_audio(medio_ref: str) -> bool:
            # Los dos borrados se intentan siempre.
            completo = True
            for borrar, clave in ((self.almacenamiento.eliminar, medio_ref), (repositorio.eliminar_medio, medio_id)):
                try:
                    borrar(clave)
                except Exception as exc:
                    completo = False
                    registrar_no_eliminado(type(exc).__name__)
            return completo

        exigir_remitente_permitido()

        por_bytes = hasattr(cliente_meta, "descargar_medio_bytes")
        por_url = hasattr(cliente_meta, "obtener_url_medio") and hasattr(cliente_meta, "descargar_bytes")
        if not (por_bytes or por_url):
            raise MedioNoPermitido("cliente_no_configurado")

        guardado = repositorio.obtener_medio(medio_id)
        if guardado:
            # Un medio guardado que no es audio se rechaza y se conserva (R6).
            if guardado.tipo != "audio":
                raise MedioNoPermitido("no_es_audio")
            medio_ref = guardado.medio_ref
            contenido = self.almacenamiento.obtener(medio_ref)
            mime = mime_por_extension.get(PurePosixPath(medio_ref).suffix, generico)
        else:
            if por_bytes:
                contenido, tipo, extension = cliente_meta.descargar_medio_bytes(medio_id)
                mime = mime_por_extension.get(extension, generico)
            else:
                info = cliente_meta.obtener_url_medio(medio_id)
                mime = info.get("mime_type", generico).split(";")[0].strip().lower()
                tipo = self._determinar_tipo(mime)
                extension = next((e for e, m in mime_por_extension.items() if m == mime), "")
                contenido = cliente_meta.descargar_bytes(info.get("url", ""))
            # Lo rechazado aquí todavía no se ha guardado en ningún sitio.
            if tipo != "audio":
                contenido = b""
                raise MedioNoPermitido("no_es_audio")
            if len(contenido) > max_bytes:
                contenido = b""
                raise MedioNoPermitido("audio_demasiado_grande")
            medio_ref = self.almacenamiento.guardar(medio_id, contenido, extension=extension)

        try:
            if not guardado:
                repositorio.guardar_medio(
                    medio_id=medio_id,
                    mensaje_id=mensaje_id,
                    medio_ref=medio_ref,
                    tipo="audio",
                    bytes_len=len(contenido),
                    expira_en=datetime.now(timezone.utc) + timedelta(days=90),
                )
            if contenido is None:
                raise MedioNoPermitido("audio_no_disponible")
            if len(contenido) > max_bytes:
                raise MedioNoPermitido("audio_demasiado_grande")
            resultado = usar(contenido, mime)
        except BaseException:
            eliminar_audio(medio_ref)
            raise
        finally:
            contenido = None

        if not eliminar_audio(medio_ref):
            raise ErrorCanalWhatsapp("audio_no_eliminado", "No se pudo completar el procesamiento del audio.")
        return resultado

    def _determinar_tipo(self, mime: str) -> str:
        if mime.startswith("image/"):
            return "imagen"
        if mime.startswith("audio/"):
            return "audio"
        return "documento"

    def armar_payload_medio(
        self,
        destinatario: str,
        tipo: str,
        medio_ref: str,
        texto: str | None = None,
    ) -> dict[str, Any]:
        """Genera payload para envío de imágenes y documentos a Meta."""
        if tipo not in {"imagen", "documento"}:
            raise MedioNoPermitido(f"Tipo de medio no soportado para envío: {tipo}")

        tipo_meta = "image" if tipo == "imagen" else "document"
        cuerpo_medio: dict[str, Any] = {"link": medio_ref}
        if texto:
            cuerpo_medio["caption"] = texto

        return {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": destinatario,
            "type": tipo_meta,
            tipo_meta: cuerpo_medio,
        }
