/* Service worker: red primero para todo, caché para cuando no hay conexión (o la red no responde). */
const VERSION = 'planning-v3';
const ESTRUCTURA = ['./', 'index.html', 'style.css', 'app.js', 'manifest.json', 'icon.svg'];
const ESPERA_MS = 3000; // con una red que no responde, la estructura guardada se sirve tras esta espera

self.addEventListener('install', e => {
  e.waitUntil(
    caches.open(VERSION)
      .then(c => c.addAll(ESTRUCTURA.map(u => new Request(u, { cache: 'reload' }))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    const antiguas = (await caches.keys()).filter(k => k !== VERSION);
    await Promise.all(antiguas.map(k => caches.delete(k)));
    await self.clients.claim();
    if (!antiguas.length) return; // primera instalación: la página ya es la actual
    // Las páginas abiertas pueden venir de la versión anterior: se recargan una vez. No se espera a la
    // recarga, que a su vez necesita que este service worker haya terminado de activarse.
    const ventanas = await self.clients.matchAll({ type: 'window' });
    ventanas.forEach(v => {
      const destino = new URL(v.url);
      destino.searchParams.set('v', VERSION); // ir a la misma dirección con «#…» no recargaría la página
      v.navigate(destino.href).catch(() => {});
    });
  })());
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

/** Como redPrimero, pero sin dejar la web en blanco si la red tarda o responde con un error. */
async function estructura(evento, req) {
  const red = redPrimero(req);
  evento.waitUntil(red.catch(() => {})); // aunque se sirva la guardada, la descarga termina y se guarda
  const guardada = await (await caches.open(VERSION)).match(req, { ignoreSearch: true });
  if (!guardada) return red;
  return Promise.race([
    red.then(resp => (resp.ok ? resp : guardada), () => guardada),
    new Promise(resolver => setTimeout(resolver, ESPERA_MS, guardada)),
  ]);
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
    // Solo la portada tiene copia guardada; cualquier otra ruta va a la red (y da 404 si no existe).
    const inicio = new URL(self.registration.scope).pathname;
    if (url.pathname === inicio || url.pathname === inicio + 'index.html') {
      e.respondWith(estructura(e, new Request(new URL('index.html', self.registration.scope))));
    }
  } else {
    e.respondWith(estructura(e, req));
  }
});
