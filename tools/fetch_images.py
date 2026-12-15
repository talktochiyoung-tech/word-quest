# -*- coding: utf-8 -*-
"""위키백과 문서의 대표 사진을 img/<단어>.<확장자> 로 내려받아요.
사용: python tools/fetch_images.py            (없는 것만 받기)
      python tools/fetch_images.py dog=Puppy   (한 단어를 다른 문서 사진으로 바꾸기)
"""
import json, os, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from enrich import IMG

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'img')
UA = {'User-Agent': 'WordQuestFamilyApp/1.0 (personal, non-commercial)'}
os.makedirs(OUT, exist_ok=True)

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def existing(word):
    for f in os.listdir(OUT):
        if os.path.splitext(f)[0] == word:
            return f
    return None

def thumbs(titles):
    q = {'action': 'query', 'prop': 'pageimages', 'piprop': 'thumbnail', 'pithumbsize': '480', 'redirects': '1',
         'format': 'json', 'titles': '|'.join(titles)}
    d = json.loads(get('https://en.wikipedia.org/w/api.php?' + urllib.parse.urlencode(q)))['query']
    norm = {n['from']: n['to'] for n in d.get('normalized', [])}
    redir = {n['from']: n['to'] for n in d.get('redirects', [])}
    found = {p['title']: p.get('thumbnail', {}).get('source') for p in d.get('pages', {}).values()}
    out = {}
    for t in titles:
        t2 = norm.get(t, t); t2 = redir.get(t2, t2)
        out[t] = found.get(t2)
    return out

def main():
    todo = dict(IMG)
    force = {}
    for a in sys.argv[1:]:
        w, t = a.split('=', 1); force[w] = t
    if force:
        todo = force
        for w in force:
            f = existing(w)
            if f: os.remove(os.path.join(OUT, f))
    todo = {w: t for w, t in todo.items() if not existing(w)}
    items = list(todo.items()); missing = []
    for i in range(0, len(items), 40):
        chunk = items[i:i + 40]
        res = thumbs([t for _, t in chunk])
        for w, t in chunk:
            src = res.get(t)
            if not src:
                missing.append(f'{w} ({t})'); continue
            ext = os.path.splitext(urllib.parse.urlparse(src).path)[1].lower() or '.jpg'
            if ext not in ('.jpg', '.jpeg', '.png', '.gif', '.webp'): ext = '.jpg'
            try:
                data = get(src)
                open(os.path.join(OUT, w + ext), 'wb').write(data)
                print('ok', w, len(data) // 1024, 'KB')
            except Exception as e:
                missing.append(f'{w} ({t}: {e})')
            time.sleep(0.15)
    print('MISSING', len(missing), missing)

main()
