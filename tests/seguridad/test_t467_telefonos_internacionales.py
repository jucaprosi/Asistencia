# ¤seguridad-canal
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-467: teléfonos internacionales y ecuatorianos escritos con separadores (RF-SEC-05, RF-PRIV-01)."""
from __future__ import annotations

import re

import pytest

from features.seguridad.seguridad_service import MensajeLimpio, SeguridadService
from tests.seguridad.dobles import DobleObservabilidad

UN_TOKEN = re.compile(r"\[TELEFONO_\d+\]")
CONVERSACION = "conv_t467"


# ¤seguridad-canal
def _filtrar(texto: str) -> tuple[str, SeguridadService]:
    """Pasa el texto por la compuerta de entrada con un servicio nuevo."""
    servicio = SeguridadService({}, observabilidad=DobleObservabilidad())
    resultado = servicio.filtrar_entrada("+593990000467", texto, conversacion_id=CONVERSACION)
    assert isinstance(resultado, MensajeLimpio), resultado
    return resultado.texto_tokenizado, servicio


# ¤seguridad-canal
def _exigir_un_token(numero: str) -> None:
    salida, _ = _filtrar(numero)
    assert UN_TOKEN.fullmatch(salida), f"{numero!r} salió como {salida!r}"


# ¤seguridad-canal
def _exigir_intacto(texto: str) -> None:
    salida, _ = _filtrar(texto)
    assert salida == texto, f"{texto!r} salió como {salida!r}"


# ¤seguridad-canal
def _exigir_telefono_con_fecha_intacta(numero: str, fecha: str) -> None:
    salida, _ = _filtrar(f"{numero} {fecha}")
    assert re.fullmatch(UN_TOKEN.pattern + " " + re.escape(fecha), salida), (
        f"{numero!r} seguido de {fecha!r} salió como {salida!r}"
    )


# ¤seguridad-canal
def test_es() -> None:
    _exigir_un_token("+34 612 34 56 78")


# ¤seguridad-canal
def test_fr() -> None:
    _exigir_un_token("+33 1 23 45 67 89")


# ¤seguridad-canal
def test_ch() -> None:
    _exigir_un_token("+41 44 668 18 00")


# ¤seguridad-canal
def test_us() -> None:
    _exigir_un_token("+1 (555) 123-4567")


# ¤seguridad-canal
@pytest.mark.parametrize("numero", ["+49 30 901820", "+49.30.901820"])
def test_de(numero: str) -> None:
    _exigir_un_token(numero)


# ¤seguridad-canal
@pytest.mark.parametrize("numero", ["+57 300 123 4567", "+57-300-123-4567"])
def test_co(numero: str) -> None:
    _exigir_un_token(numero)


# ¤seguridad-canal
def test_longitudes() -> None:
    _exigir_un_token("+68212345")
    _exigir_un_token("+34612345678")
    _exigir_intacto("+1234567")


# ¤seguridad-canal
@pytest.mark.parametrize("numero", ["+593991234567", "+593 99 123 4567", "0991234567"])
def test_ecuador(numero: str) -> None:
    _exigir_un_token(numero)


# ¤seguridad-canal
@pytest.mark.parametrize(
    "texto",
    [
        "llego el 2026-12-02",
        "son 1 234 567 dólares",
        "reserva RES-2026-0001",
        "a las 14:30",
        "de 10:00 a 12:30",
    ],
)
def test_no_telefonos(texto: str) -> None:
    _exigir_intacto(texto)


# ¤seguridad-canal
def test_fecha_detras() -> None:
    _exigir_telefono_con_fecha_intacta("+34 612 34 56 78", "2026-12-02")


# ¤seguridad-canal
def test_recorrido() -> None:
    original = "mi número es +33 1 23 45 67 89, gracias"
    salida, servicio = _filtrar(original)
    assert re.fullmatch("mi número es " + UN_TOKEN.pattern + ", gracias", salida), salida
    assert servicio.rehidratar(salida, CONVERSACION) == original


# ¤seguridad-canal
@pytest.mark.parametrize("fecha", ["15/12/2026", "15-12-2026"])
def test_fecha_barras_detras(fecha: str) -> None:
    _exigir_telefono_con_fecha_intacta("+34 612 34 56 78", fecha)


# ¤seguridad-canal
@pytest.mark.parametrize(
    "numero", ["099 123 4567", "099-123-4567", "099.123.4567", "(099) 123 4567"]
)
def test_ecuador_movil_separado(numero: str) -> None:
    _exigir_un_token(numero)


# ¤seguridad-canal
@pytest.mark.parametrize(
    "numero",
    [
        "(02) 234 5678",
        "02 234 5678",
        "02-234-5678",
        "02.234.5678",
        "03 234 5678",
        "04 234 5678",
        "05 234 5678",
        "06 234 5678",
        "07 234 5678",
    ],
)
def test_ecuador_fijo(numero: str) -> None:
    _exigir_un_token(numero)


# ¤seguridad-canal
@pytest.mark.parametrize(
    "texto",
    [
        "son 1 234 567 dólares",
        "llego el 2026-12-02",
        "llego el 02-12-2026",
        "reserva RES-2026-0001",
        "a las 09 30",
        "de 09 30 a 12 30",
    ],
)
def test_ecuador_no_telefonos(texto: str) -> None:
    _exigir_intacto(texto)
    cedula, _ = _filtrar("mi cédula es 0102030405")
    assert re.fullmatch(r"mi cédula es \[DOCUMENTO_\d+\]", cedula), cedula


# ¤seguridad-canal
@pytest.mark.parametrize(
    "numero, fecha",
    [("099 123 4567", "15/12/2026"), ("02 234 5678", "2026-12-02")],
)
def test_ecuador_fecha_detras(numero: str, fecha: str) -> None:
    _exigir_telefono_con_fecha_intacta(numero, fecha)
