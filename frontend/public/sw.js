const offline = "/offline.html",
  shell = "dsa-public-v1";
self.addEventListener("install", (event) =>
  event.waitUntil(caches.open(shell).then((c) => c.add(offline))),
);
self.addEventListener("fetch", (event) => {
  const r = event.request,
    url = new URL(r.url);
  if (
    r.method === "GET" &&
    r.mode === "navigate" &&
    url.origin === location.origin &&
    !url.pathname.startsWith("/api/")
  ) {
    event.respondWith(fetch(r).catch(() => caches.match(offline)));
  }
});
