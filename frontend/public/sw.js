self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open("table-return-shell-v1").then((cache) => cache.addAll(["/", "/login", "/home"]))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", (event) => {
  if (event.request.mode !== "navigate") return;
  event.respondWith(
    fetch(event.request).catch(() => caches.match("/").then((cached) => cached || Response.error()))
  );
});
