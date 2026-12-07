// © 2026 Juan Carlos Proaño. Todos los derechos reservados.
/**
 * T-524 (A7, R6): al instalar, el Service Worker precarga cada elemento de SHELL_ASSETS desde la red,
 * con `new Request(url, { cache: "reload" })`, para que la caché nueva no se llene con copias viejas.
 *
 * sw.js se ejecuta en Node (módulo vm) con `self`, `caches` y `Request` simulados; no se abre el navegador.
 */
import fs from "fs";
import path from "path";
import vm from "vm";

import { expect, test } from "@playwright/test";

const RUTA_SW = path.resolve(__dirname, "..", "..", "..", "estaticos", "sw.js");

class RequestSimulado {
  readonly url: string;
  readonly cache: string | undefined;

  constructor(url: string, opciones?: { cache?: string }) {
    this.url = url;
    this.cache = opciones?.cache;
  }
}

type Manejador = (evento: unknown) => void;

async function instalar(): Promise<{ precargados: unknown[]; lista: string[] }> {
  // El marcador de T-524 se sustituye aquí como lo haría el servidor; sin marcador el texto no cambia.
  const codigo = fs.readFileSync(RUTA_SW, "utf-8").replace("__VERSION__", "0123456789abcdef");
  const manejadores: Record<string, Manejador> = {};
  const precargados: unknown[] = [];
  const contexto = vm.createContext({
    self: {
      addEventListener: (tipo: string, manejador: Manejador) => {
        manejadores[tipo] = manejador;
      },
      skipWaiting: () => undefined,
      registration: { showNotification: async () => undefined },
    },
    caches: {
      open: async () => ({
        addAll: async (elementos: unknown[]) => {
          precargados.push(...elementos);
        },
        put: async () => undefined,
      }),
      keys: async () => [],
      match: async () => undefined,
      delete: async () => true,
    },
    clients: { claim: async () => undefined, matchAll: async () => [] },
    Request: RequestSimulado,
    Response: class {},
    URL,
    fetch: async () => {
      throw new Error("la prueba no usa la red");
    },
    console,
  });
  vm.runInContext(`${codigo}\n;globalThis.__listaT524 = SHELL_ASSETS;`, contexto);
  const lista = (contexto as { __listaT524: string[] }).__listaT524;

  expect(manejadores.install, "sw.js debe registrar el evento install").toBeDefined();
  const esperas: Promise<unknown>[] = [];
  manejadores.install({ waitUntil: (promesa: Promise<unknown>) => esperas.push(promesa) });
  await Promise.all(esperas);
  return { precargados, lista: Array.from(lista) };
}

test.describe("T-524 Service Worker", () => {
  test("sw_precarga: install precarga cada elemento de SHELL_ASSETS con cache reload", async () => {
    const { precargados, lista } = await instalar();

    expect(lista.length).toBeGreaterThan(0);
    expect(precargados).toHaveLength(lista.length);
    for (const [indice, elemento] of precargados.entries()) {
      expect(elemento, `el elemento ${indice} debe ser un Request, no una dirección suelta`).toBeInstanceOf(
        RequestSimulado,
      );
      const peticion = elemento as RequestSimulado;
      expect(peticion.url).toBe(lista[indice]);
      expect(peticion.cache, `${peticion.url} debe pedirse con cache 'reload'`).toBe("reload");
    }
  });
});
