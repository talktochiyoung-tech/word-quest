// 앱으로 설치되게 해 주는 서비스 워커.
// 항상 인터넷에서 새 파일을 먼저 받고(업데이트가 바로 반영), 인터넷이 안 되면 마지막에 받은 파일을 보여 줘요.
const CACHE = 'wordquest-v1';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  e.respondWith(
    fetch(req).then(res => {
      if (res.ok && res.type === 'basic') { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }
      return res;
    }).catch(() => caches.match(req, { ignoreSearch: true }).then(r => r || caches.match('./')))
  );
});
