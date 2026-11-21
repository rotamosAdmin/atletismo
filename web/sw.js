/* Service worker: caché primero para la estructura, red primero para los datos (JSON). */
const VERSION = 'planning-v2';
const ESTRUCTURA = ['./', 'index.html', 'style.css', 'app.js', 'manifest.json', 'icon.svg'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(ESTRUCTURA)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(claves => Promise.all(claves.filter(k => k !== VERSION).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

async function redPrimero(req) {
  const cache = await caches.open(VERSION);
  try {
    const resp = await fetch(req, { cache: 'no-cache' });
    if (resp.ok) cache.put(req, resp.clone());
    return resp;
  } catch (e) {
    const guardada = await cache.match(req, { ignoreSearch: true });
    if (guardada) return guardada;
    throw e;
  }
}

async function cachePrimero(req) {
  const cache = await caches.open(VERSION);
  const guardada = await cache.match(req, { ignoreSearch: true });
  const red = fetch(req).then(resp => {
    if (resp.ok) cache.put(req, resp.clone());
    return resp;
  });
  if (guardada) {
    red.catch(() => {}); // se actualiza en segundo plano para la próxima visita
    return guardada;
  }
  return red;
}

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.endsWith('.json') && url.pathname.includes('/jornadas/')) {
    e.respondWith(redPrimero(req));
  } else if (url.pathname.includes('/descargas/')) {
    e.respondWith(redPrimero(req));
  } else if (req.mode === 'navigate') {
    // Solo la portada se sirve desde caché; cualquier otra ruta va a la red (y da 404 si no existe).
    const inicio = new URL(self.registration.scope).pathname;
    if (url.pathname === inicio || url.pathname === inicio + 'index.html') {
      e.respondWith(cachePrimero(new Request(new URL('index.html', self.registration.scope))));
    }
  } else {
    e.respondWith(cachePrimero(req));
  }
});
