// Maktabah service worker — versi diganti otomatis oleh build.py
const VER = '__VERSION__';
const SHELL = 'mk-shell-' + VER;
const PRE = ['/', '/index.html', '/app.js', '/trans.js', '/style.css', '/manifest.webmanifest', '/fonts/Amiri-Regular.woff', '/fonts/Amiri-Bold.woff', '/fonts/UthmanicHafs.woff',
  '/icons/icon-192.png', '/icons/icon-512.png', '/icons/logo.png', '/icons/favicon.png', '/icons/apple-touch-icon.png', '/data/books.json',
  '/pdfjs/web/viewer.html', '/pdfjs/web/viewer.mjs', '/pdfjs/web/viewer.css', '/pdfjs/build/pdf.mjs', '/pdfjs/build/pdf.worker.mjs',
  '/pdfjs/web/locale/locale.json', '/pdfjs/web/locale/ar/viewer.ftl'];
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(SHELL).then(c => Promise.all(PRE.map(u => fetch(new Request(u, { cache: 'reload' })).then(r => r.ok ? c.put(u, r) : 0).catch(() => 0))))); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== SHELL && k !== 'mk-pdf' && k !== 'mk-data').map(k => caches.delete(k)))).then(() => self.clients.claim())); });
const NF = new Set(['/', '/index.html', '/app.js', '/trans.js', '/style.css', '/manifest.webmanifest', '/sw.js', '/data/books.json']);
async function rangeFrom(resp, range) {
  const buf = await resp.arrayBuffer(); const m = /bytes=(\d+)-(\d*)/.exec(range); const s = +m[1]; const e = m[2] ? +m[2] : buf.byteLength - 1;
  return new Response(buf.slice(s, e + 1), { status: 206, headers: { 'Content-Type': 'application/pdf', 'Content-Range': `bytes ${s}-${e}/${buf.byteLength}`, 'Content-Length': String(e - s + 1), 'Accept-Ranges': 'bytes' } });
}
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url); if (u.origin !== location.origin || e.request.method !== 'GET') return;
  if (u.pathname.startsWith('/pdf/')) {
    e.respondWith((async () => {
      const c = await caches.open('mk-pdf'); const hit = await c.match(u.pathname + u.search);
      if (hit) { const r = e.request.headers.get('range'); return r ? rangeFrom(hit, r) : hit; }
      return fetch(e.request);
    })()); return;
  }
  if (u.pathname.startsWith('/data/') && u.pathname !== '/data/books.json') {
    e.respondWith(caches.open('mk-data').then(async c => { const hit = await c.match(e.request); if (hit) return hit; const r = await fetch(e.request); if (r.ok) c.put(e.request, r.clone()); return r; })); return;
  }
  if (NF.has(u.pathname) && e.request.mode !== 'navigate') {
    e.respondWith(fetch(e.request, { cache: 'no-cache' }).then(r => { if (r.ok) { const c2 = r.clone(); caches.open(SHELL).then(c => c.put(u.pathname, c2)); } return r; }).catch(() => caches.match(u.pathname)));
    return;
  }
  if (u.pathname === '/data/books.json' || e.request.mode === 'navigate') {
    e.respondWith(fetch(e.request).then(r => { if (r.ok) caches.open(SHELL).then(c => c.put(e.request.mode === 'navigate' ? '/' : e.request, r.clone())); return r; }).catch(() => caches.match(e.request.mode === 'navigate' ? (u.pathname.startsWith('/pdfjs/') ? u.pathname : '/') : e.request, { ignoreSearch: e.request.mode === 'navigate' })));
    return;
  }
  e.respondWith(caches.match(e.request, { ignoreSearch: u.pathname.startsWith('/pdfjs/') }).then(hit => hit || fetch(e.request).then(r => { if (r.ok) caches.open(SHELL).then(c => c.put(e.request, r.clone())); return r; })));
});
