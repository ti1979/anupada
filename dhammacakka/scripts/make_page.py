#!/usr/bin/env python3
"""Build the page ../dhammapada/html/dhammacakka.html from data/dhammacakka.json.

- Look, top bar and menu are shared with the Dhammapada pages (../dhammapada/scripts/page_style.py, site_nav.py).
- All labels come from ../ui.json (keys starting with dc_ and su_).
- Without a translation in the chosen language, the page says so and shows English.
- Written-out parts (added: true) are shown in a lighter colour; "printed text" shows VRI's "…pe…".
- Audio follows audio_manifest/<lang>_dc_manifest.json. Rebuild this page after making new audio.
- Abbreviations are explained at the bottom (../abbreviations.json).
"""
import csv, glob, hashlib, html, json, os, re, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
TOP = os.path.normpath(os.path.join(ROOT, '..'))
sys.path.insert(1, os.path.join(TOP, 'dhammapada', 'scripts'))
from site_nav import nav_css, nav_html, nav_js, ui
from page_style import CSS
from site_config import FILES_BASE
e = html.escape
OUT = os.path.join(TOP, 'dhammapada', 'html', 'dhammacakka.html')

d = json.load(open(os.path.join(ROOT, 'data', 'dhammacakka.json'), encoding='utf-8'))
LANGS = json.load(open(os.path.join(TOP, 'languages.json'), encoding='utf-8'))['languages']
AB = json.load(open(os.path.join(TOP, 'abbreviations.json'), encoding='utf-8'))['items']
U = ui(); EN = U['strings']['en']
CODES = [l['code'] for l in LANGS]

def S(key, **kw):
    """An element holding the English text of ui.json; the script on the page swaps the language and fills {n} and {d}."""
    t = EN[key]
    for k, v in kw.items(): t = t.replace('{' + k + '}', str(v))
    if kw:
        return f'<span data-fmt="{key}"' + ''.join(f' data-{k}="{e(str(v))}"' for k, v in kw.items()) + f'>{e(t)}</span>'
    return f'<span data-i18n="{key}">{e(t)}</span>'

# ---- audio files per language and section, with version numbers from the log ----
PARTS = {}
for f in sorted(glob.glob(os.path.join(ROOT, 'audio_manifest', '*_dc_manifest.json'))):
    lang = os.path.basename(f).split('_dc_')[0]
    for it in json.load(open(f, encoding='utf-8')):
        PARTS.setdefault(lang, {}).setdefault(it['id'], []).append(it['r2_key'])
AV, log = {}, os.path.join(ROOT, 'audio_log.csv')
if os.path.exists(log):
    last = {}
    for row in csv.reader(open(log, encoding='utf-8')):
        if len(row) >= 3: last[row[1]] = row[0] + '|' + row[2]
    keys = {k for p in PARTS.values() for ks in p.values() for k in ks}
    AV = {k: hashlib.sha1(v.encode('utf-8')).hexdigest()[:6] for k, v in last.items() if k in keys}
# pronunciation of the glossed words, shared with the Dhammapada
WK = {g['audio'] for s in d['sections'] for g in s['gloss'] if g.get('audio')}
WK |= {k.replace('dhammapada/words/', f'dhammapada/words/{v}/') for k in list(WK) for v in ('m', 'f')}   # the same words in the male and female voice
wlog = os.path.join(TOP, 'dhammapada', 'audio_log.csv')
if os.path.exists(wlog):
    wlast = {}
    for row in csv.reader(open(wlog, encoding='utf-8')):
        if len(row) >= 3: wlast[row[1]] = row[0] + '|' + row[2]
    AV.update({k: hashlib.sha1(v.encode('utf-8')).hexdigest()[:6] for k, v in wlast.items() if k in WK})

EXTRA = """
.pali .add{color:var(--sub);opacity:.72}
.printed{font-size:1.05rem;color:var(--sub);margin:.3em 0}mark.pe{background:none;color:var(--gold2);font-weight:600}
.trg{display:none}.trg.on{display:table-cell}.trnote{display:none}.trnote.on{display:block}
body.lang-en .row.en-modern,.v:has(.tr.on.miss) .row.en-modern{display:none}
html:lang(en) .noten{display:none}html:lang(en) .noenja,html:lang(ja) .noenja{display:none}
.vars{margin:.3em 0;padding-left:1.2em;font-size:.86rem}.vars li{margin:.15em 0}.vars .ed{color:var(--sub)}
.tag{font-size:.68rem;border:1px solid var(--gold);color:var(--gold);border-radius:999px;padding:0 .5em;margin-left:.4em}
.leadlink{font-size:.85rem}.leadlink a,.abbr a{color:var(--gold2)}
.abbr h2{color:var(--gold);font-weight:500;font-size:1.15rem;margin:.1em 0 .4em}
.abbr dt{color:var(--gold2);margin-top:.7em}.abbr dd{margin:.1em 0 0 1em;font-size:.92rem}
#player label{display:flex;gap:6px;align-items:center}
"""

def reading_html(s):
    return ''.join(f'<span class="add">{e(x["t"])}</span>' if x.get('added') else e(x['t']) for x in s['reading'])

def section_html(s):
    sid, num = s['id'], int(s['num'])
    st = s['tr_status']
    tt = e(json.dumps({k[6:]: v for k, v in s.items() if k.startswith('title_')}, ensure_ascii=False))   # section title in each language
    h = [f'<section class="group"><div class="v" id="{sid}" data-num="{num}">'
         f'<div class="vid">{S("su_sec_n", n=num)}<span class="story stitle" data-t="{tt}">{e(s["title_en"])}</span>'
         f'<span class="vtools"><button class="vplay" type="button" data-i18n-title="su_play_this" title="{e(EN["su_play_this"])}">▶\ufe0e</button></span></div>',
         f'<div class="pali" lang="pi">{reading_html(s)}</div>']
    # translation in the chosen language (for "en" the Modern version is shown here)
    for c in CODES:
        t = s['tr'].get(c)
        name = next(l['native'] for l in LANGS if l['code'] == c)
        if t:
            body = e(t) + f'<span class="st">{e(st.get(c, ""))}</span>'
        else:
            body = f'<span class="todo">{S("su_not_tr")}</span><br>{e(s["tr"].get("en", ""))}'
        h.append(f'<div class="row tr{"" if t else " miss"}" data-lang="{c}" lang="{c if t else "en"}"><span class="lab">{e(name)}</span>{body}</div>')
    if s['tr'].get('en'):
        h.append(f'<div class="row en-modern" lang="en"><span class="lab">Modern</span>{e(s["tr"]["en"])}<span class="st">{e(st["en"])}</span></div>')
    if s.get('en_literal'):
        h.append(f'<div class="row en-literal" lang="en"><span class="lab">Literal</span>{e(s["en_literal"])}</div>')
    # gloss: Pāli, English, chosen language, grammar
    if s['gloss']:
        others = [c for c in CODES if c != 'en']   # the other languages, shown only when chosen
        rows = ''.join(f'<tr><td class="sp"><button class="say" type="button" data-src="{e(g.get("audio", ""))}" data-i18n-title="tw_listen" title="{e(EN["tw_listen"])}">🔈</button></td>'
                       f'<td class="pi{" t" if g.get("term") else ""}" lang="pi">{e(g["pi"])}</td><td lang="en">{e(g.get("en", ""))}</td>'
                       + ''.join(f'<td class="trg" data-lang="{c}" lang="{c}">{e(g.get(c, ""))}</td>' for c in others if any(x.get(c) for x in s['gloss']))
                       + f'<td class="gr" lang="en">{e(g.get("grammar", ""))}</td></tr>' for g in s['gloss'])
        h.append(f'<details><summary>{S("su_gloss")} ({len(s["gloss"])})</summary><table>{rows}</table></details>')
    # variant readings and notes
    items = []
    for v in s['variants']:
        thai = f'<span class="tag">{S("su_var_thai")}</span>' if v.get('thai') else ''
        items.append(f'<li><span lang="pi">{e(v["after_word"])} → <b>{e(v["reading"])}</b></span> <span class="ed" lang="en">({e(", ".join(v["editions_en"]))})</span>{thai}</li>')
    vars_html = f'<div class="meta">{S("su_var")}</div><ul class="vars">{"".join(items)}</ul>' if items else ''
    notes = []
    for n in s['notes']:
        if n.get('lang', 'en') != 'en':   # notes for readers of one language: shown only with that translation
            lab = S('su_plain') if n['type'] == 'plain' else e(n['type'])
            notes.append(f'<div class="note trnote" data-lang="{e(n["lang"])}" lang="{e(n["lang"])}"><b>{lab}</b> — {e(n["text"])}</div>')
            continue
        if n['type'] == 'expansion': continue
        tag = f'<span class="tag">{S("su_issue")}</span>' if n['type'] == 'source_issue' else ''
        basis = f' <i>[{e(n["basis"])}]</i>' if n.get('basis') else ''
        notes.append(f'<div class="note" lang="en"><b>{e(n["type"])}</b> — {e(n["text"])}{basis}{tag}</div>')
    if vars_html or notes:
        h.append(f'<details><summary>{S("su_notes")}</summary>{vars_html}{"".join(notes)}'
                 + (f'<div class="meta noten">{S("su_notes_en")}</div>' if notes else '') + '</details>')
    # the printed text, for sections with "…pe…" or written-out parts
    if '…pe…' in s['source_pi'] or any(x.get('added') for x in s['reading']):
        src = e(s['source_pi']).replace('…pe…', '<mark class="pe">…pe…</mark>')
        h.append(f'<details><summary>{S("su_printed")}</summary><div class="pali printed" lang="pi">{src}</div>'
                 f'<div class="meta">{S("su_printed_note")}</div></details>')
    h.append('</div></section>')
    return ''.join(h)

THEMES = [('dawn', 'Dawn mist'), ('morning', 'Clear morning'), ('sunset', 'Sunset'), ('twilight', 'Twilight'),
          ('forest', 'Forest'), ('night', 'Night'), ('shijima-rain', 'Shijima-rain')]
opts = lambda pairs: ''.join(f'<option value="{k}">{v}</option>' for k, v in pairs)
optsi = lambda pairs: ''.join(f'<option value="{k}" data-i18n="{key}">{e(EN[key])}</option>' for k, key in pairs)

out = [f'<!DOCTYPE html><html lang="en" data-theme="dawn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
       f'<title>Dhammacakkappavattana Sutta — {e(EN["dc_title"])} · Anupada</title>'
       f'<meta name="description" content="{e(EN["dc_lead"])}">'
       f'<style>{CSS}{nav_css()}{EXTRA}</style></head><body class="show-modern">' + nav_html('', 'dhammacakka') + '<main>']
out.append(f'<div class="kicker">{e(d["ref"])} · {S("su_sections", n=len(d["sections"]))}</div>')
out.append(f'<h1 lang="pi">Dhammacakkappavattana Sutta<small>{S("dc_title")}</small></h1>')
out.append(f'<div class="intro">{S("dc_lead")} <span class="leadlink">— <a href="#abbr">{S("su_abbr")}</a></span></div>')
out.append('<div class="bar">'
           f'<label>{S("su_tr")} <select id="lang">' + opts([(l['code'], e(l['native'])) for l in LANGS]) + '</select></label>'
           '<span class="ens" role="group" aria-label="English versions">English:'
           f'<label class="chip" data-i18n-title="su_en_modern" title="{e(EN["su_en_modern"])}"><input type="checkbox" id="en_modern"> Modern</label>'
           f'<label class="chip" data-i18n-title="su_en_literal" title="{e(EN["su_en_literal"])}"><input type="checkbox" id="en_literal"> Literal</label></span>'
           f'<label>{S("su_theme")} <select id="theme">' + opts(THEMES) + '</select></label></div>')
for s in d['sections']:
    out.append(section_html(s))

dl = ''.join(f'<dt>{e(a["term"])}</dt><dd data-en="{e(a["en"])}" data-ja="{e(a.get("ja", ""))}">{e(a["en"])}</dd>' for a in AB)
out.append(f'<section class="group abbr" id="abbr"><h2>{S("su_abbr")}</h2><p class="meta noenja">{S("su_abbr_en")}</p><dl>{dl}</dl></section>')
out.append(f'<p class="meta">{S("su_src", d=d["meta"].get("source_commit", "")[:7])} {S("su_license")} {S("draft_note")}</p></main>')

out.append('<div id="player">'
           f'<label>{S("su_audio")} <select id="amode">' + optsi([('pi', 'su_a_pi'), ('tr', 'su_a_tr'), ('alt', 'su_a_alt')]) + '</select></label>'
           '<select id="scope">' + optsi([('from', 'su_sc_from'), ('sec', 'su_sc_sec'), ('all', 'su_sc_all')]) + '</select>'
           f'<button id="prev" type="button" data-i18n-title="su_prev" title="{e(EN["su_prev"])}">◀\ufe0e</button>'
           f'<button id="play" type="button">▶\ufe0e <span id="playlab" data-i18n="su_play">{e(EN["su_play"])}</span></button>'
           f'<button id="next" type="button" data-i18n-title="su_next" title="{e(EN["su_next"])}">▶\ufe0e▶\ufe0e</button>'
           f'<select id="pvoice" data-i18n-title="su_pvoice" title="{e(EN["su_pvoice"])}">' + optsi([('m', 'su_voice_m'), ('f', 'su_voice_f')]) + '</select>'
           f'<select id="rate" data-i18n-title="su_speed" title="{e(EN["su_speed"])}"><option value="0.8">0.8×</option><option value="1" selected>1×</option><option value="1.2">1.2×</option></select>'
           f'<span id="pstat">{S("su_st_choose")}</span></div>')

out.append('<script>const R2=' + json.dumps(FILES_BASE + '/') + ',PARTS=' + json.dumps(PARTS, separators=(',', ':'))
           + ',AV=' + json.dumps(AV, separators=(',', ':')) + ';</script>')
out.append(r'''<script>
(function(){
  function get(k,d){try{return localStorage.getItem('gatha-'+k)||d;}catch(e){return d;}}
  function put(k,v){try{localStorage.setItem('gatha-'+k,v);}catch(e){}}
  function T(k){return window.gathaT?window.gathaT(k):k;}
  var $=function(id){return document.getElementById(id);};
  /* ---- words with {n} {d}; done on every change of the display language (site_nav sends "gatha-ui") ---- */
  function fmt(){document.querySelectorAll('[data-fmt]').forEach(function(el){
    el.textContent=T(el.dataset.fmt).replace('{n}',el.dataset.n||'').replace('{d}',el.dataset.d||'');});}
  /* ---- translation language: follows the display language; can be changed here for this visit ---- */
  function applyLang(code){
    document.querySelectorAll('.trnote').forEach(function(el){el.classList.toggle('on',el.dataset.lang===code);});
    document.querySelectorAll('.stitle').forEach(function(el){var t={};try{t=JSON.parse(el.dataset.t);}catch(e){}el.textContent=t[code]||t.en||el.textContent;});
    document.querySelectorAll('.tr,.trg').forEach(function(el){el.classList.toggle('on',el.dataset.lang===code);});
    document.body.classList.toggle('lang-en',code==='en');}
  $('lang').addEventListener('change',function(){applyLang(this.value);rebuild();});
  document.addEventListener('gatha-ui',function(ev){var l=ev.detail;
    if($('lang').querySelector('option[value="'+l+'"]'))$('lang').value=l;applyLang($('lang').value);fmt();
    if(!playing)$('pstat').textContent=T('su_st_choose');$('playlab').textContent=T(playing?'su_pause':'su_play');});
  applyLang($('lang').value);
  /* ---- English versions and colours (shared with the Dhammapada pages) ---- */
  [['modern',1],['literal',0]].forEach(function(p){
    var box=$('en_'+p[0]),on=get('en_'+p[0],p[1]?'1':'0')==='1';box.checked=on;document.body.classList.toggle('show-'+p[0],on);
    box.addEventListener('change',function(){document.body.classList.toggle('show-'+p[0],box.checked);put('en_'+p[0],box.checked?'1':'0');});});
  function setup(id,def,fn){var s=$(id),v=get(id,def);if(s.querySelector('option[value="'+v+'"]'))s.value=v;fn(s.value);
    s.addEventListener('change',function(){fn(s.value);put(id,s.value);});}
  setup('theme','dawn',function(v){document.documentElement.dataset.theme=v;});
  /* ---- audio: the mp3 files of each section, in order; files not yet on R2 are skipped ---- */
  var secs=[].slice.call(document.querySelectorAll('.v')),audio=new Audio(),queue=[],qi=0,playing=false,anchor=0,gen=0,missing=0;
  setup('amode','alt',function(){});setup('scope','from',function(){});
  /* Pāli voice: Azure male (pi-m) / female (pi-f); when a file is not there yet, the earlier Google voice (pi) plays */
  setup('pvoice','m',function(){});
  function pad(n){return ('0'+n).slice(-2);}
  function keys(lang,sec){var id='dc'+sec.dataset.num,p=PARTS[lang]&&PARTS[lang][id];
    return p&&p.length?p:['dhammacakka/'+lang+'_dc_'+pad(sec.dataset.num)+'.mp3'];}
  function url(k){return R2+k+(AV[k]?'?v='+AV[k]:'');}
  function span(){var sc=$('scope').value,a=Math.max(0,Math.min(secs.length-1,anchor)),all=secs.map(function(v,i){return i;});
    if(sc==='sec')return [a];if(sc==='all')return all;return all.filter(function(i){return i>=a;});}
  function build(){var tr=$('lang').value,m=$('amode').value,ls=m==='pi'?['pi']:m==='tr'?[tr]:['pi',tr],q=[];
    var pv='pi-'+$('pvoice').value;
    span().forEach(function(i){ls.forEach(function(l){
      if(l==='pi'){var old=keys('pi',secs[i]),nw=PARTS[pv]&&PARTS[pv]['dc'+secs[i].dataset.num];
        if(nw&&nw.length===old.length){nw.forEach(function(k,j){q.push({i:i,src:url(k),alt:url(old[j]),lang:l});});return;}}
      keys(l,secs[i]).forEach(function(k){q.push({i:i,src:url(k),lang:l});});});});return q;}
  function select(i){anchor=i;secs.forEach(function(v,j){v.classList.toggle('sel',j===i);});}
  function mark(i){secs.forEach(function(v,j){v.classList.toggle('playing',j===i);});if(i>=0)secs[i].scrollIntoView({behavior:'smooth',block:'center'});}
  function label(it){return T('su_sec_n').replace('{n}',secs[it.i].dataset.num)+' · '+it.lang;}
  function next(g,delay){if(g!==gen||!playing)return;gen++;qi++;setTimeout(step,delay);}
  function step(){if(!playing)return;
    if(qi>=queue.length){stop();$('pstat').textContent=T('su_st_done')+(missing?' · '+T('su_st_missing').replace('{n}',missing):'');return;}
    var g=gen,it=queue[qi],lab=label(it);mark(it.i);select(it.i);$('pstat').textContent=lab+' — '+T('su_st_loading');
    audio.onplaying=function(){if(g===gen)$('pstat').textContent=lab;};
    audio.onended=function(){next(g,600);};
    audio.onerror=function(){if(it.alt&&audio.src.indexOf(it.alt)<0){var a=it.alt;it.alt=null;audio.src=a;audio.playbackRate=parseFloat($('rate').value);audio.play().catch(function(){});return;}
      missing++;$('pstat').textContent=lab+' — '+T('su_st_noaudio');next(g,250);};
    audio.src=it.src;audio.playbackRate=parseFloat($('rate').value);
    var pr=audio.play();if(pr&&pr.catch)pr.catch(function(e){if(e&&e.name==='AbortError')return;$('pstat').textContent=lab+' — '+T('su_st_err');next(g,250);});}
  function stop(){playing=false;gen++;audio.pause();$('playlab').textContent=T('su_play');mark(-1);}
  function start(){queue=build();qi=0;missing=0;playing=true;gen++;audio.pause();$('playlab').textContent=T('su_pause');step();}
  function rebuild(){if(playing){select(queue[qi]?queue[qi].i:anchor);start();}}
  $('play').addEventListener('click',function(){if(playing){stop();return;}start();});
  function jump(d){select(Math.max(0,Math.min(secs.length-1,anchor+d)));if(playing)start();else secs[anchor].scrollIntoView({behavior:'smooth',block:'center'});}
  $('prev').addEventListener('click',function(){jump(-1);});$('next').addEventListener('click',function(){jump(1);});
  $('rate').addEventListener('change',function(){audio.playbackRate=parseFloat($('rate').value);});
  $('amode').addEventListener('change',rebuild);$('pvoice').addEventListener('change',rebuild);$('scope').addEventListener('change',rebuild);
  secs.forEach(function(v,i){
    v.addEventListener('click',function(ev){if(ev.target.closest('button,a,input,select,textarea,summary,label,details'))return;select(i);});
    v.querySelector('.vplay').addEventListener('click',function(){select(i);$('scope').value='sec';put('scope','sec');start();});});
  function fromHash(){var t=location.hash&&document.getElementById(location.hash.slice(1));var i=secs.indexOf(t);if(i>=0)select(i);}
  fromHash();window.addEventListener('hashchange',fromHash);
})();
  /* ---- word pronunciation (gloss): the chosen Pāli voice (dhammapada/words/<m|f>/...); if that file is not there yet, the earlier one ---- */
  var wa=new Audio();
  function wurl(k){return R2+k+(AV[k]?'?v='+AV[k]:'');}
  document.querySelectorAll('.say').forEach(function(b){b.addEventListener('click',function(){
    var k=b.dataset.src;if(!k){b.classList.add('na');return;}
    var pv=(document.getElementById('pvoice')||{}).value||'m',kv=k.replace('dhammapada/words/','dhammapada/words/'+pv+'/'),tried=false;
    wa.onerror=function(){if(!tried){tried=true;wa.src=wurl(k);wa.play().catch(function(){});return;}b.classList.add('na');b.title=window.gathaT?window.gathaT('soon'):'soon';};
    wa.src=wurl(kv);wa.play().catch(function(){});});});
</script>''' + nav_js('') + '</body></html>')

open(OUT, 'w', encoding='utf-8').write('\n'.join(out))
added = sum(1 for s in d['sections'] for x in s['reading'] if x.get('added'))
print(f'written {os.path.relpath(OUT, TOP)} — {len(d["sections"])} sections, faded parts {added}, '
      f'audio files in manifests {sum(len(k) for p in PARTS.values() for k in p.values())} ({", ".join(sorted(PARTS))}), with version {len(AV)}')
