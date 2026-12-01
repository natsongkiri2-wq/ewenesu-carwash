// Bumping this version string is what forces browsers to notice the service
// worker itself has changed and go through install/activate again — without
// it, edits to index.html alone can get stuck being served from a stale
// cache indefinitely, since browsers only re-check the SW file byte-for-byte.
const CACHE_NAME = 'ewenesu-carwash-v14';
const APP_FILES = [
  './',
  './index.html',
  './manifest.json',
  './icon-192.png',
  './icon-512.png',
  './apple-touch-icon.png',
  './logo-96.png',
];
// Fonts and libraries from other sites. Cached one by one, so a single slow
// or failed download no longer stops the whole update (phones then stayed
// on the old version).
const CDN_FILES = [
  'https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:wght@400;500;600&display=swap',
  'https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js',
  'https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js',
  'https://cdnjs.cloudflare.com/ajax/libs/jspdf-autotable/3.8.2/jspdf.plugin.autotable.min.js'
];
// How long to wait for the network before opening the saved copy instead.
const NETWORK_TIMEOUT_MS = 3000;

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache =>
      cache.addAll(APP_FILES).then(() =>
        Promise.all(CDN_FILES.map(url => cache.add(url).catch(() => {})))
      )
    )
  );
  self.skipWaiting();
});
// Activate: clear old caches
self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k)))
    )
  );
  self.clients.claim();
});
// Fetch strategy:
// - App page: NETWORK-FIRST with a 3-second limit. Online, the latest version
//   loads; on weak or no signal the saved copy opens after 3 seconds at most
//   (the network answer still updates the saved copy for next time).
// - Everything else (fonts, libraries, icons): CACHE-FIRST.
self.addEventListener('fetch', event => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const isAppShell = req.mode === 'navigate' || req.url.endsWith('/index.html') || req.url.endsWith('/');
  if (isAppShell) {
    const fromNetwork = fetch(req).then(response => {
      if (response.status === 200) {
        const clone = response.clone();
        return caches.open(CACHE_NAME).then(cache => cache.put(req, clone)).then(() => response, () => response);
      }
      return response;
    });
    const fromCache = () => caches.match(req).then(cached => cached || caches.match('./index.html'));
    event.waitUntil(fromNetwork.catch(() => {}));
    event.respondWith(new Promise(resolve => {
      let done = false;
      const finish = r => { if (!done && r) { done = true; resolve(r); } };
      const timer = setTimeout(() => fromCache().then(finish), NETWORK_TIMEOUT_MS);
      fromNetwork.then(r => { clearTimeout(timer); finish(r); })
        .catch(() => { clearTimeout(timer); fromCache().then(c => finish(c || Response.error())); });
    }));
    return;
  }
  event.respondWith(
    caches.match(req).then(cached => {
      if (cached) return cached;
      return fetch(req).then(response => {
        if (response.status === 200) {
          const clone = response.clone();
          caches.open(CACHE_NAME).then(cache => cache.put(req, clone));
        }
        return response;
      });
    })
  );
});
