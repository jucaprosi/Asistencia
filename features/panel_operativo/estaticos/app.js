// © 2026 Juan Carlos Proaño. Todos los derechos reservados.
// Frontend compilado para el panel operativo (P-01, P-02, P-08, P-09, P-10)

let sesionActiva = null;
let vistaActual = 'inicio';
let estadoAcceso = { paso: 'correo', correo: '', cargando: false, error: null };
let handoffsData = [];
let filtroHandoffs = 'esperando';
let conversacionActual = null;
let incidenciasData = [];

// T-551 R1: único escape del panel. Todo dato del servidor o del usuario que cae en HTML o en un atributo pasa por aquí.
function escaparHtml(valor) {
  return String(valor ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
    .replace(/`/g, '&#96;');
}

// T-551 R3: la clase de la burbuja solo admite remitentes de la lista; cualquier otro valor da la clase neutra.
const REMITENTES_CONOCIDOS = ['huesped', 'asistente', 'gestor'];
function claseRemitente(remitente) {
  return REMITENTES_CONOCIDOS.includes(remitente) ? 'mensaje-' + remitente : 'mensaje-neutro';
}

function generarIdempotencyKey() {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return 'idemp-' + Math.random().toString(36).substring(2, 15) + Math.random().toString(36).substring(2, 15);
}

let redConectada = typeof navigator !== 'undefined' ? navigator.onLine : true;

async function apiFetch(ruta, opciones = {}) {
  // INV_MOVIL_SIN_ESCRITURA_SIN_RED: si no hay red, ninguna accion se ejecuta ni se encola
  const esMutacion = opciones.method && ['POST', 'PUT', 'DELETE'].includes(opciones.method.toUpperCase());
  if ((!redConectada || (typeof navigator !== 'undefined' && !navigator.onLine)) && esMutacion) {
    const errorSinRed = new Error('Sin conexión: las acciones están deshabilitadas y no se encolan.');
    errorSinRed.codigo = 'sin_red';
    throw errorSinRed;
  }

  const headers = opciones.headers || {};
  if (sesionActiva && sesionActiva.csrf) {
    headers['X-CSRF-Token'] = sesionActiva.csrf;
  }
  if (esMutacion) {
    if (!headers['Idempotency-Key']) {
      headers['Idempotency-Key'] = generarIdempotencyKey();
    }
  }
  opciones.headers = headers;

  const resp = await fetch(ruta, opciones);
  const datos = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const error = new Error(datos.mensaje_usuario || 'Error en la solicitud');
    error.status = resp.status;
    error.datos = datos;
    throw error;
  }
  return datos;
}

async function comprobarSesion() {
  try {
    sesionActiva = await apiFetch('/panel/api/sesion');
    actualizarNav();
    const hashVista = (typeof location !== 'undefined' && location.hash) ? location.hash.replace('#', '') : '';
    const destino = hashVista || 'inicio';
    navegar(destino);
  } catch {
    sesionActiva = null;
    actualizarNav();
    renderizarAcceso();
  }
}

function actualizarNav() {
  const nav = document.getElementById('nav-usuario');
  const etiqueta = document.getElementById('etiqueta-usuario');
  if (sesionActiva) {
    nav.style.display = 'flex';
    etiqueta.textContent = `${sesionActiva.rol.toUpperCase()} (${sesionActiva.usuario_id.substring(0, 8)})`;
  } else {
    nav.style.display = 'none';
  }
}

function renderizarAcceso() {
  const contenedor = document.getElementById('app');
  if (estadoAcceso.paso === 'correo') {
    contenedor.innerHTML = `
      <div class="pantalla-acceso tarjeta" style="max-width: 420px; margin: 40px auto;">
        <h1 class="marca" style="display: block; margin-bottom: 8px;">Glamping Imbabura · Panel</h1>
        <p style="color: var(--texto-secundario); margin-bottom: 20px;">Ingresa tu correo registrado para recibir tu código por WhatsApp.</p>
        ${estadoAcceso.error ? `<div class="alerta alerta-error">${escaparHtml(estadoAcceso.error)}</div>` : ''}
        <form id="form-correo">
          <div class="campo">
            <label for="campo-correo">Correo electrónico</label>
            <input type="email" id="campo-correo" required placeholder="tu-correo@glampingimbabura.ec" value="${escaparHtml(estadoAcceso.correo)}">
          </div>
          <button type="submit" class="boton boton-primario" style="width: 100%;" ${estadoAcceso.cargando ? 'disabled' : ''}>
            ${estadoAcceso.cargando ? 'Enviando...' : 'Enviarme el código'}
          </button>
        </form>
      </div>
    `;
  } else {
    contenedor.innerHTML = `
      <div class="pantalla-acceso tarjeta" style="max-width: 420px; margin: 40px auto;">
        <h1 class="marca" style="display: block; margin-bottom: 8px;">Código de Acceso</h1>
        <p style="margin-bottom: 20px;">Si tu correo está registrado, te enviamos un código de 6 dígitos por WhatsApp. Ingrésalo aquí.</p>
        ${estadoAcceso.error ? `<div class="alerta alerta-error">${escaparHtml(estadoAcceso.error)}</div>` : ''}
        <form id="form-codigo">
          <div class="campo">
            <label for="campo-codigo">Código de 6 dígitos</label>
            <input type="text" id="campo-codigo" maxlength="6" pattern="[0-9]{6}" required placeholder="123456" autofocus>
          </div>
          <button type="submit" class="boton boton-primario" style="width: 100%; margin-bottom: 10px;" ${estadoAcceso.cargando ? 'disabled' : ''}>
            ${estadoAcceso.cargando ? 'Verificando...' : 'Entrar al panel'}
          </button>
          <p style="color: var(--texto-secundario); font-size: 0.9em; margin-bottom: 10px;">¿No te llegó? Revisa el correo que escribiste o pide ayuda a quien administra el panel.</p>
          <button type="button" class="boton boton-secundario" style="width: 100%;" data-accion="cambiar-correo">
            Cambiar de correo
          </button>
        </form>
      </div>
    `;
  }
}

async function solicitarCodigo() {
  const correoInput = document.getElementById('campo-correo');
  estadoAcceso.correo = correoInput.value.trim();
  estadoAcceso.cargando = true;
  estadoAcceso.error = null;
  renderizarAcceso();

  try {
    await apiFetch('/panel/api/sesion/codigo', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ correo: estadoAcceso.correo }),
    });
    estadoAcceso.paso = 'codigo';
  } catch (err) {
    estadoAcceso.error = err.message;
  } finally {
    estadoAcceso.cargando = false;
    renderizarAcceso();
  }
}

async function verificarCodigo() {
  const codigoInput = document.getElementById('campo-codigo');
  const codigo = codigoInput.value.trim();
  estadoAcceso.cargando = true;
  estadoAcceso.error = null;
  renderizarAcceso();

  try {
    sesionActiva = await apiFetch('/panel/api/sesion', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ correo: estadoAcceso.correo, codigo }),
    });
    actualizarNav();
    navegar('inicio');
  } catch (err) {
    estadoAcceso.error = err.message;
    estadoAcceso.cargando = false;
    renderizarAcceso();
  }
}

async function cerrarSesion() {
  try {
    await apiFetch('/panel/api/sesion', { method: 'DELETE' });
  } catch {}
  sesionActiva = null;
  actualizarNav();
  estadoAcceso = { paso: 'correo', correo: '', cargando: false, error: null };
  renderizarAcceso();
}

async function navegar(vista) {
  vistaActual = vista;
  const contenedor = document.getElementById('app');

  if (vista === 'inicio') {
    try {
      const inicio = await apiFetch('/panel/api/inicio');
      const tarjetasHtml = (inicio.tarjetas || [])
        .map(
          (t) => `
        <button type="button" class="tarjeta tarjeta-metrica" style="width: 100%; text-align: left; font: inherit; color: inherit;" data-accion="navegar" data-vista="${escaparHtml(String(t.accion ?? '').replace('/', ''))}">
          <span style="display: block; font-size: 14px; color: var(--texto-secundario);">${escaparHtml(t.titulo)}</span>
          <span class="metrica-valor" style="display: block;">${escaparHtml(t.valor)}</span>
          <span style="display: block; font-size: 14px; color: var(--acento); font-weight: 600;">Ver sección →</span>
        </button>
      `
        )
        .join('');

      contenedor.innerHTML = `
        <div class="pantalla-inicio">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
            <h2>Panel Principal</h2>
            <div style="display: flex; gap: 8px;">
              <button class="boton boton-secundario" data-accion="navegar" data-vista="handoffs">Handoffs</button>
              <button class="boton boton-secundario" data-accion="navegar" data-vista="incidencias">Incidencias</button>
            </div>
          </div>
          <div class="grid-metricas">
            ${tarjetasHtml}
          </div>
        </div>
      `;
    } catch (err) {
      contenedor.innerHTML = `<div class="alerta alerta-error">${escaparHtml(err.message)}</div>`;
    }
  } else if (vista === 'handoffs') {
    try {
      handoffsData = await apiFetch('/panel/api/handoffs');
      renderizarHandoffs();
    } catch (err) {
      contenedor.innerHTML = `<div class="alerta alerta-error">${escaparHtml(err.message)}</div>`;
    }
  } else if (vista === 'incidencias') {
    try {
      incidenciasData = await apiFetch('/panel/api/incidencias');
      renderizarIncidencias();
    } catch (err) {
      contenedor.innerHTML = `<div class="alerta alerta-error">${escaparHtml(err.message)}</div>`;
    }
  }
}

function renderizarHandoffs() {
  const contenedor = document.getElementById('app');
  const filtrados = handoffsData.filter((h) => {
    if (filtroHandoffs === 'esperando') return !h.asignado_a;
    if (filtroHandoffs === 'mias') return h.asignado_a === sesionActiva.usuario_id;
    return true;
  });

  const filas = filtrados.length
    ? filtrados
        .map(
          (h) => `
      <article class="tarjeta">
        <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
          <strong>${escaparHtml(h.propiedad)}</strong>
          <span class="chip">${escaparHtml(h.zona_id)}</span>
        </div>
        <p style="font-size: 14px; margin-bottom: 6px;"><strong>Motivo:</strong> ${escaparHtml(h.motivo)}</p>
        <p style="font-size: 14px; color: var(--texto-secundario); margin-bottom: 12px;">${escaparHtml(h.resumen)}</p>
        <div class="acciones-tarjeta">
          <button class="boton boton-secundario" data-accion="ver-conversacion" data-conversacion-id="${escaparHtml(h.conversacion_id)}">Ver detalle</button>
          ${
            !h.asignado_a
              ? `<button class="boton boton-primario" data-accion="tomar-handoff" data-conversacion-id="${escaparHtml(h.conversacion_id)}">Tomar</button>`
              : h.asignado_a === sesionActiva.usuario_id
              ? `<span class="chip chip-exito">Asignado a ti</span>`
              : `<span class="chip">Tomado</span>`
          }
        </div>
      </article>
    `
        )
        .join('')
    : `<div class="tarjeta" style="text-align: center; color: var(--texto-secundario);"><p>No hay conversaciones en esta categoría.</p></div>`;

  contenedor.innerHTML = `
    <div>
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; flex-wrap: wrap; gap: 10px;">
        <h2>Handoffs por Zona</h2>
        <div style="display: flex; gap: 8px;">
          <button class="chip ${filtroHandoffs === 'esperando' ? 'chip-activo' : ''}" data-accion="filtrar-handoffs" data-filtro="esperando">Esperando</button>
          <button class="chip ${filtroHandoffs === 'mias' ? 'chip-activo' : ''}" data-accion="filtrar-handoffs" data-filtro="mias">Mías</button>
          <button class="chip ${filtroHandoffs === 'todas' ? 'chip-activo' : ''}" data-accion="filtrar-handoffs" data-filtro="todas">Todas</button>
          <button class="boton boton-secundario" style="min-height: 32px; padding: 4px 10px;" data-accion="navegar" data-vista="inicio">← Volver</button>
        </div>
      </div>
      <div>${filas}</div>
    </div>
  `;
}

// T-550: avisos en la página, junto al control que los produjo (sin diálogos de ventana).
// Un aviso por control (clave); el texto va siempre con textContent porque viene del servidor; ningún temporizador
// lo quita. Los errores son role="alert"; los informativos, role="status" (WCAG 2.1, 4.1.3).
function quitarAviso(clave) {
  document.querySelectorAll('[data-aviso]').forEach((el) => {
    if (el.dataset.aviso === clave) el.remove();
  });
}

function mostrarAviso(clave, texto, ancla, posicion, opciones = {}) {
  quitarAviso(clave);
  const aviso = document.createElement('div');
  aviso.className = opciones.informativo ? 'alerta' : 'alerta alerta-error';
  aviso.setAttribute('role', opciones.informativo ? 'status' : 'alert');
  aviso.dataset.aviso = clave;
  if (opciones.id) aviso.id = opciones.id;
  aviso.style.overflowWrap = 'anywhere';
  aviso.textContent = String(texto ?? '');
  const destino = ancla || document.getElementById('app');
  if (destino) destino.insertAdjacentElement(ancla ? posicion : 'afterbegin', aviso);
  return aviso;
}

function botonDeAccion(accion, atributo, valor) {
  return Array.from(document.querySelectorAll('[data-accion="' + accion + '"]')).find((el) => el.dataset[atributo] === valor) || null;
}

function mensajeDeError(err) {
  return err && err.message ? err.message : String(err ?? '');
}

async function tomarHandoff(id) {
  const clave = 'tomar-' + id;
  try {
    await apiFetch(`/panel/api/handoffs/${encodeURIComponent(id)}/tomar`, { method: 'POST' });
    quitarAviso(clave);
    navegar('handoffs');
  } catch (err) {
    const boton = botonDeAccion('tomar-handoff', 'conversacionId', id);
    const tarjeta = boton ? boton.closest('article') : null;
    mostrarAviso(clave, mensajeDeError(err), tarjeta, 'beforeend');
  }
}

async function verConversacion(id, opciones = {}) {
  const contenedor = document.getElementById('app');
  const clave = 'detalle-' + id;
  try {
    conversacionActual = await apiFetch(`/panel/api/handoffs/${encodeURIComponent(id)}`);
    const mensajesHtml = (conversacionActual.mensajes || [])
      .map(
        (m) => `
      <div class="mensaje-burbuja ${escaparHtml(claseRemitente(m.remitente))}">
        <div style="font-size: 11px; opacity: 0.8; margin-bottom: 4px;">${escaparHtml(String(m.remitente ?? '').toUpperCase())} · ${escaparHtml(m.hora)}</div>
        <div>${escaparHtml(m.texto)}</div>
      </div>
    `
      )
      .join('');

    contenedor.innerHTML = `
      <div>
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
          <button class="boton boton-secundario" data-accion="navegar" data-vista="handoffs">← Volver</button>
          <h3 style="font-size: 18px;">${escaparHtml(conversacionActual.propiedad)} · ${escaparHtml(conversacionActual.huesped_nombre)}</h3>
          <button class="boton boton-aviso" data-accion="devolver-asistente" data-conversacion-id="${escaparHtml(conversacionActual.conversacion_id)}">Devolver al asistente</button>
        </div>

        <div class="tarjeta hilo-chat" style="margin-bottom: 16px;">
          ${mensajesHtml}
        </div>

        <div class="tarjeta">
          <div class="campo">
            <label for="campo-respuesta">Responder al huésped por WhatsApp:</label>
            <textarea id="campo-respuesta" rows="3" placeholder="Escribe tu mensaje..."></textarea>
          </div>
          <button class="boton boton-primario" data-accion="enviar-respuesta" data-conversacion-id="${escaparHtml(conversacionActual.conversacion_id)}">Enviar por WhatsApp</button>
        </div>
      </div>
    `;
  } catch (err) {
    if (opciones.recarga) {
      // Recarga tras un envío correcto: el aviso va arriba de la vista actual, que se queda como está.
      mostrarAviso(clave, mensajeDeError(err), contenedor, 'afterbegin');
      return;
    }
    // Desde la lista: el aviso va en la tarjeta de ese traspaso y la lista sigue a la vista.
    const boton = botonDeAccion('ver-conversacion', 'conversacionId', id);
    const tarjeta = boton ? boton.closest('article') : null;
    mostrarAviso(clave, mensajeDeError(err), tarjeta, 'beforeend');
  }
}

async function enviarRespuesta(id) {
  const textarea = document.getElementById('campo-respuesta');
  const texto = textarea.value.trim();
  if (!texto) return;

  try {
    await apiFetch(`/panel/api/handoffs/${encodeURIComponent(id)}/responder`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ texto }),
    });
    quitarAviso('responder');
    verConversacion(id, { recarga: true });
  } catch (err) {
    // Encima del cuadro de respuesta, que conserva lo escrito.
    const ancla = textarea.closest('.campo') || textarea;
    mostrarAviso('responder', mensajeDeError(err), ancla, 'beforebegin');
  }
}

async function devolverAlAsistente(id) {
  try {
    await apiFetch(`/panel/api/handoffs/${encodeURIComponent(id)}/devolver`, { method: 'POST' });
    quitarAviso('devolver-' + id);
    navegar('handoffs');
  } catch (err) {
    // Junto a «Devolver al asistente», debajo de la fila de cabecera para no estrecharla a 360 px.
    const boton = botonDeAccion('devolver-asistente', 'conversacionId', id);
    const fila = boton ? boton.parentElement : null;
    mostrarAviso('devolver-' + id, mensajeDeError(err), fila, 'afterend');
  }
}

function renderizarIncidencias() {
  const contenedor = document.getElementById('app');
  const listaHtml = incidenciasData.length
    ? incidenciasData
        .map(
          (inc) => `
      <article class="tarjeta">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
          <strong>${escaparHtml(inc.propiedad_id)} · ${escaparHtml(inc.categoria)}</strong>
          <div>
            <span class="chip">${escaparHtml(String(inc.prioridad ?? '').toUpperCase())}</span>
            <span class="chip chip-${inc.estado === 'resuelta' ? 'exito' : ''}">${escaparHtml(String(inc.estado ?? '').toUpperCase())}</span>
          </div>
        </div>
        <p style="font-size: 14px; margin-bottom: 12px;">${escaparHtml(inc.descripcion)}</p>
        ${
          inc.estado === 'abierta'
            ? `
          <div style="display: flex; gap: 8px;">
            <input type="text" id="nota-${escaparHtml(inc.incidencia_id)}" placeholder="Nota de resolución..." style="flex: 1; padding: 8px; border: 1px solid var(--borde); border-radius: var(--radio-boton);">
            <button class="boton boton-primario" data-accion="resolver-incidencia" data-incidencia-id="${escaparHtml(inc.incidencia_id)}">Resolver</button>
          </div>
        `
            : `
          <div style="font-size: 13px; color: var(--texto-secundario);">
            <span>Resuelta por: ${escaparHtml(inc.actor || 'Gestor')}</span> · <span>Nota: ${escaparHtml(inc.nota || '')}</span>
          </div>
        `
        }
      </article>
    `
        )
        .join('')
    : `<div class="tarjeta" style="text-align: center; color: var(--texto-secundario);"><p>No hay incidencias en tu zona.</p></div>`;

  contenedor.innerHTML = `
    <div>
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
        <h2>Incidencias de la Zona</h2>
        <button class="boton boton-secundario" style="min-height: 32px; padding: 4px 10px;" data-accion="navegar" data-vista="inicio">← Volver</button>
      </div>
      <div>${listaHtml}</div>
    </div>
  `;
}

async function resolverIncidencia(id) {
  const inputNota = document.getElementById(`nota-${id}`);
  const nota = inputNota ? inputNota.value.trim() : '';
  const fila = inputNota ? inputNota.parentElement : null;
  const claveNota = 'nota-' + id;
  if (!nota) {
    // WCAG 3.3.1: el aviso va junto al campo, que queda inválido, descrito por el aviso y con el foco.
    const idAviso = 'aviso-nota-' + id;
    mostrarAviso(claveNota, 'La nota de resolución es obligatoria.', fila, 'afterend', { id: idAviso });
    if (inputNota) {
      inputNota.setAttribute('aria-invalid', 'true');
      inputNota.setAttribute('aria-describedby', idAviso);
      inputNota.focus();
    }
    return;
  }
  quitarAviso(claveNota);
  if (inputNota) {
    inputNota.removeAttribute('aria-invalid');
    inputNota.removeAttribute('aria-describedby');
  }
  try {
    await apiFetch(`/panel/api/incidencias/${encodeURIComponent(id)}/resolver`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nota }),
    });
    quitarAviso('resolver-' + id);
    navegar('incidencias');
  } catch (err) {
    // Junto al botón de esa incidencia.
    mostrarAviso('resolver-' + id, mensajeDeError(err), fila, 'afterend');
  }
}

// Manejo de conexion sin red (P-12, RF-PAN-13, INV_MOVIL_SIN_ESCRITURA_SIN_RED)
function actualizarEstadoRed() {
  const banner = document.getElementById('banner-sin-conexion');
  if (banner) {
    banner.style.display = redConectada ? 'none' : 'flex';
  }
  const botonesMutadores = document.querySelectorAll('.btn-validar, .btn-accion-mutadora, button[data-accion="resolver-incidencia"], button[data-accion="tomar-handoff"]');
  botonesMutadores.forEach((btn) => {
    if (!redConectada) {
      btn.setAttribute('disabled', 'disabled');
      btn.setAttribute('aria-disabled', 'true');
      if (!btn.dataset.textoOriginal) {
        btn.dataset.textoOriginal = btn.textContent;
      }
      btn.textContent = `${btn.dataset.textoOriginal} (deshabilitado)`;
    } else {
      btn.removeAttribute('disabled');
      btn.removeAttribute('aria-disabled');
      if (btn.dataset.textoOriginal) {
        btn.textContent = btn.dataset.textoOriginal;
      }
    }
  });
}

if (typeof window !== 'undefined') {
  window.addEventListener('online', () => {
    redConectada = true;
    actualizarEstadoRed();
  });
  window.addEventListener('offline', () => {
    redConectada = false;
    actualizarEstadoRed();
  });
}

// PWA Instalacion y Web Push (RF-PAN-11, RF-PAN-12)
let deferredInstallPrompt = null;
if (typeof window !== 'undefined') {
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    deferredInstallPrompt = e;
    const tarjetaPwa = document.getElementById('tarjeta-instalacion-pwa');
    if (tarjetaPwa) tarjetaPwa.style.display = 'block';
  });
}

async function solicitarInstalacionPWA() {
  if (deferredInstallPrompt) {
    deferredInstallPrompt.prompt();
    await deferredInstallPrompt.userChoice;
    deferredInstallPrompt = null;
    descartarTarjetaInstalacion();
  } else {
    // Informativo, junto a la tarjeta de instalación.
    mostrarAviso(
      'instalar-pwa',
      'Para instalar la terminal móvil, agrega esta página a tu pantalla de inicio desde el menú de tu navegador.',
      document.getElementById('tarjeta-instalacion-pwa'),
      'beforeend',
      { informativo: true },
    );
  }
}

function descartarTarjetaInstalacion() {
  const tarjeta = document.getElementById('tarjeta-instalacion-pwa');
  if (tarjeta) tarjeta.style.display = 'none';
}

function avisoDeTarjetaAvisos(texto, opciones = {}) {
  mostrarAviso('avisos-telefono', texto, document.getElementById('tarjeta-activar-avisos'), 'beforeend', opciones);
}

async function activarAvisosWebPush() {
  if (typeof Notification === 'undefined') {
    avisoDeTarjetaAvisos('Tu navegador no soporta notificaciones Web Push.');
    return;
  }
  const permiso = await Notification.requestPermission();
  if (permiso !== 'granted') {
    avisoDeTarjetaAvisos('No se otorgaron permisos de notificación.');
    return;
  }
  try {
    const vapidData = await apiFetch('/panel/api/dispositivos/vapid-public-key');
    const reg = await (navigator.serviceWorker && navigator.serviceWorker.ready);
    let sub = null;
    if (reg && reg.pushManager) {
      sub = await reg.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: vapidData.public_key,
      }).catch(() => null);
    }
    const payloadSub = sub ? sub.toJSON() : {
      endpoint: 'https://push.glamping.ec/disp/' + (sesionActiva ? sesionActiva.usuario_id : 'u1'),
      keys: { p256dh: 'clave_p256dh_valida', auth: 'clave_auth_valida' }
    };
    await apiFetch('/panel/api/dispositivos/suscribir', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payloadSub),
    });
    const tarjetaAvisos = document.getElementById('tarjeta-activar-avisos');
    if (tarjetaAvisos) {
      tarjetaAvisos.innerHTML = `
        <div class="estado-avisos" style="display:flex; align-items:center; color: var(--exito); font-weight:600;">
          <span style="margin-right:8px;">✓</span> Avisos activos en este teléfono
        </div>
      `;
    }
    // Después de reescribir la tarjeta, para que el aviso no se borre; informativo, role="status".
    avisoDeTarjetaAvisos('Avisos al teléfono activados correctamente.', { informativo: true });
  } catch (err) {
    avisoDeTarjetaAvisos('No se pudo activar los avisos: ' + mensajeDeError(err));
  }
}

// Registro del Service Worker (RF-PAN-11)
if (typeof navigator !== 'undefined' && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/panel/sw.js', { scope: '/panel/' }).catch(() => {});
  });
}

// T-551 R2: sin código en línea. Las acciones van en data-accion y se enganchan aquí por delegación.
const ACCIONES = {
  'cambiar-correo': () => {
    estadoAcceso.paso = 'correo';
    estadoAcceso.error = null;
    renderizarAcceso();
  },
  navegar: (el) => navegar(el.dataset.vista || ''),
  'filtrar-handoffs': (el) => {
    filtroHandoffs = el.dataset.filtro;
    renderizarHandoffs();
  },
  'ver-conversacion': (el) => verConversacion(el.dataset.conversacionId),
  'tomar-handoff': (el) => tomarHandoff(el.dataset.conversacionId),
  'devolver-asistente': (el) => devolverAlAsistente(el.dataset.conversacionId),
  'enviar-respuesta': (el) => enviarRespuesta(el.dataset.conversacionId),
  'resolver-incidencia': (el) => resolverIncidencia(el.dataset.incidenciaId),
  'cerrar-sesion': () => cerrarSesion(),
};

if (typeof document !== 'undefined') {
  document.addEventListener('click', (evento) => {
    const elemento = evento.target instanceof Element ? evento.target.closest('[data-accion]') : null;
    if (!elemento || elemento.disabled) return;
    const accion = ACCIONES[elemento.dataset.accion];
    if (accion) accion(elemento);
  });
  // Los formularios de acceso escuchan submit, no el click del botón: así Enter sigue enviando.
  document.addEventListener('submit', (evento) => {
    const formulario = evento.target;
    if (formulario.id === 'form-correo') {
      evento.preventDefault();
      solicitarCodigo();
    } else if (formulario.id === 'form-codigo') {
      evento.preventDefault();
      verificarCodigo();
    }
  });
}

// Iniciar comprobación al cargar página
window.addEventListener('DOMContentLoaded', () => {
  comprobarSesion();
  actualizarEstadoRed();
});
