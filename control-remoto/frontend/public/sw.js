// Service worker: red primero con respaldo en caché (la app siempre fresca
// cuando hay red; el cascarón funciona sin red). El API nunca se cachea.
const CACHE = 'control-remoto-v1'

self.addEventListener('install', () => self.skipWaiting())

self.addEventListener('activate', (evento) => {
  evento.waitUntil(
    caches
      .keys()
      .then((llaves) => Promise.all(llaves.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  )
})

self.addEventListener('fetch', (evento) => {
  const url = new URL(evento.request.url)
  if (evento.request.method !== 'GET' || url.origin !== location.origin || url.pathname.startsWith('/api')) {
    return
  }
  evento.respondWith(
    caches.open(CACHE).then(async (cache) => {
      try {
        const fresca = await fetch(evento.request)
        cache.put(evento.request, fresca.clone())
        return fresca
      } catch {
        const guardada = await cache.match(evento.request)
        return guardada || cache.match('/')
      }
    })
  )
})
