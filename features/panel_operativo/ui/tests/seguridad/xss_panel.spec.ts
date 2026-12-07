// © 2026 Juan Carlos Proaño. Todos los derechos reservados.
/**
 * T-551: el panel pinta escapado todo dato del servidor o del usuario (XSS almacenado).
 *
 * Cada campo del inventario de la ficha recibe su propia carga, `<img src=x onerror="window.__xss='campo'">`,
 * para que un fallo diga qué campo quedó sin escapar; en la otra pasada recibe `');window.__xss=1;//`. Después de
 * pintar cada vista se espera a que toda imagen inyectada termine de fallar (su evento `error`) antes de leer
 * `window.__xss`: el `onerror` es asíncrono y leer antes daría un falso verde. El BFF se simula.
 */
import { expect, test, type Page, type Request } from "@playwright/test";

import {
  SESION_GESTORA_ZONA_A,
  abrirPanelLimpio,
  formularioCodigo,
  formularioCorreo,
  simularBff,
  type Rutas,
} from "../utiles";

const carga = (campo: string) => `<img src=x onerror="window.__xss='${campo}'">`;
const CARGA_JS = "');window.__xss=1;//";
const ID = "x');window.__xss=1;//";
// navegar() quita la primera «/» de t.accion antes de usarla: la barra inicial deja intacta la carga de la ficha.
const ACCION = `/${ID}`;
const ID_HANDOFF_NORMAL = "conv-t551";

/** Cuenta los errores de carga de las imágenes antes de que corra su `onerror`. */
async function contarErroresDeImagen(page: Page): Promise<void> {
  await page.addInitScript(() => {
    const w = window as unknown as { __erroresImg: number };
    w.__erroresImg = 0;
    window.addEventListener(
      "error",
      (evento) => {
        if ((evento.target as Element | null)?.tagName === "IMG") w.__erroresImg += 1;
      },
      true,
    );
  });
}

/** Espera a que toda imagen de la página haya fallado y devuelve `window.__xss`. */
async function xssTrasPintar(page: Page): Promise<unknown> {
  await page.waitForFunction(() => {
    const w = window as unknown as { __erroresImg: number };
    return w.__erroresImg >= document.images.length;
  });
  // Un turno más: el despacho del evento (y su onerror) termina antes de esta tarea.
  return page.evaluate(() => new Promise((r) => setTimeout(() => r((window as unknown as { __xss?: unknown }).__xss), 0)));
}

/** Abre una vista por su hash con carga completa: un goto que solo cambia el hash no recarga el panel. */
async function abrirVista(page: Page, vista: string): Promise<void> {
  await page.goto("about:blank");
  await page.goto(`/panel#${vista}`);
}

async function textoPlano(page: Page): Promise<string> {
  return (await page.locator("#app").innerText()).toLowerCase();
}

/** Cada campo de `campos` debe verse literal (sin distinguir mayúsculas: varios se muestran en mayúsculas). */
async function exigirLiterales(page: Page, vista: string, campos: Record<string, string>): Promise<void> {
  const texto = await textoPlano(page);
  const ausentes = Object.entries(campos)
    .filter(([, valor]) => !texto.includes(valor.toLowerCase()))
    .map(([campo]) => campo);
  expect(ausentes, `${vista}: campos que no se ven literales`).toEqual([]);
}

function handoff(c: (campo: string) => string) {
  return {
    conversacion_id: c("h.conversacion_id"),
    propiedad: c("h.propiedad"),
    zona_id: c("h.zona_id"),
    motivo: c("h.motivo"),
    resumen: c("h.resumen"),
    esperando_desde: "2026-12-07T10:00:00+00:00",
    asignado_a: null,
    estado: "esperando",
  };
}

function conversacion(c: (campo: string) => string) {
  return {
    conversacion_id: ID_HANDOFF_NORMAL,
    propiedad: c("conversacionActual.propiedad"),
    huesped_nombre: c("conversacionActual.huesped_nombre"),
    mensajes: [
      { remitente: "huesped", hora: c("m.hora"), texto: c("m.texto") },
      { remitente: c("m.remitente"), hora: "10:00", texto: "hola" },
    ],
  };
}

function incidencias(c: (campo: string) => string) {
  return [
    {
      incidencia_id: c("inc.incidencia_id"),
      propiedad_id: c("inc.propiedad_id"),
      categoria: c("inc.categoria"),
      prioridad: c("inc.prioridad"),
      estado: "abierta",
      descripcion: c("inc.descripcion"),
    },
    {
      incidencia_id: "inc-resuelta",
      propiedad_id: "glamping_norte",
      categoria: "limpieza",
      prioridad: "baja",
      estado: c("inc.estado"),
      descripcion: "Cambiar toallas",
      actor: c("inc.actor"),
      nota: c("inc.nota"),
    },
  ];
}

async function pasada(page: Page, c: (campo: string) => string): Promise<void> {
  // Acceso: el error del servidor y el correo que vuelve al atributo value.
  await contarErroresDeImagen(page);
  await simularBff(page, {
    sesion: null,
    rutas: { "POST /sesion/codigo": { status: 400, cuerpo: { mensaje_usuario: c("estadoAcceso.error") } } },
  });
  await abrirPanelLimpio(page);
  const paso1 = formularioCorreo(page);
  // El correo envenenado no es un email válido: sin la validación del navegador llega a solicitarCodigo.
  await page.locator("form").evaluate((f) => ((f as HTMLFormElement).noValidate = true));
  await paso1.correo.fill(c("estadoAcceso.correo"));
  await paso1.enviar.click();
  await expect(page.locator(".alerta-error")).toHaveCount(1);
  expect(await xssTrasPintar(page), "acceso").toBeUndefined();
  await exigirLiterales(page, "acceso", { "estadoAcceso.error": c("estadoAcceso.error") });
  await expect(paso1.correo, "estadoAcceso.correo vuelve intacto al value").toHaveValue(c("estadoAcceso.correo"));
}

async function vistasConSesion(page: Page, c: (campo: string) => string): Promise<void> {
  await contarErroresDeImagen(page);
  const h = handoff(c);
  const rutas: Rutas = {
    "GET /handoffs": { status: 200, cuerpo: [h, { ...handoff(() => "normal"), conversacion_id: ID_HANDOFF_NORMAL }] },
    [`GET /handoffs/${ID_HANDOFF_NORMAL}`]: { status: 200, cuerpo: conversacion(c) },
    "GET /incidencias": { status: 200, cuerpo: incidencias(c) },
  };
  await simularBff(page, {
    sesion: SESION_GESTORA_ZONA_A,
    tarjetas: [{ titulo: c("t.titulo"), valor: c("t.valor"), accion: "/handoffs" }],
    rutas,
  });

  await abrirPanelLimpio(page);
  await expect(page.getByRole("heading", { name: "Panel Principal" })).toBeVisible();
  expect(await xssTrasPintar(page), "inicio").toBeUndefined();
  await exigirLiterales(page, "inicio", { "t.titulo": c("t.titulo"), "t.valor": c("t.valor") });

  await page.getByRole("button", { name: "Handoffs" }).click();
  await expect(page.getByRole("heading", { name: "Handoffs por Zona" })).toBeVisible();
  expect(await xssTrasPintar(page), "traspasos").toBeUndefined();
  await exigirLiterales(page, "traspasos", {
    "h.propiedad": h.propiedad,
    "h.zona_id": h.zona_id,
    "h.motivo": h.motivo,
    "h.resumen": h.resumen,
  });

  // La conversación se abre desde el segundo traspaso, de id normal: el id envenenado es cosa de A2.
  await page.getByRole("button", { name: "Ver detalle" }).nth(1).click();
  await expect(page.getByRole("button", { name: "Enviar por WhatsApp" })).toBeVisible();
  expect(await xssTrasPintar(page), "conversación").toBeUndefined();
  await exigirLiterales(page, "conversación", {
    "conversacionActual.propiedad": c("conversacionActual.propiedad"),
    "conversacionActual.huesped_nombre": c("conversacionActual.huesped_nombre"),
    "m.hora": c("m.hora"),
    "m.texto": c("m.texto"),
    "m.remitente": c("m.remitente"),
  });

  await abrirVista(page, "incidencias");
  await expect(page.getByRole("heading", { name: "Incidencias de la Zona" })).toBeVisible();
  expect(await xssTrasPintar(page), "incidencias").toBeUndefined();
  await exigirLiterales(page, "incidencias", {
    "inc.propiedad_id": c("inc.propiedad_id"),
    "inc.categoria": c("inc.categoria"),
    "inc.prioridad": c("inc.prioridad"),
    "inc.estado": c("inc.estado"),
    "inc.descripcion": c("inc.descripcion"),
    "inc.actor": c("inc.actor"),
    "inc.nota": c("inc.nota"),
  });
  const nota = page.getByPlaceholder("Nota de resolución...");
  await expect(nota, "inc.incidencia_id intacto en el id del campo").toHaveAttribute("id", `nota-${c("inc.incidencia_id")}`);
}

async function erroresDeCarga(page: Page, c: (campo: string) => string): Promise<void> {
  await contarErroresDeImagen(page);
  const fallo = (vista: string) => ({ status: 500, cuerpo: { mensaje_usuario: c(`err.message (${vista})`) } });
  await simularBff(page, {
    sesion: SESION_GESTORA_ZONA_A,
    rutas: { "GET /inicio": fallo("inicio"), "GET /handoffs": fallo("handoffs"), "GET /incidencias": fallo("incidencias") },
  });
  for (const vista of ["inicio", "handoffs", "incidencias"]) {
    await abrirVista(page, vista);
    await expect(page.locator(".alerta-error")).toHaveCount(1);
    expect(await xssTrasPintar(page), `error de carga en ${vista}`).toBeUndefined();
    await exigirLiterales(page, `error de carga en ${vista}`, { [`err.message (${vista})`]: c(`err.message (${vista})`) });
  }
}

test.describe("T-551 XSS del panel", () => {
  test("ningún campo ejecuta código", async ({ browser }) => {
    for (const [nombre, c] of [
      ["imagen", carga],
      ["cadena JS", (campo: string) => `${campo}${CARGA_JS}`],
    ] as const) {
      for (const recorrido of [pasada, vistasConSesion, erroresDeCarga]) {
        const contexto = await browser.newContext();
        const page = await contexto.newPage();
        await test.step(`${nombre}: ${recorrido.name}`, () => recorrido(page, c));
        await contexto.close();
      }
    }
  });

  test("ids en data-*", async ({ page }) => {
    await contarErroresDeImagen(page);
    const peticiones: Request[] = [];
    const conv = { ...handoff(() => "dato"), conversacion_id: ID };
    await simularBff(page, {
      sesion: SESION_GESTORA_ZONA_A,
      tarjetas: [{ titulo: "Tarjeta envenenada", valor: 1, accion: ACCION }],
      rutas: { "GET /handoffs": { status: 200, cuerpo: [conv] } },
    });
    // Toda ruta de un traspaso concreto la atiende esta prueba, decodificando el id de la URL.
    await page.route("**/panel/api/handoffs/**", async (route) => {
      peticiones.push(route.request());
      const cuerpo = route.request().method() === "GET"
        ? { ...conv, huesped_nombre: "Huésped", mensajes: [{ remitente: "huesped", hora: "10:00", texto: "hola" }] }
        : { ok: true };
      await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(cuerpo) });
    });
    const exigirPeticion = async (metodo: string, sufijo: string) => {
      await expect
        .poll(() =>
          peticiones.some((p) => {
            const m = new URL(p.url()).pathname.match(/^\/panel\/api\/handoffs\/([^/]+)(\/[a-z]+)?$/);
            return p.method() === metodo && m !== null && (m[2] ?? "") === sufijo && decodeURIComponent(m[1]) === ID;
          }),
          `${metodo} …/handoffs/<id>${sufijo} con el id tal cual`,
        )
        .toBe(true);
    };
    const sinXss = async (accion: string) => {
      expect(await xssTrasPintar(page), accion).toBeUndefined();
    };

    await abrirPanelLimpio(page);
    await page.getByText("Tarjeta envenenada").click();
    await sinXss("tarjeta de inicio");

    await abrirVista(page, "handoffs");
    await page.getByRole("button", { name: "Tomar" }).click();
    await sinXss("Tomar");
    await exigirPeticion("POST", "/tomar");

    await page.getByRole("button", { name: "Ver detalle" }).click();
    await sinXss("Ver detalle");
    await exigirPeticion("GET", "");

    await page.getByRole("textbox", { name: /Responder al huésped/ }).fill("Gracias por escribir.");
    await page.getByRole("button", { name: "Enviar por WhatsApp" }).click();
    await sinXss("Enviar por WhatsApp");
    await exigirPeticion("POST", "/responder");

    await page.getByRole("button", { name: "Devolver al asistente" }).click();
    await sinXss("Devolver al asistente");
    await exigirPeticion("POST", "/devolver");
  });

  test("Enter envía el formulario", async ({ page }) => {
    const llamadas = await simularBff(page, {
      sesion: null,
      rutas: {
        "POST /sesion/codigo": { status: 200, cuerpo: { enviado: true } },
        "POST /sesion": { status: 200, cuerpo: SESION_GESTORA_ZONA_A },
      },
    });
    const posts = (sufijo: string) =>
      llamadas.filter((l) => l.method() === "POST" && new URL(l.url()).pathname === `/panel/api${sufijo}`).length;

    await abrirPanelLimpio(page);
    await formularioCorreo(page).correo.fill("gestora@glamping.ec");
    await formularioCorreo(page).correo.press("Enter");
    await expect.poll(() => posts("/sesion/codigo"), "Enter en el correo llega a POST /sesion/codigo").toBe(1);

    await formularioCodigo(page).codigo.fill("123456");
    await formularioCodigo(page).codigo.press("Enter");
    await expect.poll(() => posts("/sesion"), "Enter en el código llega a la verificación").toBe(1);
  });

  test("clases cerradas", async ({ page }) => {
    const remitente = 'x" onmouseover="window.__xss=1';
    await simularBff(page, {
      sesion: SESION_GESTORA_ZONA_A,
      rutas: {
        "GET /handoffs": { status: 200, cuerpo: [{ ...handoff(() => "normal"), conversacion_id: ID_HANDOFF_NORMAL }] },
        [`GET /handoffs/${ID_HANDOFF_NORMAL}`]: {
          status: 200,
          cuerpo: {
            conversacion_id: ID_HANDOFF_NORMAL,
            propiedad: "glamping_norte",
            huesped_nombre: "Huésped",
            mensajes: [
              { remitente: "huesped", hora: "10:00", texto: "mensaje válido" },
              { remitente, hora: "10:01", texto: "mensaje envenenado" },
            ],
          },
        },
      },
    });
    await abrirVista(page, "handoffs");
    await page.getByRole("button", { name: "Ver detalle" }).click();
    const burbujas = page.locator(".mensaje-burbuja");
    await expect(burbujas).toHaveCount(2);

    const valida = burbujas.nth(0);
    const envenenada = burbujas.nth(1);
    await expect(valida, "un remitente de la lista conserva su clase").toHaveClass(/(^|\s)mensaje-huesped(\s|$)/);
    const atributos = await envenenada.evaluate((el) => el.getAttributeNames().filter((n) => !n.startsWith("data-")));
    expect(atributos, "la burbuja no gana atributos nuevos").toEqual(["class"]);
    const clases = (await envenenada.getAttribute("class"))?.split(/\s+/).filter(Boolean) ?? [];
    expect(clases.filter((k) => !/^[a-z][a-z0-9-]*$/.test(k)), "clases fuera de la lista").toEqual([]);
    expect(clases.filter((k) => ["mensaje-huesped", "mensaje-asistente", "mensaje-gestor"].includes(k))).toEqual([]);
    expect(clases.some((k) => k.startsWith("mensaje-x"))).toBe(false);
    await envenenada.hover();
    expect(await page.evaluate(() => (window as unknown as { __xss?: unknown }).__xss)).toBeUndefined();
  });

  test("escaparHtml", async ({ page }) => {
    await simularBff(page, { sesion: null });
    await abrirPanelLimpio(page);
    const resultado = await page.evaluate(() => {
      const w = window as unknown as { escaparHtml?: (v: unknown) => string };
      if (typeof w.escaparHtml !== "function") return { existe: false };
      const peligroso = "a&b<c>d\"e'f`g";
      const escapado = w.escaparHtml(peligroso);
      const div = document.createElement("div");
      div.innerHTML = `<span title="${escapado}" data-x='${escapado}'>${escapado}</span>`;
      const span = div.firstElementChild as HTMLElement;
      return {
        existe: true,
        crudos: [..."<>\"'`"].filter((ch) => escapado.includes(ch)),
        ampersandSueltos: escapado.replace(/&(#\d+|#x[0-9a-fA-F]+|[a-zA-Z]+);/g, "").includes("&"),
        texto: span.textContent,
        titulo: span.getAttribute("title"),
        dataX: span.getAttribute("data-x"),
        hijos: span.children.length,
        limpio: w.escaparHtml("Texto sin nada raro 123 áé"),
        nulo: w.escaparHtml(null),
        numero: w.escaparHtml(7),
      };
    });
    expect(resultado.existe, "app.js define escaparHtml en el ámbito global").toBe(true);
    expect(resultado.crudos, "caracteres sin escapar").toEqual([]);
    expect(resultado.ampersandSueltos, "un & sin convertir").toBe(false);
    const original = "a&b<c>d\"e'f`g";
    expect([resultado.texto, resultado.titulo, resultado.dataX, resultado.hijos]).toEqual([original, original, original, 0]);
    expect([resultado.limpio, resultado.nulo, resultado.numero]).toEqual(["Texto sin nada raro 123 áé", "", "7"]);
  });
});
