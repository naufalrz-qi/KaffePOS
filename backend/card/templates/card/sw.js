// Network-first: kartu selalu terbaru saat online; saat offline atau sinyal lemah tampil salinan terakhir (PRD C-03).
const STORE = "kartu", SLOW = 4000;

async function load(request) {
  const response = await fetch(request);
  if (response.ok) await (await caches.open(STORE)).put(request, response.clone());
  else if (response.status === 410) await caches.delete(STORE);  // kartu dicabut / akun dihapus
  return response;
}

async function answer(request) {
  const fresh = load(request);
  const saved = await caches.match(request, {ignoreVary: true});
  if (!saved) return fresh;
  const late = new Promise(done => setTimeout(done, SLOW, saved));
  const response = await Promise.race([fresh.catch(() => saved), late]);
  return response.status >= 500 ? saved : response;
}

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", event => event.waitUntil(clients.claim()));
self.addEventListener("fetch", event => {
  const path = new URL(event.request.url).pathname;
  if (event.request.method === "GET" && /^\/k\/[^/]+\/(riwayat\/)?$/.test(path)) event.respondWith(answer(event.request));
});
