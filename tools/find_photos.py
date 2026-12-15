# -*- coding: utf-8 -*-
"""단어 뜻이 보이는 사진 후보 찾기 (Openverse: Flickr·위키미디어 등 사진 모음 검색).
1) python tools/find_photos.py search      → tools/cand/candidates.json (단어마다 후보 8장 정보)
2) python tools/find_photos.py thumbs 3    → 후보 앞 3장 작은 사진을 tools/cand/ 에 받기 (검수용)
3) python tools/find_photos.py pick "dog=0 cat=2 ..." → 고른 후보를 img/<단어>.jpg 로 받기
"""
import json, os, sys, time, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from queries import Q

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAND = os.path.join(ROOT, 'tools', 'cand'); os.makedirs(CAND, exist_ok=True)
CJ = os.path.join(CAND, 'candidates.json')
UA = {'User-Agent': 'WordQuestFamilyApp/1.0 (personal, non-commercial)'}

def get(url, tries=4):
    for t in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500: time.sleep(20 * (t + 1)); continue
            raise
        except Exception:
            time.sleep(3)
    raise RuntimeError('fail ' + url)

def small(c, size='n'):
    u = c['url']
    if 'staticflickr.com' in u:  # 플리커는 크기 글자만 바꾸면 작은 사진
        base, ext = os.path.splitext(u)
        base = base.rsplit('_', 1)[0] if base.count('_') >= 2 else base
        return f'{base}_{size}{ext}'
    return c['thumb']

def search():
    data = json.load(open(CJ, encoding='utf-8')) if os.path.exists(CJ) else {}
    for w, q in Q.items():
        if not q or w in data: continue
        url = 'https://api.openverse.org/v1/images/?' + urllib.parse.urlencode({'q': q, 'page_size': 12, 'mature': 'false'})
        res = json.loads(get(url)).get('results', [])
        data[w] = [{'id': r['id'], 'url': r['url'], 'thumb': r.get('thumbnail') or '', 'title': r.get('title', ''),
                    'creator': r.get('creator', ''), 'license': r.get('license', ''), 'page': r.get('foreign_landing_url', '')}
                   for r in res if r.get('url')][:8]
        print(w, len(data[w]), flush=True)
        json.dump(data, open(CJ, 'w', encoding='utf-8'), ensure_ascii=False)
        time.sleep(1.2)

def thumbs(n):
    data = json.load(open(CJ, encoding='utf-8'))
    for w, cs in data.items():
        for i, c in enumerate(cs[:n]):
            p = os.path.join(CAND, f'{w}_{i}.jpg')
            if os.path.exists(p): continue
            try: open(p, 'wb').write(get(small(c, 'm')))
            except Exception as e: print('x', w, i, e)
            time.sleep(0.1)
    print('done')

def pick(spec):
    data = json.load(open(CJ, encoding='utf-8'))
    credits = json.load(open(os.path.join(ROOT, 'tools', 'photo_credits.json'), encoding='utf-8')) if os.path.exists(os.path.join(ROOT, 'tools', 'photo_credits.json')) else {}
    for part in spec.split():
        w, i = part.split('='); c = data[w][int(i)]
        for f in os.listdir(os.path.join(ROOT, 'img')):
            if os.path.splitext(f)[0] == w: os.remove(os.path.join(ROOT, 'img', f))
        open(os.path.join(ROOT, 'img', w + '.jpg'), 'wb').write(get(small(c, 'z')))
        credits[w] = {k: c[k] for k in ('title', 'creator', 'license', 'page')}
        print('ok', w, flush=True)
        time.sleep(0.1)
    json.dump(credits, open(os.path.join(ROOT, 'tools', 'photo_credits.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

cmd = sys.argv[1]
if cmd == 'search': search()
elif cmd == 'thumbs': thumbs(int(sys.argv[2]))
elif cmd == 'pick': pick(sys.argv[2])
