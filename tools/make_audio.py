# -*- coding: utf-8 -*-
"""단어·예문·칭찬을 고품질 뉴럴 음성(mp3)으로 미리 녹음해요. (edge-tts 필요: pip install edge-tts)
사용: python tools/make_audio.py [목소리]      기본 목소리: en-US-JennyNeural
      python tools/make_audio.py samples        목소리 비교용 tools/voices/ 만들기
"""
import asyncio, hashlib, json, os, re, sys
import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AU = os.path.join(ROOT, 'audio')
PRAISE = {'great': 'Great job!', 'excellent': 'Excellent!', 'awesome': 'Awesome!', 'perfect': 'Perfect!', 'good': 'Good job!',
          'tryagain': "That's okay. Let's try again!", 'welldone': 'Well done! You finished!'}

def sid(text): return hashlib.md5(text.encode('utf-8')).hexdigest()[:10]

def load_words():
    t = open(os.path.join(ROOT, 'words.js'), encoding='utf-8').read()
    return json.loads(t[t.index('['):t.rindex(']') + 1])

async def speak(text, path, voice, rate):
    if os.path.exists(path) and os.path.getsize(path) > 500: return
    for t in range(4):
        try:
            await edge_tts.Communicate(text, voice, rate=rate).save(path); return
        except Exception as e:
            print('retry', text, e); await asyncio.sleep(3 * (t + 1))
    print('FAIL', text)

async def run(jobs, n=6):
    sem = asyncio.Semaphore(n)
    async def one(j):
        async with sem: await speak(*j)
    await asyncio.gather(*(one(j) for j in jobs))

def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else 'en-US-JennyNeural'
    if arg == 'samples':
        out = os.path.join(ROOT, 'tools', 'voices'); os.makedirs(out, exist_ok=True)
        vs = ['en-US-JennyNeural', 'en-US-AriaNeural', 'en-US-AnaNeural', 'en-US-AvaNeural', 'en-US-GuyNeural', 'en-US-AndrewNeural']
        jobs = [(t, os.path.join(out, f'{v}_{k}.mp3'), v, '-10%') for v in vs for k, t in (('w', 'speak'), ('s', 'He stopped and looked back.'))]
        asyncio.run(run(jobs))
        open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write('<meta charset=utf-8><h2>목소리 비교</h2>' + ''.join(
            f'<p><b>{v}</b> <button onclick="new Audio(\'{v}_w.mp3\').play()">단어</button> <button onclick="new Audio(\'{v}_s.mp3\').play()">문장</button></p>' for v in vs))
        return
    voice = arg
    for d in ('w', 's', 'p'): os.makedirs(os.path.join(AU, d), exist_ok=True)
    words = load_words(); jobs = []
    for w in words:
        k = w['w'].lower()
        jobs.append((w['w'], os.path.join(AU, 'w', re.sub(r'[^a-z]', '_', k) + '.mp3'), voice, '-10%'))
        for t in {w['ex']} | {m['ex'] for m in w['m'] if m.get('ex')}:
            jobs.append((t, os.path.join(AU, 's', sid(t) + '.mp3'), voice, '-15%'))
    for k, t in PRAISE.items():
        jobs.append((t, os.path.join(AU, 'p', k + '.mp3'), 'en-US-AnaNeural', '+0%'))
    print(len(jobs), 'clips', flush=True)
    asyncio.run(run(jobs))
    open(os.path.join(AU, 'voice.txt'), 'w').write(voice)
    print('done')

main()
