# ¤panel-operativo
# ¤¤frontend-developer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""Gestión de sesiones, códigos de acceso de un solo uso y CSRF para el panel operativo."""
from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Mapping

from features.panel_operativo.persistencia_internal import PersistenciaPanel
from features.panel_operativo.tipos import Sesion

# Clave de respaldo cuando no hay secreto configurado: aleatoria y única por proceso.
_SAL_EFIMERA = secrets.token_bytes(32)

# T-533 R1, R7: texto de cara al usuario (UXUI Glamping) cuando no se pueden enviar códigos por WhatsApp.
TEXTO_WHATSAPP_NO_DISPONIBLE_ACCESO = "Ahora no podemos enviar códigos por WhatsApp. Pide ayuda a quien administra el panel."
# T-533 R8b: texto de UXUI Glamping para un correo mal formado; no repite el correo.
TEXTO_CORREO_INVALIDO = "Revisa el correo: no parece una dirección válida."


# ¤panel-operativo
def _correo_bien_formado(correo: str) -> bool:
    """T-533 R8b: una sola @, parte local no vacía y dominio con al menos un punto, sin espacios."""
    if any(c.isspace() for c in correo) or correo.count("@") != 1:
        return False
    local, dominio = correo.split("@")
    return bool(local) and "." in dominio


# ¤panel-operativo
class ErrorSesion(Exception):
    """Error relacionado a sesión y autenticación."""

    def __init__(self, codigo: str, mensaje_usuario: str, detalle_tecnico: str | None = None) -> None:
        super().__init__(f"{codigo}: {mensaje_usuario}")
        self.codigo = codigo
        self.mensaje_usuario = mensaje_usuario
        self.detalle_tecnico = detalle_tecnico


# ¤panel-operativo
class GestorSesiones:
    """Implementa RF-PAN-01: acceso por correo + código WhatsApp (6 dígitos, 10 min, 5 intentos), sesión 12 h y CSRF."""

    def __init__(
        self,
        config: Mapping[str, Any],
        persistencia: PersistenciaPanel,
        *,
        seguridad: Any = None,
        canal: Any = None,
    ) -> None:
        self._config = config
        self._persistencia = persistencia
        self._seguridad = seguridad
        self._canal = canal

        sesion_cfg = config.get("sesion", {})
        self._duracion_h = int(sesion_cfg.get("duracion_h", 12))
        secreto = str(sesion_cfg.get("secreto") or "")
        self._sal_efimera = not secreto.strip()
        self._clave_codigo = _SAL_EFIMERA if self._sal_efimera else secreto.encode("utf-8")

        acceso_cfg = config.get("acceso", {})
        self._longitud_codigo = int(acceso_cfg.get("longitud_codigo", 6))
        self._validez_min = int(acceso_cfg.get("validez_min", 10))
        self._intentos_max = int(acceso_cfg.get("intentos_max", 5))
        self._roles_permitidos = tuple(config.get("roles_permitidos", ["lider", "gestor", "administrador"]))

    @property
    def sal_efimera(self) -> bool:
        """Verdadero si no hay secreto configurado y se usa la sal aleatoria del proceso."""
        return self._sal_efimera

    def _hash_codigo(self, codigo: str) -> str:
        return hmac.new(self._clave_codigo, codigo.encode("utf-8"), hashlib.sha256).hexdigest()

    def _hash_token(self, token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def solicitar_codigo(self, correo: str) -> dict[str, Any]:
        """Envía un código de un solo uso por WhatsApp si la cuenta es válida; la respuesta es igual para todos.

        T-533: sin WhatsApp falla igual para todos antes de buscar el correo (R1); con cualquier otro correo se
        guarda un código fantasma (R8); un fallo del envío no distingue la cuenta (R1b). La auditoría identifica
        al actor con el HMAC del correo, nunca con el correo ni con un resumen sin clave (A15).
        """
        correo_normalizado = correo.strip().lower()
        # R8b: el formato se comprueba antes de todo lo demás; no se audita, no se consulta ni se envía nada.
        if not _correo_bien_formado(correo_normalizado):
            raise ErrorSesion("correo_invalido", TEXTO_CORREO_INVALIDO)
        huella = hmac.new(self._clave_codigo, correo_normalizado.encode("utf-8"), hashlib.sha256).hexdigest()
        actor_token = huella[:16]
        respuesta_comun = {"ok": True, "mensaje": "Si el correo está registrado, recibirás un código por WhatsApp."}

        def _auditar(rol: str, resultado: str, instante: datetime, accion: str = "solicitud_codigo_panel") -> None:
            if self._seguridad is not None and hasattr(self._seguridad, "auditar"):
                self._seguridad.auditar({
                    "actor_token": actor_token,
                    "rol": rol,
                    "accion": accion,
                    "resultado": resultado,
                    "instante": instante,
                })

        # R1: un canal que dice no poder enviar corta antes de buscar el correo. Sin envio_disponible, como hoy.
        envio_disponible = getattr(self._canal, "envio_disponible", None) if self._canal is not None else None
        if callable(envio_disponible) and not envio_disponible():
            _auditar("desconocido", "whatsapp_no_disponible", datetime.now(timezone.utc))
            raise ErrorSesion("whatsapp_no_disponible", TEXTO_WHATSAPP_NO_DISPONIBLE_ACCESO)

        usuario: Mapping[str, Any] | None = None
        if self._seguridad is not None and hasattr(self._seguridad, "obtener_usuario_por_correo"):
            usuario = self._seguridad.obtener_usuario_por_correo(correo_normalizado)

        es_valido = (
            usuario is not None
            and bool(usuario.get("activo", True))
            and str(usuario.get("rol", "")) in self._roles_permitidos
        )

        # Generar código de 6 dígitos numéricos; para un correo no válido nadie lo recibe (R8).
        codigo_num = f"{secrets.randbelow(10 ** self._longitud_codigo):0{self._longitud_codigo}d}"
        codigo_hash = self._hash_codigo(codigo_num)
        codigo_id = secrets.token_hex(16)

        ahora = datetime.now(timezone.utc)
        expira_en = ahora + timedelta(minutes=self._validez_min)

        if not es_valido or usuario is None:
            self._persistencia.guardar_codigo(codigo_id, "fantasma:" + huella, codigo_hash, expira_en)
            _auditar("desconocido", "no_encontrado", ahora, accion="solicitud_codigo_desconocido")
            return respuesta_comun

        usuario_id = str(usuario["usuario_id"])
        self._persistencia.guardar_codigo(codigo_id, usuario_id, codigo_hash, expira_en)

        # Enviar plantilla codigo_acceso_panel por WhatsApp al número del usuario
        telefono = str(usuario.get("telefono") or usuario.get("numero") or "")
        if self._canal is not None and hasattr(self._canal, "enviar_plantilla"):
            from features.canal_whatsapp.canal_whatsapp_service import ErrorCanalWhatsapp, Plantilla
            plantilla = Plantilla(
                nombre="codigo_acceso_panel",
                idioma="es",
                variables=(codigo_num,),
            )
            try:
                self._canal.enviar_plantilla(telefono, plantilla)
            except ErrorCanalWhatsapp:
                # R1b: el fallo se audita y la respuesta es la misma que para un correo sin cuenta.
                _auditar(str(usuario.get("rol")), "envio_fallido", ahora)
                return respuesta_comun

        _auditar(str(usuario.get("rol")), "enviado", ahora)
        return respuesta_comun

    def verificar_codigo(self, correo: str, codigo: str) -> tuple[Sesion, str]:
        """Verifica el código, crea la sesión de 12 horas y devuelve (Sesion, cookie_valor).

        T-533 R9: el correo se resuelve igual que al pedir el código (cuenta válida o fantasma) y sigue el mismo
        camino de mensajes y de intentos; un código fantasma nunca abre sesión.
        """
        correo_normalizado = correo.strip().lower()
        huella = hmac.new(self._clave_codigo, correo_normalizado.encode("utf-8"), hashlib.sha256).hexdigest()

        usuario: Mapping[str, Any] | None = None
        if self._seguridad is not None and hasattr(self._seguridad, "obtener_usuario_por_correo"):
            usuario = self._seguridad.obtener_usuario_por_correo(correo_normalizado)

        es_valido = (
            usuario is not None
            and bool(usuario.get("activo", True))
            and str(usuario.get("rol", "")) in self._roles_permitidos
        )
        usuario_id = str(usuario["usuario_id"]) if es_valido and usuario is not None else "fantasma:" + huella
        registro_codigo = self._persistencia.obtener_codigo_activo(usuario_id)

        if not registro_codigo:
            raise ErrorSesion("codigo_expirado", "El código ha expirado o no existe.")

        ahora = datetime.now(timezone.utc)
        if ahora > registro_codigo["expira_en"]:
            raise ErrorSesion("codigo_expirado", "El código ha expirado.")

        if registro_codigo["intentos"] >= self._intentos_max:
            raise ErrorSesion("demasiados_intentos", "Código bloqueado por superar el número máximo de intentos.")

        # Incrementar intentos antes de validar
        intentos_actuales = self._persistencia.incrementar_intentos(registro_codigo["codigo_id"])
        if intentos_actuales > self._intentos_max:
            raise ErrorSesion("demasiados_intentos", "Código bloqueado por superar el número máximo de intentos.")

        codigo_hash_esperado = self._hash_codigo(codigo.strip())
        coincide = hmac.compare_digest(registro_codigo["codigo_hash"], codigo_hash_esperado)
        if not coincide or not es_valido or usuario is None:
            if intentos_actuales >= self._intentos_max:
                raise ErrorSesion("demasiados_intentos", "Código bloqueado por superar el número máximo de intentos.")
            raise ErrorSesion("codigo_invalido", "Código incorrecto.")

        # Código correcto: marcar como usado y crear sesión
        self._persistencia.marcar_codigo_usado(registro_codigo["codigo_id"], ahora)

        cookie_token = secrets.token_urlsafe(32)
        sesion_hash = self._hash_token(cookie_token)
        csrf_token = secrets.token_hex(16)
        expira_sesion = ahora + timedelta(hours=self._duracion_h)

        rol = str(usuario.get("rol", "gestor"))
        zonas = tuple(str(z) for z in usuario.get("zonas", ()))

        self._persistencia.guardar_sesion(
            sesion_hash,
            usuario_id,
            csrf_token,
            rol,
            zonas,
            ahora,
            expira_sesion,
        )

        sesion = Sesion(
            usuario_id=usuario_id,
            rol=rol,
            zonas=zonas,
            expira_en=expira_sesion,
            csrf=csrf_token,
        )

        return sesion, cookie_token

    def validar_sesion(self, cookie_token: str) -> Sesion:
        """Comprueba y devuelve una sesión activa."""
        if not cookie_token:
            raise ErrorSesion("sin_sesion", "No se proporcionó token de sesión.")

        sesion_hash = self._hash_token(cookie_token)
        datos = self._persistencia.obtener_sesion(sesion_hash)
        if not datos or datos.get("cerrada_en") is not None:
            raise ErrorSesion("sesion_invalida", "Sesión inválida o cerrada.")

        ahora = datetime.now(timezone.utc)
        if ahora > datos["expira_en"]:
            raise ErrorSesion("sesion_expirada", "La sesión ha expirado.")

        return Sesion(
            usuario_id=datos["usuario_id"],
            rol=datos["rol"],
            zonas=datos["zonas"],
            expira_en=datos["expira_en"],
            csrf=datos["csrf"],
        )

    def cerrar_sesion(self, cookie_token: str) -> None:
        """Cierra la sesión actual y revoca los dispositivos del usuario (RF-PAN-11)."""
        sesion_hash = self._hash_token(cookie_token)
        datos = self._persistencia.obtener_sesion(sesion_hash)
        ahora = datetime.now(timezone.utc)
        self._persistencia.cerrar_sesion(sesion_hash, ahora)
        if datos and "usuario_id" in datos:
            self._persistencia.revocar_dispositivos_de_usuario(datos["usuario_id"], ahora)
