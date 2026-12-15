// 앱으로 설치되게 해 주는 서비스 워커.
// 항상 인터넷에서 새 파일을 먼저 받고(업데이트가 바로 반영), 인터넷이 안 되면 마지막에 받은 파일을 보여 줘요.
const CACHE = 'wordquest-v2';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  e.respondWith(
    // 화면·코드 파일(html/js/json)은 기기에 남은 예전 파일 대신 항상 새로 확인해요 (GitHub는 10분 동안 예전 파일을 쓰게 해서)
    (req.mode === 'navigate' ? fetch(req.url, { cache:'no-cache', credentials:'same-origin' })
      : /(\/|\.html|\.js|\.json|\.webmanifest)$/.test(new URL(req.url).pathname) ? fetch(req, { cache:'no-cache' })
      : fetch(req)).then(res => {
      if (res.ok && res.type === 'basic') { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }
      return res;
    }).catch(() => caches.match(req, { ignoreSearch: true }).then(r => r || caches.match('./')))
  );
});
