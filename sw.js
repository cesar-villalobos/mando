// Service worker de Mando.
// Necesario para mostrar notificaciones del sistema en Android (Chrome no permite
// `new Notification()` en móviles) y para responder desde la propia notificación.
// No guarda nada en caché: la app siempre requiere el servidor local.

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', (e) => e.waitUntil(self.clients.claim()));

async function focusApp(ref) {
  const wins = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
  for (const w of wins) {
    if ('focus' in w) {
      await w.focus();
      if (ref) w.postMessage({ type: 'focus-card', ref });
      return;
    }
  }
  await self.clients.openWindow('/' + (ref ? '#d-' + ref : ''));
}

// Web Push: avisos con la app cerrada. Son genéricos a propósito: pasan por el servicio de push
// del navegador (en internet), así que solo dicen qué pasó; el detalle se ve al abrir la app.
const PUSH_TEXT = {
  decision: ['Claude necesita tu decisión', 'Abre Mando para revisarla.'],
  done: ['Claude terminó una tarea', 'Abre Mando para ver el resultado.'],
  error: ['Una tarea terminó con error', 'Abre Mando para ver qué pasó.'],
  test: ['Mando · prueba', 'Así llegarán los avisos con la app cerrada.'],
  summary: ['Resumen del día', 'Abre Mando para ver lo que hizo Claude hoy.'],
};
const PUSH_TEXT_EN = {
  decision: ['Claude needs your decision', 'Open Mando to review it.'],
  done: ['Claude finished a task', 'Open Mando to see the result.'],
  error: ['A task finished with an error', 'Open Mando to see what happened.'],
  test: ['Mando · test', 'This is how alerts will arrive with the app closed.'],
  summary: ['Daily summary', 'Open Mando to see what Claude did today.'],
};
// Idioma elegido en la página (i18n.js lo guarda en la Cache API, que el service worker puede leer)
async function uiLang() {
  try {
    const r = await (await caches.open('mando-prefs')).match('/__lang');
    return r ? (await r.text()) : 'es';
  } catch (_) { return 'es'; }
}
async function showPush(m) {
  const en = (await uiLang()) === 'en';
  const texts = en ? PUSH_TEXT_EN : PUSH_TEXT;
  const [title, base] = texts[m.k] || texts.decision;
  let body = base;
  if ((m.k === 'done' || m.k === 'error') && Number.isInteger(m.d)) {   // solo números: duración y archivos
    const dur = m.d < 60 ? `${m.d} s` : m.d < 3600 ? `${Math.floor(m.d / 60)} min` : `${Math.floor(m.d / 3600)} h ${Math.floor(m.d % 3600 / 60)} min`;
    const n = Number.isInteger(m.f) && m.f > 0 ? m.f : 0;
    const files = !n ? '' : en ? ` · changed ${n} file${n === 1 ? '' : 's'}` : ` · cambió ${n} archivo${n === 1 ? '' : 's'}`;
    body = en ? `Took ${dur}${files}. ${base}` : `Duró ${dur}${files}. ${base}`;
  }
  return { title, body };
}
self.addEventListener('push', (e) => {
  let m = {};
  try { m = e.data ? e.data.json() : {}; } catch (_) { /* aviso sin datos: genérico */ }
  const tag = m.k === 'decision' && m.ref ? 'cr-' + m.ref : m.k === 'test' ? 'cr-test' : m.k === 'summary' ? 'cr-summary' : 'cr-done';
  e.waitUntil(showPush(m).then(({ title, body }) => self.registration.showNotification(title, {
    body, tag, renotify: true, icon: '/icon.svg', badge: '/icon.svg',
    requireInteraction: m.k === 'decision', vibrate: [200, 100, 200],
    data: { ref: m.k === 'decision' ? m.ref : '' },   // sin botones Aprobar/Rechazar: no se ve qué se aprueba
  })));
});
// El navegador renovó la suscripción: se registra la nueva (la cookie de la sesión va con la petición)
self.addEventListener('pushsubscriptionchange', (e) => {
  e.waitUntil((async () => {
    const opts = e.oldSubscription && e.oldSubscription.options;
    const sub = e.newSubscription || (opts && await self.registration.pushManager.subscribe(opts));
    if (!sub) return;
    await fetch('/api/cmd', { method: 'POST', credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', 'X-CR': '1' },
      body: JSON.stringify({ cmd: 'push_subscribe', sub: sub.toJSON() }) });
  })());
});

self.addEventListener('notificationclick', (e) => {
  const n = e.notification;
  const { ref } = n.data || {};
  n.close();
  e.waitUntil((async () => {
    // Botones «Aprobar» / «Rechazar» de la notificación: decide sin abrir la app
    if (ref && (e.action === 'y' || e.action === 'n')) {
      try {
        const r = await fetch('/api/decide', {
          method: 'POST',
          credentials: 'same-origin',
          headers: { 'Content-Type': 'application/json', 'X-CR': '1' },
          body: JSON.stringify({ ref, choice: e.action }),
        });
        if (r.ok) return;
      } catch (_) { /* sin conexión: abre la app para decidir ahí */ }
    }
    await focusApp(ref);
  })());
});
