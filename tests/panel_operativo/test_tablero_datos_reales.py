# ¤panel-operativo
# ¤¤qa-engineer
# © 2026 Juan Carlos Proaño. Todos los derechos reservados.
"""T-438: el tablero de comisiones muestra solo datos reales (RF-PAN-04, RF-ARM-08). Datos sintéticos."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient

from features.arm_jarvis.arm_jarvis_service import EstadoVenta, Tablero, Venta, VentaExtraida
from features.panel_operativo.bff_internal import crear_app_panel
from features.panel_operativo.panel_operativo_service import ErrorPanel, PanelOperativoService, cargar_config
from features.panel_operativo.tipos import Sesion
from tests.conftest import RAIZ
from tests.panel_operativo.dobles import (
    DobleArmJarvisService,
    DobleCanalWhatsappService,
    DobleComisionesService,
    DobleSeguridadService,
)

MENSAJE_FALLA = "No pudimos leer el tablero de comisiones. Inténtalo de nuevo."
CABECERA = ("ventas_mes", "comisiones_validadas", "comisiones_pendientes", "numero_ventas")


# ¤panel-operativo
def _comisiones(lineas=(), pendientes=()) -> DobleComisionesService:
    """Doble de comisiones con solo las líneas dadas: (período, vendedor, monto_venta, monto_comisión)."""
    doble = DobleComisionesService()
    doble._lineas_periodo = {}
    doble._pendientes = {}
    for destino, filas in ((doble._lineas_periodo, lineas), (doble._pendientes, pendientes)):
        for periodo, vendedor, venta, comision in filas:
            destino.setdefault(periodo, []).append(
                {"vendedor_id": vendedor, "monto_venta": venta, "monto_comision": comision, "ajuste_de": None}
            )
    return doble


# ¤panel-operativo
def _venta(venta_id: str, vendedor_id: str, estado: EstadoVenta = EstadoVenta.VALIDADA) -> Venta:
    instante = datetime(2026, 10, 5, tzinfo=timezone.utc)
    extraida = VentaExtraida(
        cliente_token="cliente_sintetico",
        telefono_cliente_token=None,
        producto="producto_sintetico",
        propiedad_id="p_x",
        monto=Decimal("100.00"),
        moneda="USD",
        fecha_venta=date(2026, 10, 5),
        confianza=0.9,
        campos_faltantes=(),
        es_venta=True,
    )
    return Venta(
        venta_id=venta_id,
        ticket=venta_id,
        vendedor_id=vendedor_id,
        extraida=extraida,
        texto_original_token="texto_sintetico",
        estado=estado,
        comision_estimada=Decimal("10.00"),
        comision_fijada=None,
        reserva_ref=None,
        creada=instante,
        actualizada=instante,
    )


# ¤panel-operativo
class _ArmPaginado(DobleArmJarvisService):
    """ARM con las páginas dadas; después de la última, páginas vacías."""

    def __init__(self, *paginas, propiedades=()) -> None:
        super().__init__()
        self.paginas = [tuple(p) for p in paginas]
        self.propiedades = tuple(propiedades)
        self.llamadas: list[tuple] = []
        self.periodos_tablero: list[str] = []

    def listar(self, estado=None, vendedor_id=None, periodo=None, pagina=1):
        self.llamadas.append((periodo, pagina))
        filas = self.paginas[pagina - 1] if 0 < pagina <= len(self.paginas) else ()
        return tuple(
            v for v in filas
            if (estado is None or v.estado == estado) and (vendedor_id is None or v.vendedor_id == vendedor_id)
        )

    def tablero(self, periodo: str) -> Tablero:
        self.periodos_tablero.append(periodo)
        return Tablero(periodo=periodo, ventas_por_propiedad=self.propiedades)


# ¤panel-operativo
def _tablero(periodo: str = "2026-10", *, comisiones, arm) -> dict:
    servicio = PanelOperativoService(
        cargar_config(),
        seguridad=DobleSeguridadService(),
        canal=DobleCanalWhatsappService(),
        comisiones=comisiones,
        arm=arm,
    )
    sesion = Sesion("usr_lider", "lider", (), datetime.now(timezone.utc) + timedelta(hours=1), "csrf")
    return servicio.tablero_comisiones(sesion, periodo)


# ¤panel-operativo
def _mes(tablero: dict, mes: str) -> tuple:
    puntos = {p["mes"]: p for p in tablero["ventas_por_mes"]}
    assert mes in puntos, f"falta el mes {mes} en la serie"
    return puntos[mes]["total_ventas"], puntos[mes]["total_comisiones"]


# ¤panel-operativo
def _filas(tablero: dict) -> dict:
    filas = {f["vendedor_id"]: f for f in tablero["ventas_por_vendedor"]}
    assert len(filas) == len(tablero["ventas_por_vendedor"]), "hay vendedores repetidos"
    return filas


# ¤panel-operativo
def test_r1_mes_vacio() -> None:
    tablero = _tablero(comisiones=DobleComisionesService(), arm=DobleArmJarvisService())
    assert [p["mes"] for p in tablero["ventas_por_mes"]] == ["2026-08", "2026-09", "2026-10"]
    assert _mes(tablero, "2026-08") == (None, None)
    assert _mes(tablero, "2026-09") == (None, None)
    assert _mes(tablero, "2026-10") == ("850.00", "65.00")


# ¤panel-operativo
def test_r2_mes_con_datos() -> None:
    comisiones = _comisiones(lineas=[("2026-09", "usr_a", "300.00", "30.00")])
    tablero = _tablero(comisiones=comisiones, arm=_ArmPaginado())
    assert _mes(tablero, "2026-09") == ("300.00", "30.00")


# ¤panel-operativo
def test_r1_solo_pendiente() -> None:
    comisiones = _comisiones(pendientes=[("2026-09", "usr_a", "90.00", "9.00")])
    tablero = _tablero(comisiones=comisiones, arm=_ArmPaginado())
    assert _mes(tablero, "2026-09") == ("0.00", "0.00")


# ¤panel-operativo
def test_r1_cabecera_vacia() -> None:
    tablero = _tablero("2027-05", comisiones=DobleComisionesService(), arm=DobleArmJarvisService())
    assert {clave: tablero[clave] for clave in CABECERA} == dict.fromkeys(CABECERA)


# ¤panel-operativo
def test_r1_sin_comisiones() -> None:
    tablero = _tablero(comisiones=None, arm=DobleArmJarvisService())
    assert {clave: tablero[clave] for clave in CABECERA} == dict.fromkeys(CABECERA)
    for mes in ("2026-08", "2026-09", "2026-10"):
        assert _mes(tablero, mes) == (None, None)


# ¤panel-operativo
def test_r3_vendedores_del_arm() -> None:
    comisiones = _comisiones(lineas=[("2026-10", "usr_otro", "100.00", "10.00")])
    arm = _ArmPaginado([_venta("v1", "usr_otro")])
    filas = _filas(_tablero(comisiones=comisiones, arm=arm))
    assert list(filas) == ["usr_otro"]
    fila = filas["usr_otro"]
    assert (fila["nombre"], fila["monto_total"], fila["comision_total"]) == ("usr_otro", "100.00", "10.00")
    assert (fila["ventas"], fila["pendientes"], fila["comision_pendiente"]) == (1, 0, "0.00")


# ¤panel-operativo
def test_r3_segunda_pagina() -> None:
    comisiones = _comisiones(lineas=[
        ("2026-10", "usr_a", "100.00", "10.00"),
        ("2026-10", "usr_b", "200.00", "20.00"),
    ])
    arm = _ArmPaginado([_venta("v1", "usr_a")], [_venta("v2", "usr_b")])
    filas = _filas(_tablero(comisiones=comisiones, arm=arm))
    assert set(filas) == {"usr_a", "usr_b"}
    assert {periodo for periodo, _ in arm.llamadas} == {"2026-10"}


# ¤panel-operativo
def test_r3_termina() -> None:
    class _ArmRepite(_ArmPaginado):
        def listar(self, estado=None, vendedor_id=None, periodo=None, pagina=1):
            self.llamadas.append((periodo, pagina))
            assert len(self.llamadas) < 5, "quinta llamada a listar: la lectura no termina"
            return (_venta("v1", "usr_a", EstadoVenta.POR_VALIDAR),)

    arm = _ArmRepite()
    try:
        tablero = _tablero(comisiones=_comisiones(), arm=arm)
    except Exception as exc:
        raise AssertionError(f"el tablero no terminó tras {len(arm.llamadas)} llamadas: {exc!r}") from exc
    assert len(arm.llamadas) == 2, f"llamadas a listar: {len(arm.llamadas)}"
    assert _filas(tablero)["usr_a"]["pendientes"] == 1


# ¤panel-operativo
def test_r3_omite_vendedor_sin_datos() -> None:
    arm = _ArmPaginado([_venta("v1", "usr_sin"), _venta("v2", "usr_pend", EstadoVenta.POR_VALIDAR)])
    filas = _filas(_tablero(comisiones=_comisiones(), arm=arm))
    assert list(filas) == ["usr_pend"]
    assert filas["usr_pend"]["pendientes"] == 1


# ¤panel-operativo
def test_r4_conteo() -> None:
    comisiones = _comisiones(pendientes=[("2026-10", "usr_a", "200.00", "20.00")])
    arm = _ArmPaginado([
        _venta("v1", "usr_a", EstadoVenta.POR_VALIDAR),
        _venta("v2", "usr_a", EstadoVenta.POR_VALIDAR),
        _venta("v3", "usr_a"),
    ])
    filas = _filas(_tablero(comisiones=comisiones, arm=arm))
    assert "usr_a" in filas, "falta la fila del vendedor del ARM"
    assert filas["usr_a"]["pendientes"] == 2


# ¤panel-operativo
def test_r5_propiedades() -> None:
    arm = _ArmPaginado(propiedades=(("p_x", Decimal("123.4")),))
    tablero = _tablero(comisiones=_comisiones(), arm=arm)
    assert tablero["ventas_por_propiedad"] == [
        {"propiedad_id": "p_x", "nombre": "p_x", "ventas": None, "monto_total": "123.40"}
    ]
    assert arm.periodos_tablero == ["2026-10"]


# ¤panel-operativo
def test_r6_sin_arm() -> None:
    tablero = _tablero(comisiones=DobleComisionesService(), arm=None)
    assert tablero["ventas_por_vendedor"] == []
    assert tablero["ventas_por_propiedad"] == []


# ¤panel-operativo
def _exigir_no_disponible(*, comisiones, arm) -> None:
    try:
        tablero = _tablero(comisiones=comisiones, arm=arm)
    except ErrorPanel as exc:
        assert (exc.codigo, exc.mensaje_usuario) == ("tablero_no_disponible", MENSAJE_FALLA)
    except Exception as exc:
        raise AssertionError(f"se esperaba ErrorPanel y salió {exc!r}") from exc
    else:
        raise AssertionError(f"devolvió un tablero pese a la falla: {tablero}")


# ¤panel-operativo
def _lanzar(*args, **kwargs):
    raise RuntimeError("falla sintética")


# ¤panel-operativo
def test_r8_falla_comisiones() -> None:
    comisiones = DobleComisionesService()
    comisiones.resumen = _lanzar
    _exigir_no_disponible(comisiones=comisiones, arm=DobleArmJarvisService())


# ¤panel-operativo
def test_r8_falla_listado() -> None:
    arm = DobleArmJarvisService()
    arm.listar = _lanzar
    _exigir_no_disponible(comisiones=DobleComisionesService(), arm=arm)


# ¤panel-operativo
def test_r8_falla_propiedades() -> None:
    arm = DobleArmJarvisService()
    arm.tablero = _lanzar
    _exigir_no_disponible(comisiones=DobleComisionesService(), arm=arm)


# ¤panel-operativo
def _pantalla() -> str:
    """Fuente de P-05 sin comentarios, para que un comentario no satisfaga el árbitro."""
    texto = (Path(RAIZ) / "features" / "panel_operativo" / "ui" / "p05_tablero.ts").read_text(encoding="utf-8")
    sin_bloques = re.sub(r"/\*.*?\*/", "", texto, flags=re.DOTALL)
    return re.sub(r"^[ \t]*//.*$", "", sin_bloques, flags=re.MULTILINE)


# ¤panel-operativo
def test_r1_interfaz_sin_datos() -> None:
    texto = _pantalla()
    campos = {
        "MetricaTablero": CABECERA,
        "VentaPorMes": ("total_ventas", "total_comisiones"),
        "VentaPorPropiedad": ("ventas",),
        "VentaPorVendedor": ("ventas", "monto_total", "comision_total", "comision_pendiente"),
    }
    for interfaz, nombres in campos.items():
        bloque = re.search(rf"interface {interfaz}\s*\{{(.*?)\}}", texto, re.DOTALL)
        assert bloque, f"falta la interfaz {interfaz}"
        for nombre in nombres:
            tipo = re.search(rf"\b{nombre}\s*:\s*([^;\n]+)", bloque[1])
            assert tipo and re.search(r"\bnull\b", tipo[1]), f"{interfaz}.{nombre} no admite null"
    assert "Sin datos" in texto
    for valor in [f"metricas.{c}" for c in CABECERA] + ["p.ventas", "v.ventas", "v.monto_total", "v.comision_total", "v.comision_pendiente"]:
        directo = re.search(rf">\s*(?:USD\s*)?\$\{{\s*{re.escape(valor)}\s*\}}", texto)
        assert not directo, f"{valor} se muestra sin comprobar null"


# ¤panel-operativo
def test_r9_rotulos() -> None:
    texto = _pantalla()
    for rotulo, fila in (("Vendedor: ", "v"), ("Propiedad: ", "p")):
        assert re.search(rf"{rotulo}\$\{{[^}}\n]*\b{fila}\.nombre\b", texto), f"falta el rótulo «{rotulo}»"
        assert not re.search(rf">\s*\$\{{\s*{fila}\.nombre\s*\}}", texto), f"{fila}.nombre sin rótulo"


# ¤panel-operativo
def test_r3_montos_sin_datos() -> None:
    arm = _ArmPaginado([_venta("v1", "usr_pend", EstadoVenta.POR_VALIDAR)])
    filas = _filas(_tablero(comisiones=_comisiones(), arm=arm))
    assert "usr_pend" in filas, "falta la fila del vendedor con una venta por validar"
    fila = filas["usr_pend"]
    claves = ("monto_total", "comision_total", "comision_pendiente", "ventas")
    assert {clave: fila[clave] for clave in claves} == dict.fromkeys(claves)
    assert fila["pendientes"] == 1


# ¤panel-operativo
def test_r8_respuesta_endpoint() -> None:
    comisiones = DobleComisionesService()
    comisiones.resumen = _lanzar
    canal = DobleCanalWhatsappService()
    servicio = PanelOperativoService(
        cargar_config(),
        seguridad=DobleSeguridadService(),
        canal=canal,
        comisiones=comisiones,
        arm=DobleArmJarvisService(),
    )
    cliente = TestClient(crear_app_panel(servicio), raise_server_exceptions=False)
    servicio.solicitar_codigo("lider@glamping.ec")
    codigo = canal.plantillas_enviadas[-1][1].variables[0]
    entrada = cliente.post("/panel/api/sesion", json={"correo": "lider@glamping.ec", "codigo": codigo})
    assert entrada.status_code == 200

    respuesta = cliente.get("/panel/api/comisiones/tablero?periodo=2026-10")

    assert respuesta.status_code >= 400, f"respondió {respuesta.status_code}"
    assert MENSAJE_FALLA in respuesta.text, respuesta.text
    assert "ventas_por_" not in respuesta.text


# ¤panel-operativo
def test_r1_subtitulo_sin_datos() -> None:
    texto = _pantalla()
    assert "reservas registradas" not in texto, "el subtítulo cuenta reservas, no ventas"
    assert not re.search(r"celdaConteo\(metricas\.numero_ventas\)[^`\n]*registradas", texto), "interpola sin comprobar null"
    funcion = re.search(r"function subtituloVentas\(.*?\n\}", texto, re.DOTALL)
    assert funcion, "falta subtituloVentas"
    assert "subtituloVentas(metricas.numero_ventas)" in texto, "la tarjeta no usa subtituloVentas"
    esperado = ["Sin datos de ventas", "0 ventas registradas", "1 venta registrada", "2 ventas registradas"]
    node = shutil.which("node")
    if node is None:
        for frase in ("Sin datos de ventas", "1 venta registrada", "ventas registradas"):
            assert frase in funcion[0], f"falta «{frase}»"
        return
    codigo = re.sub(r"\(valor: [^)]*\)(: string)?", "(valor)", funcion[0]).replace("export ", "")
    guion = codigo + "\nconsole.log(JSON.stringify([null, 0, 1, 2].map(subtituloVentas)));"
    salida = subprocess.run([node, "-e", guion], capture_output=True, text=True, check=True).stdout
    assert json.loads(salida) == esperado
