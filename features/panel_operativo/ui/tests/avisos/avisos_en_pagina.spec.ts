// © 2026 Juan Carlos Proaño. Todos los derechos reservados.
/**
 * T-550: los errores del panel se muestran en la página, junto al control que los produjo, y no con `alert()`.
 *
 * Cada prueba escucha el evento `dialog` y exige que no se dispare ninguno; el rojo cae por esa aserción o por la
 * espera de Playwright al aviso de la página. El BFF se simula.
 *
 * A6: el panel servido (`estaticos/index.html` y `app.js`) no pinta la tarjeta de avisos; la tarjeta solo existe en
 * `componentes_internal.py::TarjetaAvisosWebPush`, que ninguna ruta sirve. La prueba monta en `#app` un contenedor
 * con el mismo id (`tarjeta-activar-avisos`) y llama a la función global `activarAvisosWebPush()`.
 */
import { expect, test, type Dialog, type Locator, type Page } from "@playwright/test";

import { SESION_GESTORA_ZONA_A, SESION_LIDER, TITULO_PANEL, simularBff, type Rutas } from "../utiles";

const TEXTO_RESPONDER = "No pudimos enviar tu mensaje por WhatsApp; el huésped no lo recibió.";
const TEXTO_RESPONDER_2 = "Seguimos sin poder enviar tu mensaje por WhatsApp.";
const TEXTO_TOMAR = "Otra persona ya tomó esta conversación.";
const TEXTO_DETALLE = "No se pudo abrir la conversación.";
const TEXTO_NOTA = "La nota de resolución es obligatoria.";
const TEXTO_SIN_PUSH = "Tu navegador no soporta notificaciones Web Push.";
const TEXTO_PUSH_OK = "Avisos al teléfono activados correctamente.";
const CARGA = '<img src=x onerror="window.__xss=1">';
const LO_ESCRITO = "Sí, puede llegar a las 11.";

function handoff(id: string, motivo: string) {
  return {
    conversacion_id: id,
    propiedad: "glamping_norte",
    zona_id: "zona_a",
    motivo,
    resumen: "El huésped quiere hablar con una persona.",
    esperando_desde: "2026-12-07T10:00:00+00:00",
    asignado_a: null,
    estado: "esperando",
    huesped_nombre: "Huésped",
    mensajes: [{ remitente: "huesped", texto: "¿Puedo llegar a las 11?", hora: "hace 5 min" }],
  };
}

const H1 = handoff("conv-t550-1", "Pregunta por el horario de llegada");
const H2 = handoff("conv-t550-2", "Pide una cuna para el bebé");

function incidencia(id: string, descripcion: string) {
  return {
    incidencia_id: id,
    propiedad_id: "glamping_norte",
    categoria: "mantenimiento",
    prioridad: "media",
    estado: "abierta",
    descripcion,
  };
}

const I1 = incidencia("inc-t550-1", "Gotea la ducha de la cabaña 3");
const I2 = incidencia("inc-t550-2", "Falta leña en la cabaña 5");

/** Registra los diálogos de ventana y los acepta para que un `alert()` no bloquee la página. */
function escucharDialogos(page: Page): string[] {
  const dialogos: string[] = [];
  page.on("dialog", (dialogo: Dialog) => {
    dialogos.push(dialogo.message());
    void dialogo.accept();
  });
  return dialogos;
}

async function abrir(page: Page, vista: string): Promise<void> {
  await page.goto("about:blank");
  await page.goto(`/panel#${vista}`);
  await expect(page).toHaveTitle(TITULO_PANEL);
}

function tarjetaDe(page: Page, texto: string): Locator {
  return page.getByRole("article").filter({ hasText: texto });
}

function cuadroRespuesta(page: Page): Locator {
  return page.getByRole("textbox", { name: /Responder al huésped/ });
}

async function abrirConversacion(page: Page, motivo: string): Promise<void> {
  await abrir(page, "handoffs");
  await tarjetaDe(page, motivo).getByRole("button", { name: "Ver detalle" }).click();
  await expect(cuadroRespuesta(page)).toBeVisible();
}

async function enviar(page: Page): Promise<void> {
  await page.getByRole("button", { name: "Enviar por WhatsApp" }).click();
}

/** Respuestas en secuencia para una ruta; la última se repite. */
function enSecuencia(...respuestas: { status: number; cuerpo: unknown }[]) {
  let n = 0;
  return () => respuestas[Math.min(n++, respuestas.length - 1)];
}

test.describe("T-550 avisos en la página", () => {
  test("responder", async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 740 });
    await simularBff(page, {
      sesion: SESION_GESTORA_ZONA_A,
      rutas: {
        "GET /handoffs": { status: 200, cuerpo: [H1] },
        [`GET /handoffs/${H1.conversacion_id}`]: { status: 200, cuerpo: H1 },
        [`POST /handoffs/${H1.conversacion_id}/responder`]: { status: 400, cuerpo: { mensaje_usuario: TEXTO_RESPONDER } },
      },
    });
    const dialogos = escucharDialogos(page);

    await abrirConversacion(page, H1.motivo);
    const cuadro = cuadroRespuesta(page);
    await cuadro.fill(LO_ESCRITO);
    await enviar(page);

    const aviso = page.getByRole("alert").filter({ hasText: TEXTO_RESPONDER });
    await expect(aviso).toBeVisible();
    await expect(aviso).toBeInViewport();
    const cajaAviso = await aviso.boundingBox();
    const cajaCuadro = await cuadro.boundingBox();
    expect(cajaAviso && cajaCuadro && cajaAviso.y + cajaAviso.height <= cajaCuadro.y, "el aviso no está encima del cuadro").toBe(true);
    const desborda = await aviso.evaluate((el) => el.scrollWidth > el.clientWidth);
    expect(desborda, "el aviso desborda a 360 px").toBe(false);
    await expect(cuadro).toHaveValue(LO_ESCRITO);
    expect(dialogos).toEqual([]);
  });

  test("tomar, resolver y ver detalle", async ({ page }) => {
    await simularBff(page, {
      sesion: SESION_GESTORA_ZONA_A,
      rutas: {
        "GET /handoffs": { status: 200, cuerpo: [H1, H2] },
        [`POST /handoffs/${H1.conversacion_id}/tomar`]: { status: 409, cuerpo: { mensaje_usuario: TEXTO_TOMAR } },
        [`GET /handoffs/${H2.conversacion_id}`]: { status: 500, cuerpo: { mensaje_usuario: TEXTO_DETALLE } },
        "GET /incidencias": { status: 200, cuerpo: [I1, I2] },
      },
    });
    const dialogos = escucharDialogos(page);

    // «Tomar» con 409: el aviso va en la tarjeta de ese traspaso y no en la otra.
    await abrir(page, "handoffs");
    await tarjetaDe(page, H1.motivo).getByRole("button", { name: "Tomar" }).click();
    await expect(tarjetaDe(page, H1.motivo).getByRole("alert")).toHaveText(TEXTO_TOMAR);
    await expect(tarjetaDe(page, H2.motivo).getByRole("alert")).toHaveCount(0);

    // «Ver detalle» que falla: el aviso va en la tarjeta de ese traspaso y la lista sigue a la vista.
    await abrir(page, "handoffs");
    await tarjetaDe(page, H2.motivo).getByRole("button", { name: "Ver detalle" }).click();
    await expect(tarjetaDe(page, H2.motivo).getByRole("alert")).toHaveText(TEXTO_DETALLE);
    await expect(tarjetaDe(page, H1.motivo)).toBeVisible();
    await expect(tarjetaDe(page, H2.motivo)).toBeVisible();
    await expect(cuadroRespuesta(page)).toHaveCount(0);

    // Resolver sin nota: el aviso va junto al campo de esa incidencia, que queda inválido, descrito y con el foco.
    await abrir(page, "incidencias");
    const tarjeta = tarjetaDe(page, I1.descripcion);
    await tarjeta.getByRole("button", { name: "Resolver" }).click();
    const aviso = tarjeta.getByRole("alert");
    await expect(aviso).toHaveText(TEXTO_NOTA);
    await expect(tarjetaDe(page, I2.descripcion).getByRole("alert")).toHaveCount(0);
    const nota = tarjeta.getByRole("textbox");
    const idAviso = await aviso.getAttribute("id");
    expect(idAviso, "el aviso de la nota no tiene id").toBeTruthy();
    await expect(nota).toHaveAttribute("aria-invalid", "true");
    await expect(nota).toHaveAttribute("aria-describedby", idAviso ?? "");
    await expect(nota).toBeFocused();
    expect(dialogos).toEqual([]);
  });

  test("un aviso por control", async ({ page }) => {
    await page.clock.install();
    const id = H1.conversacion_id;
    const rutas: Rutas = {
      "GET /handoffs": { status: 200, cuerpo: [H1] },
      [`GET /handoffs/${id}`]: { status: 200, cuerpo: H1 },
      // El segundo error trae otro texto: la prueba espera a verlo pintado antes de contar los avisos.
      [`POST /handoffs/${id}/responder`]: enSecuencia(
        { status: 400, cuerpo: { mensaje_usuario: TEXTO_RESPONDER } },
        { status: 400, cuerpo: { mensaje_usuario: TEXTO_RESPONDER_2 } },
        { status: 200, cuerpo: { ok: true } },
      ),
    };
    await simularBff(page, { sesion: SESION_GESTORA_ZONA_A, rutas });
    const dialogos = escucharDialogos(page);

    await abrirConversacion(page, H1.motivo);
    await cuadroRespuesta(page).fill(LO_ESCRITO);
    await enviar(page);
    await expect(page.getByRole("alert")).toHaveText(TEXTO_RESPONDER);
    await enviar(page);
    await expect(page.getByRole("alert").filter({ hasText: TEXTO_RESPONDER_2 }).first()).toBeVisible();
    await expect(page.getByRole("alert"), "dos errores del mismo control dejan más de un aviso").toHaveCount(1);

    await page.clock.fastForward(10_000);
    await expect(page.getByRole("alert"), "el aviso se quitó con el tiempo").toHaveText(TEXTO_RESPONDER_2);

    await enviar(page);
    await expect(page.getByRole("alert"), "el reintento correcto no quita el aviso").toHaveCount(0);
    expect(dialogos).toEqual([]);
  });

  test("sin html", async ({ page }) => {
    const id = H1.conversacion_id;
    await simularBff(page, {
      sesion: SESION_GESTORA_ZONA_A,
      rutas: {
        "GET /handoffs": { status: 200, cuerpo: [H1] },
        [`GET /handoffs/${id}`]: { status: 200, cuerpo: H1 },
        [`POST /handoffs/${id}/responder`]: { status: 400, cuerpo: { mensaje_usuario: CARGA } },
      },
    });
    const dialogos = escucharDialogos(page);

    await abrirConversacion(page, H1.motivo);
    await cuadroRespuesta(page).fill(LO_ESCRITO);
    await enviar(page);

    await expect(page.getByRole("alert")).toHaveText(CARGA);
    await expect(page.locator("#app img")).toHaveCount(0);
    expect(await page.evaluate(() => (window as unknown as { __xss?: unknown }).__xss)).toBeUndefined();
    expect(dialogos).toEqual([]);
  });

  test("avisos al teléfono", async ({ page }) => {
    await page.addInitScript(() => {
      const w = window as unknown as Record<string, unknown>;
      delete w.PushManager;
      delete w.Notification;
    });
    await simularBff(page, {
      sesion: SESION_LIDER,
      rutas: {
        "GET /dispositivos/vapid-public-key": { status: 200, cuerpo: { public_key: "clave-publica-de-prueba" } },
        "POST /dispositivos/suscribir": { status: 200, cuerpo: { ok: true } },
      },
    });
    const dialogos = escucharDialogos(page);
    await abrir(page, "inicio");
    await expect(page.getByRole("heading", { name: "Panel Principal" })).toBeVisible();

    const montarTarjeta = () =>
      page.evaluate(() => {
        document.getElementById("tarjeta-activar-avisos")?.remove();
        const tarjeta = document.createElement("div");
        tarjeta.className = "tarjeta";
        tarjeta.id = "tarjeta-activar-avisos";
        tarjeta.textContent = "Avisos al teléfono";
        document.getElementById("app")?.appendChild(tarjeta);
      });
    const activar = () => page.evaluate(() => (window as unknown as { activarAvisosWebPush: () => Promise<void> }).activarAvisosWebPush());
    const tarjetaAvisos = page.locator("#tarjeta-activar-avisos");

    // Sin PushManager (ni Notification): el error va en la tarjeta como alerta.
    await montarTarjeta();
    await activar();
    await expect(tarjetaAvisos.getByRole("alert")).toHaveText(TEXTO_SIN_PUSH);

    // Con permiso y una suscripción del navegador: el éxito va en la tarjeta como estado, no como alerta.
    await page.evaluate(() => {
      const w = window as unknown as Record<string, unknown>;
      w.Notification = { requestPermission: async () => "granted", permission: "granted" };
      const suscripcion = {
        toJSON: () => ({ endpoint: "https://push.example.com/t550", keys: { p256dh: "p256dh-de-prueba", auth: "auth-de-prueba" } }),
      };
      Object.defineProperty(navigator, "serviceWorker", {
        configurable: true,
        value: { ready: Promise.resolve({ pushManager: { subscribe: async () => suscripcion, getSubscription: async () => null } }) },
      });
    });
    await montarTarjeta();
    await activar();
    await expect(tarjetaAvisos.getByRole("status")).toHaveText(TEXTO_PUSH_OK);
    await expect(tarjetaAvisos.getByRole("alert")).toHaveCount(0);
    expect(dialogos).toEqual([]);
  });
});
