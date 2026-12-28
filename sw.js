// Keeps what a visitor has already downloaded, so coming back is quick and the map works offline.
// The page itself is always asked for fresh; the copy kept here is only for a slow or missing connection.
const STORE = 'shalek-islands-1'
const mine = url => url.origin === location.origin && url.pathname.startsWith(new URL(registration.scope).pathname)
self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', e => e.waitUntil(caches.keys()
  // Other projects share this address, so only this project's old stores are cleared.
  .then(names => Promise.all(names.filter(n => n.startsWith('shalek-islands-') && n !== STORE).map(n => caches.delete(n))))
  .then(() => self.clients.claim())))

const keep = async (request, answer) => {
  if (!answer.ok || answer.type !== 'basic') return
  const store = await caches.open(STORE), url = new URL(request.url)
  await store.put(url.href, answer)
  // A file with a new version replaces its older one.
  if (url.search) for (const old of await store.keys()) { const u = new URL(old.url); if (u.pathname === url.pathname && u.search !== url.search) await store.delete(old) }
}
async function fresh(e, url) {
  const saved = await caches.match(url.origin + url.pathname, {cacheName: STORE})
  // Checked with the server every time. Otherwise the browser reuses its own copy for ten minutes.
  const asked = fetch(url.href, {cache: 'no-cache', credentials: 'same-origin'}).then(answer => { e.waitUntil(keep(new Request(url.origin + url.pathname), answer.clone())); return answer })
  if (!saved) return asked
  asked.catch(() => {})
  // Four seconds is long enough for a new version to arrive on most connections.
  const patience = new Promise(done => setTimeout(done, 4000, saved.clone()))
  return Promise.race([asked.catch(() => saved), patience])
}
async function stored(e, url) {
  const saved = await caches.match(url.href, {cacheName: STORE})
  if (saved) return saved
  const answer = await fetch(e.request); e.waitUntil(keep(e.request, answer.clone())); return answer
}
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url)
  if (e.request.method !== 'GET' || e.request.headers.has('range') || !mine(url)) return
  // A file named with its version never changes. Everything else is asked for fresh.
  e.respondWith(url.search.startsWith('?v=') ? stored(e, url) : fresh(e, url))
})
