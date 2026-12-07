// © 2026 Juan Carlos Proaño. Todos los derechos reservados.
/**
 * T-533 en la interfaz: con WhatsApp caído el acceso se queda en el correo y lo dice, el paso del
 * código no da por hecha la cuenta, y una respuesta que no salió no borra lo que el gestor escribió.
 * El BFF se simula: estas pruebas fijan lo que la interfaz hace con cada respuesta.
 */
import { expect, test, type Dialog } from "@playwright/test";

import {
  SESION_GESTORA_ZONA_A,
  TITULO_PANEL,
  abrirPanelLimpio,
  formularioCodigo,
  formularioCorreo,
  simularBff,
} from "../utiles";

const TEXTO_ACCESO = "Ahora no podemos enviar códigos por WhatsApp. Pide ayuda a quien administra el panel.";
const TEXTO_PASO_CODIGO =
  "Si tu correo está registrado, te enviamos un código de 6 dígitos por WhatsApp. Ingrésalo aquí.";
const TEXTO_PASO_AYUDA = "¿No te llegó? Revisa el correo que escribiste o pide ayuda a quien administra el panel.";
const TEXTO_RESPUESTA =
  "No pudimos enviar tu mensaje por WhatsApp; el huésped no lo recibió. " +
  "Vuelve a intentarlo o comunícate con el huésped por otro medio.";

const HANDOFF = {
  conversacion_id: "conv-t533",
  propiedad: "glamping_norte",
  zona_id: "zona_a",
  motivo: "Pregunta por el horario de llegada",
  resumen: "El huésped quiere llegar antes de las 15:00.",
  esperando_desde: "2026-12-07T10:00:00+00:00",
  asignado_a: null,
  estado: "esperando",
  huesped_nombre: "Huésped",
  mensajes: [{ remitente: "huesped", texto: "¿Puedo llegar a las 11?", hora: "hace 5 min" }],
};

test.describe("T-533 WhatsApp no disponible", () => {
  test("el login se queda en el correo", async ({ page }) => {
    // El primer envío encuentra WhatsApp caído (503); el segundo, ya aceptado (200), pasa al paso del código.
    let envios = 0;
    await simularBff(page, {
      sesion: null,
      rutas: {
        "POST /sesion/codigo": () =>
          ++envios === 1
            ? { status: 503, cuerpo: { mensaje_usuario: TEXTO_ACCESO } }
            : { status: 200, cuerpo: { ok: true } },
      },
    });

    await abrirPanelLimpio(page);
    const paso1 = formularioCorreo(page);
    await paso1.correo.fill("gestora@glamping.ec");
    await paso1.enviar.click();

    await expect(page.getByText(TEXTO_ACCESO)).toBeVisible();
    await expect(paso1.correo).toBeVisible();
    await expect(paso1.correo).toHaveValue("gestora@glamping.ec");
    await expect(paso1.enviar).toBeEnabled();
    await expect(formularioCodigo(page).codigo).toHaveCount(0);

    await paso1.enviar.click();

    const paso2 = formularioCodigo(page);
    await expect(paso2.codigo).toBeVisible();
    await expect(page.getByText(TEXTO_PASO_CODIGO)).toBeVisible();
    await expect(page.getByText(TEXTO_PASO_AYUDA)).toBeVisible();
    await expect(page.getByText("enviado a tu WhatsApp")).toHaveCount(0);
    await expect(paso2.cambiarCorreo).toBeVisible();
    expect(envios).toBe(2);
  });

  test("lo escrito no se borra", async ({ page }) => {
    const llamadas = await simularBff(page, {
      sesion: SESION_GESTORA_ZONA_A,
      rutas: {
        "GET /handoffs": { status: 200, cuerpo: [HANDOFF] },
        "GET /handoffs/conv-t533": { status: 200, cuerpo: HANDOFF },
        "POST /handoffs/conv-t533/responder": { status: 400, cuerpo: { mensaje_usuario: TEXTO_RESPUESTA } },
      },
    });
    const avisos: string[] = [];
    page.on("dialog", (dialogo: Dialog) => {
      avisos.push(dialogo.message());
      void dialogo.accept();
    });

    await page.goto("/panel#handoffs");
    await expect(page).toHaveTitle(TITULO_PANEL);
    await page.getByRole("button", { name: "Ver detalle" }).click();
    const cuadro = page.getByRole("textbox", { name: /Responder al huésped/ });
    await cuadro.fill("Sí, puede llegar a las 11.");
    await page.getByRole("button", { name: "Enviar por WhatsApp" }).click();

    // T-550 A7: el texto va en un aviso de la página encima del cuadro, sin diálogo de ventana.
    const aviso = page.getByRole("alert").filter({ hasText: TEXTO_RESPUESTA });
    await expect(aviso).toBeVisible();
    const cajaAviso = await aviso.boundingBox();
    const cajaCuadro = await cuadro.boundingBox();
    expect(cajaAviso && cajaCuadro && cajaAviso.y + cajaAviso.height <= cajaCuadro.y, "el aviso no está encima del cuadro").toBe(true);
    expect(avisos, "se abrió un diálogo de ventana").toEqual([]);
    await expect(cuadro).toHaveValue("Sí, puede llegar a las 11.");
    const envios = llamadas.filter((l) => l.method() === "POST" && l.url().endsWith("/responder"));
    expect(envios).toHaveLength(1);
  });
});
