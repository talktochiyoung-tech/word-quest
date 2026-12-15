// '우리집' 안드로이드 앱 안에서 열렸을 때만 동작해요 (크롬에서는 아무것도 안 해요).
// 앱 안의 웹 화면(WebView)에는 음성 읽기·음성 인식·파일 저장·전체 화면이 없어서, 앱 기능으로 이어 줘요.
// 이 파일은 우리집 앱 폴더의 app-bridge.js가 원본이에요. 고치면 각 웹앱 폴더로 복사해요.
(function(){
  const A = window.AndroidApp; if (!A) return;
  const cbs = {}; let seq = 0;
  window.__appCb = (id, type, data) => { const f = cbs[id]; if (f) f(type, data); };
  const safe = f => { try { f(); } catch(e){ setTimeout(() => { throw e; }); } };

  /* 읽어 주기: speechSynthesis → 태블릿 음성 엔진 */
  const VOICES = [
    { name:'한국어', lang:'ko-KR', voiceURI:'android-ko-KR', default:true, localService:true },
    { name:'English', lang:'en-US', voiceURI:'android-en-US', default:false, localService:true }
  ];
  const speaking = new Set();
  function Utter(text){ this.text = text || ''; this.lang = ''; this.rate = 1; this.pitch = 1; this.volume = 1; this.voice = null; }
  Utter.prototype.addEventListener = function(t, f){ this['on' + t] = f; };
  const fire = (u, t) => safe(() => { const f = u['on' + t]; if (f) f({ type:t, utterance:u, error: t === 'error' ? 'interrupted' : undefined }); });
  const synth = {
    get speaking(){ return speaking.size > 0; }, pending:false, paused:false, onvoiceschanged:null,
    getVoices: () => VOICES.slice(),
    speak(u){
      const id = ++seq; speaking.add(id);
      cbs[id] = t => {
        if (t === 'start') return fire(u, 'start');
        if (!speaking.has(id)) return;
        delete cbs[id]; speaking.delete(id); fire(u, t === 'end' ? 'end' : 'error');
      };
      A.speak(id, String(u.text), (u.voice && u.voice.lang) || u.lang || 'ko-KR', +u.rate || 1, +u.pitch || 1);
    },
    cancel(){ A.stopSpeak(); for (const id of [...speaking]) cbs[id] && cbs[id]('error'); },
    pause(){}, resume(){}, addEventListener(){}, removeEventListener(){}
  };
  try { Object.defineProperty(window, 'speechSynthesis', { value:synth, configurable:true }); } catch(e){}
  window.SpeechSynthesisUtterance = Utter;

  /* 음성 인식: SpeechRecognition → 태블릿 음성 인식 */
  function Rec(){ this.lang = 'en-US'; this.maxAlternatives = 1; this.interimResults = false; this.continuous = false; }
  Rec.prototype.addEventListener = function(t, f){ this['on' + t] = f; };
  Rec.prototype.start = function(){
    const id = ++seq, me = this;
    cbs[id] = (t, d) => safe(() => {
      if (t === 'start'){ me.onstart && me.onstart({}); me.onaudiostart && me.onaudiostart({}); }
      else if (t === 'result'){
        const r = (d || []).map(s => ({ transcript:s, confidence:0.9 })); r.isFinal = true; r.item = i => r[i];
        const list = [r]; list.item = i => list[i];
        me.onresult && me.onresult({ results:list, resultIndex:0 });
      }
      else if (t === 'error') me.onerror && me.onerror({ error:d });
      else if (t === 'end'){ delete cbs[id]; me.onend && me.onend({}); }
    });
    A.listen(id, this.lang || 'en-US', Math.max(1, this.maxAlternatives | 0));
  };
  Rec.prototype.stop = Rec.prototype.abort = function(){ A.stopListen(); };
  window.SpeechRecognition = window.webkitSpeechRecognition = Rec;

  /* 앱은 늘 전체 화면 + 화면 켜짐 */
  const mm = window.matchMedia.bind(window);
  window.matchMedia = q => /display-mode/.test(q)
    ? { matches: /fullscreen/.test(q), media:q, onchange:null, addEventListener(){}, removeEventListener(){}, addListener(){}, removeListener(){} }
    : mm(q);
  Element.prototype.requestFullscreen = function(){ return Promise.resolve(); };
  const lock = () => { const s = { type:'screen', released:false, onrelease:null, release(){ s.released = true; return Promise.resolve(); }, addEventListener(){}, removeEventListener(){} }; return s; };
  try { Object.defineProperty(navigator, 'wakeLock', { value:{ request: () => Promise.resolve(lock()) }, configurable:true }); } catch(e){}

  /* 앱 안에서는 '⛶ 전체 화면' 버튼이 필요 없어서 '🏠 처음 화면' 버튼으로 바꿔요 */
  const isFullBtn = el => el && /⛶|🏠 처음 화면/.test(el.textContent || '');
  const relabel = () => document.querySelectorAll('button').forEach(b => {
    if (/⛶/.test(b.textContent)) b.textContent = '🏠 처음 화면';
  });
  document.addEventListener('click', e => {
    const b = e.target.closest && e.target.closest('button');
    if (!isFullBtn(b)) return;
    e.stopImmediatePropagation(); e.preventDefault();
    A.goHome();
  }, true);
  document.addEventListener('DOMContentLoaded', () => {
    relabel();
    new MutationObserver(relabel).observe(document.body, { childList:true, subtree:true });
  });

  /* 파일 저장(백업 내려받기) → 태블릿 다운로드/우리집 폴더 */
  const click = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function(){
    if (this.download && /^(blob|data):/.test(this.href)){
      const name = this.download;
      fetch(this.href).then(r => r.text()).then(t => A.saveFile(name, t)).catch(() => A.toast('저장하지 못했어요'));
      return;
    }
    return click.call(this);
  };
})();
