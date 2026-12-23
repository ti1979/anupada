#!/usr/bin/env python3
"""The bar on top of every page: home, text search, voice search, and the menu (content: ../../menu.json).

  from site_nav import nav_css, nav_html, nav_js
  html_dir: path from the page to dhammapada/html/ ('' for pages in html, '../../html/' for asr/web)
  page: 'chapter', 'search', 'home', 'voice' or the id of a discourse; ch: number of the current chapter
Voice search opens a small panel. The model (about 355 MB) is loaded when it is first used and then kept by the
browser. The voice is processed in the browser only; it is neither sent nor stored.
"""
import glob, html, json, os
from site_config import VOICE_MODEL_URL
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
e = html.escape

def _menu():
    return json.load(open(os.path.join(ROOT, '..', 'menu.json'), encoding='utf-8'))

def _chapters():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/chapters/dhp_ch*.json'))):
        c = json.load(open(f, encoding='utf-8')); out.append((c['chapter'], c['title_pi'], c['title_ja'], c['title_en']))
    return out

def nav_css():
    return """
:root{--nav-bg:#1e293b;--nav-text:#f8fafc;--nav-accent:#89BDD6;--nav-border:#334155;--nav-sub:#94a3b8}
.sn-head{position:sticky;top:0;z-index:20;display:flex;align-items:center;gap:10px;padding:8px 12px;min-height:56px;
 background:rgba(30,41,59,.86);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);border-bottom:1px solid var(--nav-border);color:var(--nav-text);font-size:15px;line-height:1.4}
.sn-home{color:var(--nav-text);text-decoration:none;white-space:nowrap;letter-spacing:.02em;font-size:1.05rem}
.sn-home .a{color:var(--nav-accent)}
.sn-search{flex:1;display:flex;gap:6px;justify-content:flex-end;min-width:0;margin:0}
.sn-search input{flex:1;min-width:0;max-width:340px;font:inherit;font-size:.92rem;padding:6px 14px;border-radius:999px;border:1px solid var(--nav-border);background:rgba(15,23,42,.6);color:var(--nav-text)}
.sn-search input::placeholder{color:var(--nav-sub)}
.sn-btn{flex-shrink:0;width:40px;height:40px;border:1px solid var(--nav-border);border-radius:50%;background:#2E374A;color:var(--nav-text);display:flex;align-items:center;justify-content:center;
 cursor:pointer;box-shadow:0 2px 6px rgba(0,0,0,.25);transition:all .2s ease;padding:0}
.sn-btn:hover,.sn-btn[aria-expanded=true]{background:var(--nav-border);border-color:var(--nav-accent)}
.sn-btn svg{width:18px;height:18px;stroke:var(--nav-accent);fill:none;stroke-width:2;stroke-linecap:round}
.nav-icon,.nav-icon::before,.nav-icon::after{content:"";display:block;width:18px;height:2px;background:var(--nav-accent);position:relative}
.nav-icon::before{position:absolute;top:-5px;left:0}.nav-icon::after{position:absolute;top:5px;left:0}
.drawer{position:fixed;top:0;right:-320px;width:300px;max-width:80vw;height:100vh;background:var(--nav-bg);color:var(--nav-text);z-index:2000;
 box-shadow:-4px 0 20px rgba(0,0,0,.3);transition:right .3s ease;display:flex;flex-direction:column;font-size:15px;line-height:1.45}
.drawer.open{right:0}
.drawer-header{padding:20px;border-bottom:1px solid var(--nav-border);display:flex;justify-content:space-between;align-items:center}
.drawer-title{font-size:1rem;font-weight:600;letter-spacing:1px;text-transform:uppercase;color:var(--nav-accent)}
.close-btn{background:none;border:none;color:var(--nav-sub);font-size:1.5rem;cursor:pointer;line-height:1;padding:0}.close-btn:hover{color:#fff}
.menu-content{padding:20px;overflow-y:auto;flex:1}
.nav-section{margin-bottom:24px}
.nav-section>summary{font-size:.8rem;text-transform:uppercase;letter-spacing:1px;color:var(--nav-sub);margin-bottom:10px;padding-bottom:4px;border-bottom:1px solid var(--nav-border);
 cursor:pointer;list-style:none;display:flex;align-items:center;justify-content:space-between}
.nav-section>summary::-webkit-details-marker{display:none}
.nav-section>summary::after{content:"\\25BE";font-size:.75rem;color:var(--nav-accent);margin-left:8px;transition:transform .2s ease}
details.nav-section[open]>summary::after{transform:rotate(180deg)}
.nav-section>summary:hover{color:var(--nav-accent)}
.nav-section ul{list-style:none;padding:0;margin:0}.nav-section li{margin-bottom:4px}
.nav-section a,.nav-section .soon,.nav-section button.lnk{display:flex;justify-content:space-between;align-items:baseline;gap:8px;padding:8px 10px;color:#cbd5e1;text-decoration:none;
 font:inherit;font-size:.95rem;border-radius:4px;transition:background .15s,color .15s;background:none;border:0;width:100%;text-align:left;cursor:pointer}
.nav-section a:hover,.nav-section button.lnk:hover{background:rgba(255,255,255,.05);color:var(--nav-accent)}
.sn-lang{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:0 0 20px;font-size:.85rem;color:var(--nav-sub)}
.sn-lang select{font:inherit;font-size:.9rem;color:var(--nav-text);background:#2E374A;border:1px solid var(--nav-border);border-radius:999px;padding:4px 10px}
.nav-section a.cur{color:var(--nav-accent);background:rgba(137,189,214,.08)}
.nav-section .soon{color:#64748b;cursor:default}
.nav-section .soon small,.nav-section a small{font-size:.75rem;color:#64748b}
.nav-section .n{color:var(--nav-sub);min-width:1.6em;display:inline-block}
.nav-sub{padding-left:16px}
#drawer-overlay{position:fixed;top:0;left:0;width:100vw;height:100vh;background:rgba(0,0,0,.5);backdrop-filter:blur(2px);z-index:1999;opacity:0;visibility:hidden;transition:opacity .3s ease,visibility .3s ease}
#drawer-overlay.active{opacity:1;visibility:visible}
.sn-voice{position:fixed;top:62px;right:12px;width:min(440px,94vw);max-height:calc(100vh - 80px);overflow-y:auto;z-index:1500;background:var(--nav-bg);color:var(--nav-text);
 border:1px solid var(--nav-border);border-radius:12px;box-shadow:0 8px 24px rgba(0,0,0,.35);padding:14px 16px;font-size:.9rem;line-height:1.55}
.sn-voice[hidden]{display:none}
.sn-voice h2{font-size:.8rem;text-transform:uppercase;letter-spacing:1px;color:var(--nav-accent);margin:0 0 8px;font-weight:600;display:flex;justify-content:space-between}
.sn-voice select,.sn-voice .sn-rec{font:inherit;font-size:.9rem;color:var(--nav-text);background:#2E374A;border:1px solid var(--nav-border);border-radius:999px;padding:6px 14px;cursor:pointer}
.sn-voice .sn-rec{border-color:var(--nav-accent)}.sn-voice .sn-rec.on{background:#7f1d1d}.sn-voice .sn-rec:disabled{opacity:.45;cursor:default}
.sn-voice .row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:8px 0}
.sn-meter{flex:1;min-width:80px;height:6px;background:#334155;border-radius:3px;overflow:hidden}.sn-meter i{display:block;height:100%;width:0;background:var(--nav-accent)}
.sn-vstat{color:var(--nav-sub);font-size:.82rem}
.sn-vres{margin:6px 0 0;padding-left:1.4em}.sn-vres li{margin:8px 0}
.sn-vres .p{font-size:1.02rem}.sn-vres .k{font-size:.72rem;color:var(--nav-sub);border:1px solid var(--nav-border);border-radius:999px;padding:0 7px;margin-left:6px}
.sn-vres a{color:var(--nav-accent);text-decoration:none;margin-right:8px;font-size:.85rem}.sn-vres a:hover{text-decoration:underline}
.sn-voice .row[hidden]{display:none}
.sn-note{color:var(--nav-sub);font-size:.76rem;margin-top:8px}
@media(max-width:560px){.sn-home .b{display:none}.sn-head{gap:6px;padding:6px 8px}}
"""

MIC = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>'

def ui():
    """Interface text (../../ui.json). English is written into the page and replaced when it opens."""
    return json.load(open(os.path.join(ROOT, '..', 'ui.json'), encoding='utf-8'))

def T(key):  # element with the English text; data-i18n replaces it
    return f'<span data-i18n="{key}">{e(ui()["strings"]["en"][key])}</span>'

def nav_html(html_dir='', page='chapter', ch=None):
    m = _menu(); h = html_dir; U = ui(); en = U['strings']['en']
    langs = {l['code']: l['native'] for l in json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']}
    home = f'{h}index.html'
    cur = lambda x: ' class="cur"' if page == x else ''
    out = [f'<header class="sn-head">'
           f'<a class="sn-home" href="{home}" data-i18n-title="home" title="{e(en["home"])}"><span class="a">{e(m["site"]["name_a"])}</span></a>'
           f'<form class="sn-search" action="{h}search.html" method="get" role="search">'
           f'<input name="q" type="search" data-i18n-ph="search_ph" placeholder="{e(en["search_ph"])}" aria-label="{e(en["search"])}" autocomplete="off"></form>'
           f'<button class="sn-btn" id="sn-mic" type="button" data-i18n-title="voice" title="{e(en["voice"])}" aria-label="{e(en["voice"])}" aria-expanded="false">{MIC}</button>'
           f'<button class="sn-btn" id="menu-toggle" type="button" aria-label="Open Navigation Menu" aria-controls="drawer-menu" aria-expanded="false"><span class="nav-icon"></span></button>'
           f'</header><div id="drawer-overlay"></div>']
    out.append(f'<nav class="drawer" id="drawer-menu" aria-label="Main Navigation" aria-hidden="true"><div class="drawer-header"><span class="drawer-title" data-i18n="menu">{e(en["menu"])}</span>'
               '<button class="close-btn" id="menu-close" type="button" aria-label="Close Navigation Menu">&times;</button></div><div class="menu-content">')
    out.append('<div class="sn-lang"><label for="sn-ui">' + T('lang_label') + '</label><select id="sn-ui">'
               + ''.join(f'<option value="{c}">{e(n)}</option>' for c, n in langs.items()) + '</select></div>')
    out.append(f'<section class="nav-section"><ul><li><a href="{home}"{cur("home")}>{T("home")}</a></li>'
               f'<li><a href="{h}search.html"{cur("search")}>{T("search")}</a></li>'
               f'<li><button class="lnk" type="button" data-sn="voice">{T("voice")}</button></li>'
               f'<li><a href="{h}downloads.html"{cur("downloads")}>{T("downloads")}</a></li></ul></section>')
    for t in m['texts']:
        if t['status'] == 'live' and t['id'] == 'dhammapada':
            lis = ''.join(f'<li><a href="{h}review_ch{n:02d}.html"{" class=cur" if ch == n else ""}><span><span class="n">{n}</span>{e(pi)}</span><small data-ch="{n}">{e(en_t)}</small></a></li>'
                          for n, pi, ja, en_t in _chapters())
            out.append(f'<details class="nav-section"{" open" if page in ("chapter", "home") else ""}><summary>{T("text_dhp")}</summary>'
                       f'<ul>{lis}</ul></details>')
        elif t['status'] == 'live' and t.get('page'):   # a discourse on one page: Pāli name and title (ui.json, <ui>_title)
            out.append(f'<section class="nav-section"><ul><li><a href="{h}{t["page"]}"{cur(t["id"])}><span>{e(t["pi"])}</span>'
                       f'<small data-i18n="{t["ui"]}_title">{e(en[t["ui"] + "_title"])}</small></a></li></ul></section>')
    plan = []
    for t in m['texts']:
        if t['status'] != 'planned': continue
        plan.append(f'<li><span class="soon"><span data-en="{e(t["en"])}" data-ja="{e(t["ja"])}">{e(t["en"])}</span></span></li>')
        for it in t.get('items', []):
            plan.append(f'<li class="nav-sub"><span class="soon"><span data-en="{e(it["en"])}" data-ja="{e(it["ja"])}">{e(it["en"])}</span></span></li>')
    out.append(f'<details class="nav-section" open><summary>{T("planned")}</summary><ul>{"".join(plan)}</ul></details>')
    info = ''.join(f'<li><a href="{h}{i["page"]}"{cur("about") if i["page"] == "about.html" else ""}>{T(i["key"])}</a></li>' if i.get('status') == 'live' and i.get('page')
                   else f'<li><span class="soon">{T(i.get("key", "about"))}</span></li>' for i in m['info'])   # "info" in menu.json; a link if live
    out.append(f'<details class="nav-section"{" open" if page == "about" else ""}><summary>{T("site_info")}</summary><ul>{info}</ul></details>')
    out.append('</div></nav>')
    acc = (('ja', '日本語'), ('en', 'English'), ('th', 'ไทย'), ('vi', 'Tiếng Việt'), ('si', 'සිංහල'), ('my', 'မြန်မာ'), ('lo', 'ລາວ'), ('sw', 'Kiswahili'), ('fr', 'Français'))
    out.append('<div class="sn-voice" id="sn-voice" hidden role="dialog" aria-label="Voice search">'
               f'<h2>{T("voice")}<button class="close-btn" id="sn-vclose" type="button" aria-label="Close">&times;</button></h2>'
               f'<div class="row"><label for="sn-say" class="sn-vstat">{T("v_say")}</label><select id="sn-say"><option value="pi">Pāli</option>'
               + ''.join(f'<option value="{l["code"]}">{e(l["native"])}</option>' for l in json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']
                         if os.path.exists(os.path.join(ROOT, 'asr/web/data/lang', l['code'] + '.json'))) + '</select></div>'
               f'<div class="row" id="sn-accrow"><label for="sn-acc" class="sn-vstat">{T("v_style")}</label><select id="sn-acc">'
               + ''.join(f'<option value="{c}">{e(n)}</option>' for c, n in acc) + f'<option value="all" data-i18n="v_unsure">{e(en["v_unsure"])}</option></select></div>'
               f'<div class="row"><button class="sn-rec" id="sn-rec" type="button" disabled data-i18n="v_speak">{e(en["v_speak"])}</button><div class="sn-meter"><i id="sn-lvl"></i></div><span class="sn-vstat" id="sn-secs"></span></div>'
               f'<div class="sn-vstat" id="sn-vstat" data-i18n="v_start">{e(en["v_start"])}</div><ol class="sn-vres" id="sn-vres"></ol>'
               f'<div class="sn-note">{T("v_note")}</div></div>')
    return ''.join(out)

def nav_js(html_dir='', asr_dir=None):
    """asr_dir: path from the page to dhammapada/asr/web/ (default: html_dir + '../asr/web/')"""
    a = asr_dir if asr_dir is not None else html_dir + '../asr/web/'
    U = ui()
    return ('<script>(function(){var H=' + json.dumps(html_dir) + ',A=' + json.dumps(a) + ',VM=' + json.dumps(VOICE_MODEL_URL) + ',UI=' + json.dumps(U['strings'], ensure_ascii=False, separators=(',', ':'))
            + ',CHT=' + json.dumps(U['chapters'], ensure_ascii=False, separators=(',', ':'))
            + ',EX=' + json.dumps(next(x for x in U['search_examples']['items'] if x['q'] == 'kodha'), ensure_ascii=False, separators=(',', ':')) + ';' + r'''
var $=function(id){return document.getElementById(id);};
/* ---- display language (ui.json): chosen in the menu, else the browser's language, else English ---- */
var L='en';try{L=localStorage.getItem('gatha-ui')||'';}catch(e){}
if(!UI[L]){var nl=(navigator.language||'en').slice(0,2);L=UI[nl]?nl:'en';}
function T(k){return (UI[L]&&UI[L][k])||UI.en[k]||k;}
function applyUI(l){L=UI[l]?l:'en';document.documentElement.lang=L;
  document.querySelectorAll('[data-i18n]').forEach(function(el){el.textContent=T(el.dataset.i18n);});
  document.querySelectorAll('[data-i18n-ph]').forEach(function(el){el.placeholder=T(el.dataset.i18nPh);el.setAttribute('aria-label',T(el.dataset.i18nPh));});
  document.querySelectorAll('[data-i18n-title]').forEach(function(el){el.title=T(el.dataset.i18nTitle);el.setAttribute('aria-label',T(el.dataset.i18nTitle));});
  document.querySelectorAll('[data-ch]').forEach(function(el){var c=CHT[L]||CHT.en;el.textContent=c[+el.dataset.ch-1];});
  document.querySelectorAll('[data-en]').forEach(function(el){el.textContent=(L==='ja'&&el.dataset.ja)?el.dataset.ja:el.dataset.en;});
  document.querySelectorAll('[data-chn]').forEach(function(el){el.textContent=T('chapter_n').replace('{n}',el.dataset.chn);});
  $('sn-ui').value=L;document.dispatchEvent(new CustomEvent('gatha-ui',{detail:L}));}
window.gathaT=T;
$('sn-ui').addEventListener('change',function(){try{localStorage.setItem('gatha-ui',this.value);}catch(e){}applyUI(this.value);});
/* ---- menu ---- */
var tg=$('menu-toggle'),dr=$('drawer-menu'),ov=$('drawer-overlay');
function openD(){dr.classList.add('open');ov.classList.add('active');dr.setAttribute('aria-hidden','false');tg.setAttribute('aria-expanded','true');}
function closeD(){dr.classList.remove('open');ov.classList.remove('active');dr.setAttribute('aria-hidden','true');tg.setAttribute('aria-expanded','false');}
tg.addEventListener('click',openD);$('menu-close').addEventListener('click',closeD);ov.addEventListener('click',closeD);
document.addEventListener('keydown',function(ev){if(ev.key==='Escape'){closeD();vclose();}});
/* ---- text search: on the search page, search in place ---- */
var sf=document.querySelector('.sn-search'),si=sf.querySelector('input'),pq=document.getElementById('q');
try{var q0=new URLSearchParams(location.search).get('q');if(q0&&!pq)si.value=q0;}catch(e){}
if(pq){sf.addEventListener('submit',function(ev){ev.preventDefault();pq.value=si.value;pq.dispatchEvent(new Event('input',{bubbles:true}));pq.focus();});}
/* ---- voice search panel ---- */
var vp=$('sn-voice'),mic=$('sn-mic'),loaded=null,session=null,data=null;
function vstat(t){$('sn-vstat').textContent=t;}
function vopen(){vp.hidden=false;mic.setAttribute('aria-expanded','true');closeD();if(!loaded)loaded=init();}
function vclose(){if(rec)rec.stop(true);vp.hidden=true;mic.setAttribute('aria-expanded','false');}
applyUI(L);
mic.addEventListener('click',function(){if(vp.hidden)vopen();else vclose();});$('sn-vclose').addEventListener('click',vclose);
document.querySelectorAll('[data-sn=voice]').forEach(function(b){b.addEventListener('click',vopen);});
try{var sv=localStorage.getItem('vs-acc'),nl=(navigator.language||'').slice(0,2);$('sn-acc').value=sv||(['ja','en','th','vi','si','my','lo','sw','fr'].indexOf(nl)>=0?nl:'ja');}catch(e){}
$('sn-acc').addEventListener('change',function(){try{localStorage.setItem('vs-acc',this.value);}catch(e){}});
/* language spoken: Pāli, or a language of the site (data/lang/<code>.json, loaded when chosen) */
var LD={};
function say(){return $('sn-say').value;}
function ready(){vstat(say()==='pi'?T('v_ready'):T('v_ready_l').replace('{x}',EX[say()]||''));$('sn-rec').disabled=false;}
async function langData(l){if(!LD[l])LD[l]=fetch(A+'data/lang/'+l+'.json').then(function(r){if(!r.ok)throw new Error(l+'.json: '+r.status);return r.json();});
  try{return await LD[l];}catch(e){delete LD[l];throw e;}}
async function setSay(){$('sn-accrow').hidden=say()!=='pi';if(!session)return;$('sn-rec').disabled=true;
  try{if(say()!=='pi'){vstat('…');await langData(say());}ready();}catch(e){vstat(T('n_prep_err').replace('{e}',e.message));}}
try{var s0=localStorage.getItem('vs-say');if(s0&&$('sn-say').querySelector('option[value="'+s0+'"]'))$('sn-say').value=s0;}catch(e){}
$('sn-accrow').hidden=say()!=='pi';
$('sn-say').addEventListener('change',function(){try{localStorage.setItem('vs-say',this.value);}catch(e){}$('sn-vres').innerHTML='';setSay();});
function script(src){return new Promise(function(ok,ng){var s=document.createElement('script');s.src=src;s.onload=ok;s.onerror=function(){ng(new Error('cannot load '+src));};document.head.appendChild(s);});}
var MODEL=((/^(localhost|127\.0\.0\.1)$/.test(location.hostname)||location.protocol==='file:')?A+'model/phoneme_int8.onnx':VM),CACHE='pali-voice-search-v1';
async function model(){
  var url=new URL(MODEL,location.href).href,cache=null;
  try{cache=await caches.open(CACHE);var hit=await cache.match(url);if(hit){vstat(T('n_model_cache'));return await hit.arrayBuffer();}}catch(e){cache=null;}
  var r=await fetch(url);if(!r.ok)throw new Error(T('n_model_404'));
  var tot=+r.headers.get('content-length')||0,got=0,parts=[],rd=r.body.getReader();
  for(;;){var x=await rd.read();if(x.done)break;parts.push(x.value);got+=x.value.length;
    vstat(T('n_model_dl').replace('{n}',(got/1e6).toFixed(0)+(tot?' / '+(tot/1e6).toFixed(0):'')));}
  var buf=new Uint8Array(got),o=0;parts.forEach(function(p){buf.set(p,o);o+=p.length;});
  if(cache){try{await cache.put(url,new Response(buf));}catch(e){}}
  return buf.buffer;}
async function init(){
  if(location.protocol==='file:'){vstat(T('n_vs_file'));return;}
  try{vstat('…');
    if(!window.ort)await script(A+'vendor/ort/ort.wasm.min.js');
    if(!window.VS)await script(A+'vs_score.js');
    ort.env.wasm.wasmPaths=new URL(A+'vendor/ort/',location.href).href;
    ort.env.wasm.numThreads=self.crossOriginIsolated?Math.min(4,navigator.hardwareConcurrency||1):1;
    var dr2=fetch(A+'data/vs_data.json').then(function(r){return r.json();});
    var buf=await model();vstat(T('n_model_prep'));
    session=await ort.InferenceSession.create(buf,{executionProviders:['wasm'],graphOptimizationLevel:'all'});
    data=await dr2;VS.prepare(data,2);
    await setSay();
  }catch(e){vstat(T('n_prep_err').replace('{e}',e.message));loaded=null;}}
async function to16k(x,rate){if(rate===16000)return x;var off=new OfflineAudioContext(1,Math.ceil(x.length*16000/rate),16000),b=off.createBuffer(1,x.length,rate);
  b.copyToChannel(x,0);var s=off.createBufferSource();s.buffer=b;s.connect(off.destination);s.start();return (await off.startRendering()).getChannelData(0);}
var KIND={line:'line',ng1:'word',ng2:'2 words',ng3:'3 words',term:'term',title:'title'};
function chOf(n){var c=data.chapters.find(function(x){return n>=x[1]&&n<=x[2];});return c?c[0]:1;}
function link(ref,cand){var el=document.createElement('a');
  if(ref.indexOf('dhp')===0){var n=+ref.slice(3);el.href=H+'review_ch'+String(chOf(n)).padStart(2,'0')+'.html#'+ref;el.textContent='v.'+n;}
  else if(/^ch\d\d$/.test(ref)){el.href=H+'review_'+ref+'.html';el.textContent=T('chapter_n').replace('{n}',+ref.slice(2));}
  else if(ref==='home'){el.href=H+'index.html';el.textContent=T('text_dhp');}
  else if(/^dc\d+$/.test(ref)){el.href=H+'dhammacakka.html#'+ref;el.textContent='SN 56.11 · '+T('su_sec_n').replace('{n}',ref.slice(2));}   /* section of the Dhammacakkappavattana Sutta */
  else if(ref==='dc'){el.href=H+'dhammacakka.html';el.textContent='Dhammacakkappavattana Sutta';}
  else{el.href=H+'search.html?q='+encodeURIComponent(cand.pali);el.textContent='→ '+cand.pali;}
  return el;}
function refsOf(r){var seen={},out=[];[r.cand].concat(r.also||[]).forEach(function(c){(c.refs.length?c.refs:[c.id]).forEach(function(x){
  var k=x.indexOf('term.')===0?'term':x;if(!seen[k]){seen[k]=1;out.push([x,c]);}});});
  out.sort(function(a,b){var o=function(x){return /^ch|^home|^dc$/.test(x[0])?0:x[0].indexOf('term.')===0?1:2;};return o(a)-o(b);});return out;}
function kinds(r){var seen={},o=[];[r.cand].concat(r.also||[]).forEach(function(c){var k=KIND[c.kind]||c.kind;if(!seen[k]){seen[k]=1;o.push(k);}});return o.join(' · ');}
/* results in the reader's own language: the words found, the Pāli word, the places, and the first Pāli line */
var firstLine=null;
function paliLine(ref){if(!firstLine){firstLine={};data.cands.forEach(function(c){var m=/^(dhp\d+)\.1$/.exec(c.id);if(m)firstLine[m[1]]=c.pali;});}return firstLine[ref]||'';}
function showLang(res,t0,t1){var ol=$('sn-vres');ol.innerHTML='';
  res.forEach(function(r){var li=document.createElement('li'),p=document.createElement('span'),rf=document.createElement('div'),pl=paliLine(r.refs[0]);
    p.className='p';p.lang=say();p.textContent=r.text;li.appendChild(p);
    if(r.pali){var k=document.createElement('span');k.className='k';k.lang='pi';k.textContent=r.pali.split(' ').slice(0,3).join(', ');li.appendChild(k);}
    r.refs.slice(0,10).forEach(function(x){rf.appendChild(link(x,{pali:''}));});
    if(r.places>10)rf.appendChild(document.createTextNode('+'+(r.places-10)));
    li.appendChild(rf);
    if(pl&&r.places<4){var q=document.createElement('div');q.className='sn-vstat';q.lang='pi';q.textContent=pl;li.appendChild(q);}
    ol.appendChild(li);});
  vstat(T('v_top')+' · '+((t1-t0)/1000).toFixed(1)+' s + '+((performance.now()-t1)/1000).toFixed(1)+' s');}
async function run(audio){
  if(audio.length<16000*0.3){vstat(T('n_short'));return;}
  vstat(T('v_search'));await new Promise(function(r){setTimeout(r,20);});
  var t0=performance.now(),out=await session.run({audio:new ort.Tensor('float32',audio,[1,audio.length])}),lp=out.logp,t1=performance.now();
  if(say()!=='pi'){showLang(VS.searchLang(await langData(say()),lp.data,lp.dims[0],{top:5}),t0,t1);return;}
  var acc=$('sn-acc').value,res=VS.search(data,lp.data,lp.dims[0],{level:2,accents:acc==='all'?data.accents.slice():[acc],top:5}),t2=performance.now();
  var ol=$('sn-vres');ol.innerHTML='';
  res.forEach(function(r){var li=document.createElement('li'),p=document.createElement('span'),k=document.createElement('span'),rf=document.createElement('div');
    p.className='p';p.textContent=r.cand.pali;k.className='k';k.textContent=kinds(r);
    var refs=refsOf(r);refs.slice(0,10).forEach(function(x){rf.appendChild(link(x[0],x[1]));});
    if(refs.length>10)rf.appendChild(document.createTextNode('+'+(refs.length-10)));
    li.appendChild(p);li.appendChild(k);li.appendChild(rf);ol.appendChild(li);});
  vstat(T('v_top')+' · '+((t1-t0)/1000).toFixed(1)+' s + '+((t2-t1)/1000).toFixed(1)+' s');}
var rec=null;
$('sn-rec').addEventListener('click',async function(){
  if(rec){rec.stop();return;}
  try{var stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:false,noiseSuppression:false,autoGainControl:true,channelCount:1}});
    var ctx=new AudioContext(),src=ctx.createMediaStreamSource(stream),proc=ctx.createScriptProcessor(4096,1,1),chunks=[],n=0,t0=Date.now(),btn=$('sn-rec');
    proc.onaudioprocess=function(ev){var x=new Float32Array(ev.inputBuffer.getChannelData(0));chunks.push(x);n+=x.length;var m=0;for(var i=0;i<x.length;i++)m=Math.max(m,Math.abs(x[i]));
      $('sn-lvl').style.width=Math.min(100,m*140)+'%';$('sn-secs').textContent=((Date.now()-t0)/1000).toFixed(1)+' s';if(rec&&Date.now()-t0>10000)rec.stop();};
    src.connect(proc);proc.connect(ctx.destination);btn.classList.add('on');btn.textContent=T('v_stop');vstat(T('v_listen'));
    rec={stop:async function(cancel){rec=null;proc.disconnect();src.disconnect();stream.getTracks().forEach(function(t){t.stop();});
      btn.classList.remove('on');btn.textContent=T('v_speak');$('sn-lvl').style.width='0';$('sn-secs').textContent='';
      var all=new Float32Array(n),o=0;chunks.forEach(function(c){all.set(c,o);o+=c.length;});var rate=ctx.sampleRate;await ctx.close();
      if(!cancel)run(await to16k(all,rate));}};
  }catch(e){vstat(T('n_mic_err').replace('{e}',e.message));}});
})();</script>''')
