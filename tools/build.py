# -*- coding: utf-8 -*-
"""엑셀 단어장 + 보강 데이터(enrich.py) + 사진(img/) → words.js
사용: python tools/build.py "C:/Users/.../초2 1,2week.xlsx"
"""
import hashlib, json, os, re, sys, zipfile, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(__file__))
import enrich as E

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
MEAN = re.compile(r'([a-z]+)\.\s*\(([^)]*)\)\s*(.*?)(?=\s*,?\s*\b[a-z]+\.\s*\(|$)')

def read_xlsx(path):
    z = zipfile.ZipFile(path)
    ss = [''.join(t.text or '' for t in si.iter(M + 't')) for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall(M + 'si')]
    rows = []
    for row in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).iter(M + 'row'):
        c = {}
        for cell in row.findall(M + 'c'):
            v = cell.find(M + 'v'); t = cell.get('t'); col = re.match(r'[A-Z]+', cell.get('r')).group()
            if t == 'inlineStr': c[col] = ''.join(x.text or '' for x in cell.iter(M + 't'))
            elif v is not None: c[col] = ss[int(v.text)] if t == 's' else v.text
        if c.get('A'): rows.append(c)
    return rows

def parse(c):
    m = re.match(r'(.+?)\s*\((.*)\)\s*$', c['A'])
    w, ipa = (m.group(1).strip(), m.group(2)) if m else (c['A'].strip(), '')
    lines = [l.strip() for l in c.get('C', '').split('\n') if l.strip()]
    ex = c.get('B', '').strip(); xi = lines.index(ex) if ex in lines else len(lines)
    means = [{'p': p, 'k': k.strip().rstrip(',')} for l in lines[1:xi] for p, _, k in MEAN.findall(l)]
    return {'w': w, 'ipa': ipa, 'm': means, 'ex': ex, 'exKo': ' '.join(lines[xi + 1:])}

def main(xlsx):
    words = [parse(r) for r in read_xlsx(xlsx)]
    have = {w['w'].lower() for w in words}
    imgs = {os.path.splitext(f)[0]: f for f in os.listdir(os.path.join(ROOT, 'img'))}
    cp = os.path.join(ROOT, 'tools', 'photo_credits.json')
    credits = json.load(open(cp, encoding='utf-8')) if os.path.exists(cp) else {}
    ant, syn = {}, {}
    for a, b in E.ANT:
        if a in have and b in have:
            ant.setdefault(a, []).append(b); ant.setdefault(b, []).append(a)
    for g in E.SYN:
        g = [x for x in g if x in have]
        for x in g:
            others = [y for y in g if y != x]
            if others: syn.setdefault(x, []).extend(y for y in others if y not in syn.get(x, []))
    out = []
    for w in words:
        k = w['w'].lower()
        w.update(E.FIX.get(k, {}))
        if k in E.SPLIT:
            parts, exs = E.SPLIT[k]
            p0 = w['m'][0]['p']
            w['m'] = [{'p': p0, 'k': part} for part in parts]
            sense = exs
        else:
            sense = E.SENSE.get(k)
        if sense:
            assert len(sense) == len(w['m']), k
            for m, s in zip(w['m'], sense):
                m['ex'], m['exKo'] = (w['ex'], w['exKo']) if s == 'orig' else s
        if k in E.CORE: w['core'] = E.CORE[k]
        if k in ant: w['ant'] = ant[k]
        if k in syn: w['syn'] = syn[k]
        w['emo'] = E.EMO.get(k, '')
        if k in imgs and (k in credits or k not in E.IMG_NONE):
            w['img'] = 'img/' + imgs[k] + '?v=' + str(int(os.path.getmtime(os.path.join(ROOT, 'img', imgs[k]))))
            c = credits.get(k)
            w['src'] = (f"{c['creator'] or '작가 미상'} · {c['license'].upper()} · Openverse" if c else f"위키백과 '{E.IMG.get(k, '')}' 문서")
        # 미리 녹음한 소리 (tools/make_audio.py)
        def au(rel):
            return rel if os.path.exists(os.path.join(ROOT, rel)) else None
        sid = lambda t: hashlib.md5(t.encode('utf-8')).hexdigest()[:10]
        a = au('audio/w/' + re.sub(r'[^a-z]', '_', k) + '.mp3')
        if a: w['au'] = a
        a = au('audio/s/' + sid(w['ex']) + '.mp3') if w['ex'] else None
        if a: w['exAu'] = a
        for m in w['m']:
            if m.get('ex'):
                a = au('audio/s/' + sid(m['ex']) + '.mp3')
                if a: m['au'] = a
        out.append(w)
    js = json.dumps(out, ensure_ascii=False, separators=(',', ':')).replace('},{"w"', '},\n{"w"')
    open(os.path.join(ROOT, 'words.js'), 'w', encoding='utf-8').write(
        f'// 초2 1,2week.xlsx + 보강 데이터로 만든 기본 단어장 ({len(out)}개). tools/build.py 로 다시 만들어요.\nwindow.BASE_WORDS = {js};\n')
    print(len(out), 'words |', sum('img' in w for w in out), 'photos |', sum(not w['emo'] for w in out), 'no emoji |',
          sum('core' in w for w in out), 'core |', sum(any('ex' in m for m in w['m']) for w in out), 'sense ex |',
          sum('ant' in w for w in out), 'ant |', sum('syn' in w for w in out), 'syn |',
          sum('au' in w for w in out), 'word audio |', sum('exAu' in w for w in out), 'sentence audio')
    print('no emoji:', [w['w'] for w in out if not w['emo']])

main(sys.argv[1])
