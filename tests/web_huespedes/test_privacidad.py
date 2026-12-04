# ¤web-huespedes
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-495: página de privacidad con los contenidos del art. 12 (RF-PRIV-01). Datos sintéticos."""
from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Any

import pytest
from fastapi.testclient import TestClient

from features.web_huespedes.web_huespedes_service import WebHuespedesService, cargar_config

TITULO = "Cómo cuidamos tus datos"
PESTANA = "Cómo cuidamos tus datos — Glamping Imbabura"
NO_DISPONIBLE = "Esta página no está disponible por ahora. Escríbenos por WhatsApp y te ayudamos."
NOMBRE = "Responsable Sintético de Prueba"
DOMICILIO = "Calle Ficticia 123, Ciudad de Prueba"
TELEFONO = "+593990000000"
CORREO = "privacidad@example.test"
PAIS = "Paisdeprueba"
CONTRATO = "PRIVACIDAD_CONTRATO_ARCHIVADO"
VALORES = {
    "PRIVACIDAD_RESPONSABLE": NOMBRE,
    "PRIVACIDAD_DOMICILIO": DOMICILIO,
    "PRIVACIDAD_TELEFONO": TELEFONO,
    "PRIVACIDAD_CORREO": CORREO,
    "PRIVACIDAD_PAIS": PAIS,
    "PRIVACIDAD_DELEGADO": "",
    CONTRATO: "1",
}
VOZ = (
    "Nuestro proveedor de inteligencia artificial convierte tus notas de voz en texto antes de que "
    "podamos revisar si traen datos sensibles."
)
AUTORIDAD = "la Autoridad de Protección de Datos Personales (Superintendencia de Protección de Datos Personales)"
SIN_DELEGADO = "No hemos designado un delegado de protección de datos."
PUNTOS = (
    ("Quién es responsable.", f"{NOMBRE}, {DOMICILIO}, teléfono {TELEFONO}, correo {CORREO}."),
    ("Para qué los usamos.", "Atender tus consultas, cotizar, reservar y acompañar tu estadía."),
    ("Base legal.", "Lo que pides antes de reservar y el cumplimiento de tu reserva (LOPDP, art. 7, numeral 5). Para enviarte publicidad te pediríamos un permiso aparte."),
    ("Qué hacemos con ellos.", "Los recibimos por WhatsApp, los guardamos, los usamos para responderte y para tu reserva, y los borramos al vencer su plazo."),
    ("Dónde constan.", "En nuestras bases de datos de atención y reservas."),
    ("De dónde vienen.", "De ti. Si reservas por otro medio, de ese sistema de reservas."),
    ("A quién llegan.", "WhatsApp (Meta), para entregar los mensajes; Google, que presta el servicio de inteligencia artificial, incluida la conversión de tus notas de voz en texto, y de alojamiento; nuestro sistema de reservas y nuestro sistema de clientes."),
    ("Envío a otro país.", f"El servicio de inteligencia artificial procesa tus mensajes en {PAIS}. Hay un contrato de tratamiento de datos con el proveedor."),
    ("Cuánto tiempo.", "Audios: nuestra copia, hasta 24 horas. Fotos, documentos y comprobantes: 30 días después de tu salida si reservaste por este chat; en los demás casos, 30 días después de tu último mensaje. El proveedor de inteligencia artificial puede guardar hasta 90 días un mensaje marcado como posible abuso. Mensajes, datos de contacto y datos de tu reserva que la ley tributaria no exija conservar: 12 meses después de tu salida si reservaste por este chat; en los demás casos, 12 meses después de tu último mensaje. Los datos que exige la ley tributaria, como los de facturación, el plazo que ella fije, aunque sea mayor."),
    ("Datos sensibles y de salud.", f"No los pedimos. Si los detectamos, te atiende una persona; puede que no los detectemos todos. {VOZ}"),
    ("Si no nos das tus datos", "no podemos cotizar ni reservar. Si son inexactos, la reserva puede fallar."),
    ("Otros usos.", "Ninguno sin informarte antes."),
    ("Delegado de protección de datos.", SIN_DELEGADO),
    ("Tus derechos.", f"Acceder, rectificar, actualizar, eliminar, oponerte, pedir la suspensión del tratamiento, llevar tus datos a otro proveedor y no quedar sujeto a decisiones solo automáticas. Escribe a {CORREO}. Eliminación y rectificación se atienden en 15 días; la eliminación no tiene costo."),
    ("Permisos.", "Cuando algo dependa de tu permiso, puedes retirarlo en cualquier momento."),
    ("Reclamos.", f"Ante nosotros en {CORREO} y ante {AUTORIDAD}."),
    ("Decisiones automáticas.", "El asistente responde de forma automática; no decide por sí solo nada que te afecte legalmente. Puedes pedir una persona escribiendo PERSONA."),
)


# ¤web-huespedes
class _Pagina(HTMLParser):
    """Recoge el ``h1``, el ``title`` y los puntos de las listas ordenadas."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.h1: list[str] = []
        self.title = ""
        self.listas: list[list[dict[str, Any]]] = []
        self._abiertas: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "h1":
            self.h1.append("")
        elif tag == "ol":
            self.listas.append([])
        elif tag == "li" and "ol" in self._abiertas:
            self.listas[-1].append({"texto": "", "strong": "", "enlaces": []})
        elif tag == "a" and "li" in self._abiertas and self.listas and self.listas[-1]:
            self.listas[-1][-1]["enlaces"].append(dict(attrs).get("href") or "")
        if tag in ("h1", "title", "ol", "li", "strong"):
            self._abiertas.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in self._abiertas:
            del self._abiertas[len(self._abiertas) - 1 - self._abiertas[::-1].index(tag)]

    def handle_data(self, data: str) -> None:
        if "h1" in self._abiertas:
            self.h1[-1] += data
        if "title" in self._abiertas:
            self.title += data
        if "ol" in self._abiertas and "li" in self._abiertas:
            punto = self.listas[-1][-1]
            punto["texto"] += data
            if "strong" in self._abiertas:
                punto["strong"] += data


# ¤web-huespedes
def _plano(texto: str) -> str:
    return " ".join(texto.split())


# ¤web-huespedes
@pytest.fixture
def pedir(monkeypatch: pytest.MonkeyPatch):
    """Pide ``/privacidad`` con las variables dadas; ``None`` quita la variable."""

    def _pedir(limite: int = 100, veces: int = 1, **cambios: str | None):
        for nombre, valor in {**VALORES, **cambios}.items():
            if valor is None:
                monkeypatch.delenv(nombre, raising=False)
            else:
                monkeypatch.setenv(nombre, valor)
        config = dict(cargar_config())
        config["limites"] = {"por_ip_minuto": limite, "ip_hmac_secreto": "sal-de-prueba-t495"}
        cliente = TestClient(WebHuespedesService(config).crear_app())
        respuestas = [cliente.get("/privacidad", headers={"x-forwarded-for": "198.51.100.7"}) for _ in range(veces)]
        return respuestas if veces > 1 else respuestas[0]

    return _pedir


# ¤web-huespedes
def _pagina(respuesta: Any) -> _Pagina:
    assert respuesta.status_code == 200, f"GET /privacidad respondió {respuesta.status_code}"
    pagina = _Pagina()
    pagina.feed(respuesta.text)
    return pagina


# ¤web-huespedes
def _puntos(respuesta: Any) -> list[dict[str, Any]]:
    listas = _pagina(respuesta).listas
    assert len(listas) == 1 and len(listas[0]) == 17, "no hay una sola lista ordenada de 17 puntos"
    return listas[0]


# ¤web-huespedes
def _cerrada(respuesta: Any, caso: str) -> None:
    assert respuesta.status_code == 503, f"{caso}: respondió {respuesta.status_code}"
    assert NO_DISPONIBLE in _plano(respuesta.text), f"{caso}: falta el mensaje"
    assert respuesta.headers.get("cache-control") == "no-store", f"{caso}: falta no-store"
    assert TITULO not in respuesta.text, f"{caso}: enseña el aviso"


# ¤web-huespedes
def test_r1_contenidos(pedir) -> None:
    obtenidos = [_plano(p["texto"]) for p in _puntos(pedir())]
    assert obtenidos == [f"{rotulo} {texto}" for rotulo, texto in PUNTOS]


# ¤web-huespedes
def test_r2_falla_cerrada(pedir) -> None:
    _cerrada(pedir(PRIVACIDAD_CORREO=None), "sin correo")
    for variable in ("PRIVACIDAD_RESPONSABLE", "PRIVACIDAD_DOMICILIO", "PRIVACIDAD_TELEFONO", "PRIVACIDAD_CORREO", "PRIVACIDAD_PAIS"):
        for valor in ("", "${" + variable + "}"):
            _cerrada(pedir(**{variable: valor}), f"{variable}={valor!r}")


# ¤web-huespedes
def test_r3_delegado(pedir) -> None:
    punto = _plano(_puntos(pedir(PRIVACIDAD_DELEGADO=""))[12]["texto"])
    assert punto == f"Delegado de protección de datos. {SIN_DELEGADO}"


# ¤web-huespedes
def test_r4_escape(pedir) -> None:
    respuesta = pedir(PRIVACIDAD_RESPONSABLE="<script>alerta</script>")
    assert respuesta.status_code == 200, f"respondió {respuesta.status_code}"
    assert "<script>alerta" not in respuesta.text
    assert "&lt;script&gt;alerta" in respuesta.text


# ¤web-huespedes
def test_r5_sin_rastreo(pedir) -> None:
    respuesta = pedir()
    assert respuesta.status_code == 200, f"respondió {respuesta.status_code}"
    assert "set-cookie" not in respuesta.headers
    cuerpo = respuesta.text.casefold()
    for prohibido in ("<script", "<form"):
        assert prohibido not in cuerpo, prohibido
    assert not re.search(r"(?:src|href)\s*=\s*[\"'](?:https?:)?//", cuerpo), "recurso externo"


# ¤web-huespedes
def test_r6_calificativos(pedir) -> None:
    respuesta = pedir()
    assert respuesta.status_code == 200, f"respondió {respuesta.status_code}"
    for tronco in ("adecuad", "conforme", "garantiz"):
        assert tronco not in respuesta.text.casefold(), tronco


# ¤web-huespedes
def test_r7_limite(pedir) -> None:
    codigos = [r.status_code for r in pedir(limite=2, veces=3)]
    assert codigos == [200, 200, 429], codigos


# ¤web-huespedes
def test_r2_sin_contrato_archivado(pedir) -> None:
    for valor in (None, "", "0", "true"):
        _cerrada(pedir(**{CONTRATO: valor}), f"contrato={valor!r}")


# ¤web-huespedes
def test_r1_voz(pedir) -> None:
    puntos = [_plano(p["texto"]) for p in _puntos(pedir())]
    assert "incluida la conversión de tus notas de voz en texto" in puntos[6]
    assert puntos[9].endswith(VOZ)


# ¤web-huespedes
def test_r1_autoridad(pedir) -> None:
    assert AUTORIDAD in _plano(_puntos(pedir())[15]["texto"])


# ¤web-huespedes
def test_r8_estructura(pedir) -> None:
    respuesta = pedir()
    pagina = _pagina(respuesta)
    assert [_plano(h) for h in pagina.h1] == [TITULO]
    assert [_plano(p["strong"]) for p in _puntos(respuesta)] == [rotulo for rotulo, _ in PUNTOS]
    assert _plano(pagina.title) == PESTANA


# ¤web-huespedes
def test_r9_enlaces(pedir) -> None:
    puntos = _puntos(pedir())
    for numero in (1, 14, 16):
        assert f"mailto:{CORREO}" in puntos[numero - 1]["enlaces"], f"punto {numero} sin mailto"
    assert f"tel:{TELEFONO}" in puntos[0]["enlaces"], "punto 1 sin tel"


# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
