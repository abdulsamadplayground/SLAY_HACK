// Minimal offline-shell service worker for the FixFirst PWA.
//
// Network-FIRST for everything, with the cache only as an offline fallback.
// A cache-first shell is a trap for a frequently-redeployed SPA: each deploy
// ships a fresh index.html that points at new hashed /assets/*.js|css and
// deletes the old ones, so a cached old index.html 404s on a bundle that no
// longer exists. Network-first means a new deploy always loads when online,
// and the cache is used only when the network is unavailable.
//
// Bump CACHE whenever this file changes so `activate` purges the previous
// (possibly stale) cache for every already-installed client.
const CACHE = "fixfirst-shell-v2";
const SHELL = ["/", "/index.html", "/manifest.webmanifest", "/icon.svg"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))),
      )
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;
  const url = new URL(request.url);

  // Only handle our own origin; let API and cross-origin requests pass through.
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/api")) return;

  // Network-first: always try the live network so new deploys load. Cache the
  // fresh response as an offline fallback, and on a network failure serve the
  // cached request (or the app shell for navigations).
  event.respondWith(
    fetch(request)
      .then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(request, copy)).catch(() => {});
        return res;
      })
      .catch(() =>
        caches
          .match(request)
          .then((cached) => cached || caches.match("/index.html")),
      ),
  );
});
