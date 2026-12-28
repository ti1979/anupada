#!/usr/bin/env python3
"""Build the page of a chapter from its JSON file. Nothing is loaded from other sites except audio.
  python3 scripts/make_review.py 1   → html/review_ch01.html

Settings of the reader (kept in the browser): colours, English versions (Modern, Literal, Müller),
translation language, and what to play (Pāli, English, translation, or combinations; missing audio is skipped).
"""
import difflib, html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_nav import nav_css, nav_html, nav_js, T, ui
EN = ui()['strings']['en']
TT = lambda k: f'data-i18n-title="{k}" title="{html.escape(EN[k])}"'   # title attribute, replaced when the display language changes
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
ch = int(sys.argv[1])
c = json.load(open(os.path.join(ROOT, f'data/chapters/dhp_ch{ch:02d}.json'), encoding='utf-8'))
LANGS = json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']
GL = {t['id']: t for t in json.load(open(os.path.join(ROOT, '..', 'glossary.json'), encoding='utf-8'))['terms']}
SEL = [l for l in LANGS if l['code'] != 'en']
from site_config import FILES_BASE
R2 = FILES_BASE + '/'
e = html.escape
V = {v['num']: v for v in c['verses']}

def tok(s):
    return re.sub(r'[^a-zāīūṁṃṅñṭḍṇḷ]', '', s.lower())

def pali_html(v, other):
    """Mark the words that differ from the other verse of a pair."""
    if not other:
        return '<br>'.join(e(l) for l in v['pali'])
    a = [w for l in v['pali'] for w in l.split()]
    b = [w for l in other['pali'] for w in l.split()]
    sm = difflib.SequenceMatcher(a=[tok(w) for w in a], b=[tok(w) for w in b])
    diff = set()
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != 'equal':
            diff.update(range(i1, i2))
    out, k = [], 0
    for line in v['pali']:
        ws = []
        for w in line.split():
            ws.append(f'<mark>{e(w)}</mark>' if k in diff else e(w)); k += 1
        out.append(' '.join(ws))
    return '<br>'.join(out)

from page_style import CSS

out = [f'<!DOCTYPE html><html lang="en" data-theme="dawn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
       f'<title>The Dhammapada — Chapter {ch}: {e(c["title_en"])} · Anupada</title><style>{CSS}{nav_css()}.trnote{{display:none}}.trnote.on{{display:block}}.trg{{display:none}}.trg.on{{display:table-cell}}.ja-only{{display:none}}body.tr-ja .ja-only{{display:inline}}</style></head><body class="show-modern show-muller">' + nav_html('', 'chapter', ch) + '<main>']
out.append(f'<div class="kicker">{T("text_dhp")} · <span data-chn="{ch}">Chapter {ch}</span> · v.{c["range"].replace("-", "–")}</div>')
out.append(f'<h1 lang="pi">{e(c["title_pi"])}<small><span data-ch="{ch}">{e(c["title_en"])}</span></small></h1>')   # chapter title in the display language (ui.json, "chapters")
if c.get('intro'):
    out.append(f'<div class="intro"><div class="i-ja">{e(c["intro"]["ja"])}</div><div class="i-en">{e(c["intro"]["en"])}</div></div>')

opts = lambda pairs: ''.join(f'<option value="{k}">{e(t)}</option>' for k, t in pairs)
optsi = lambda pairs: ''.join(f'<option value="{k}" data-i18n="{t}">{e(EN[t])}</option>' if t else f'<option value="{k}">English</option>' for k, t in pairs)
out.append('<div class="bar">'
           f'<label>{T("su_tr")} <select id="lang"><option value="none" data-i18n="r_tr_none">{e(EN["r_tr_none"])}</option>' + opts([(l['code'], l['native']) for l in SEL]) + '</select></label>'
           '<span class="ens" role="group" aria-label="English versions to show">English:'
           f'<label class="chip" {TT("su_en_modern")}><input type="checkbox" id="en_modern"> Modern</label>'
           f'<label class="chip" {TT("su_en_literal")}><input type="checkbox" id="en_literal"> Literal</label>'
           f'<label class="chip" {TT("r_muller_t")}><input type="checkbox" id="en_muller"> Müller 1881</label></span>'
           f'<label>{T("su_theme")} <select id="theme">' + opts([('dawn', 'Dawn mist'), ('morning', 'Clear morning'), ('sunset', 'Sunset'), ('twilight', 'Twilight'),
                                                     ('forest', 'Forest'), ('night', 'Night'), ('shijima-rain', 'Shijima-rain')]) + '</select></label>'
           f'<button id="musicbtn" {TT("r_music_t")}>♪ {T("r_music")}</button>'
           f'<button id="progbtn" {TT("r_record")}>✓ <span id="progcount">0</span>/' + str(len(c['verses'])) + '</button>'
           '</div>')

out.append(f'''<div class="panel" id="musicpanel" hidden>
 <b>♪ {T("r_music_t")}</b>
 <p class="meta">{T("r_music_p")}</p>
 <input type="file" id="musicfile" accept="audio/*">
 <div class="prow"><button id="mplay">▶</button><label>{T("r_volume")} <input type="range" id="mvol" min="0" max="1" step="0.05" value="0.35"></label>
 <label><input type="checkbox" id="mauto"> {T("r_mauto")}</label></div>
 <div class="prow"><span id="mname" class="meta">{T("r_nofile")}</span> <button id="mforget">{T("r_remove")}</button></div>
 <p class="meta">{T("r_music_clear")}</p>
 <div class="prow"><label><input type="checkbox" id="mduck" checked> {T("r_mduck")}</label></div></div>
<div class="panel" id="progpanel" hidden>
 <b>✓ {T("r_record")}</b>
 <p class="meta">{T("r_rec_p")}</p>
 <p class="meta">{T("r_rec_warn")} <span id="lastexp"></span></p>
 <div class="prow"><span id="progsum"></span> <button id="progjump">{T("r_continue")}</button></div>
 <div class="prow"><button id="progexport">{T("r_download")}</button>
 <label class="filebtn">{T("r_load")}<input type="file" id="progimport" accept="application/json" hidden></label>
 <button id="progreset">{T("r_reset")}</button></div></div>''')

def src_html(v):
    n = v['chapter']
    links = [('Pāli text (Chaṭṭha Saṅgāyana, VRI)', v['links']['vri']),
             ('Müller 1881 (Project Gutenberg #2017)', 'https://www.gutenberg.org/ebooks/2017'),
             ('Ṭhānissaro (dhammatalks.org)', f'https://www.dhammatalks.org/suttas/KN/Dhp/Ch{n:02d}.html'),
             ('Buddharakkhita (Access to Insight)', f'https://www.accesstoinsight.org/tipitaka/kn/dhp/dhp.{n:02d}.budd.html')]
    pg = v.get('pages') or {}
    ed = [('M', 'Myanmar 6th Council ed.'), ('V', 'VRI'), ('P', 'PTS'), ('T', 'Thai ed.')]
    pages = ' · '.join(f'{name} {pg[k]}' for k, name in ed if pg.get(k))
    return (f'<b>{T("r_sources")}</b> — ' + ' · '.join(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(t)}</a>' for t, u in links) +
            (f'<br><span class="meta">{T("r_printed_ed")}: {e(pages)}</span>' if pages else '') +
            f'<br><span class="meta">{T("r_src_note")}</span>')

def verse_html(v, other):
    st = v['tr_status']
    h = [f'<div class="v" id="{v["id"]}" data-num="{v["num"]}"><div class="vid">{T("verse")} {v["num"]}<span class="story">{e(v["story_pi"] or "")}</span>'
         f'<span class="vtools"><button class="vplay" {TT("r_play_v")}>▶\ufe0e</button> <label><input type="checkbox" class="readchk"> {T("r_read")}</label> <button class="memobtn" {TT("r_note")}>✎</button> <button class="srcbtn">{T("r_sources")} ↗</button></span></div>'
         f'<div class="src" hidden>{src_html(v)}</div>'
         f'<textarea class="memo" hidden data-i18n-ph="r_note_ph" placeholder="{e(EN["r_note_ph"])}"></textarea>',
         f'<div class="pali">{pali_html(v, other)}</div>']
    if v['tr'].get('en'):
        h.append(f'<div class="row en-modern"><span class="lab">Modern</span>{e(v["tr"]["en"])}<span class="st">{st["en"]}</span></div>')
    if v.get('en_literal'):
        h.append(f'<div class="row en-literal"><span class="lab">Literal</span>{e(v["en_literal"])}</div>')
    if v.get('muller'):
        n = f' <i>({e(v["muller_note"])})</i>' if v.get('muller_note') else ''
        h.append(f'<div class="row en-muller"><span class="lab">Müller 1881</span>{e(v["muller"])}{n}</div>')
    for l in SEL:
        t = v['tr'].get(l['code'])
        body = e(t) + f'<span class="st">{st[l["code"]]}</span>' if t else f'<span class="todo">{T("r_not_tr")}</span>'
        h.append(f'<div class="row tr" data-lang="{l["code"]}"><span class="lab">{e(l["native"])}</span>{body}</div>')
    if v['gloss']:
        rows = ''.join(f'<tr><td class="sp"><button class="say" data-src="{e(g.get("audio",""))}" {TT("tw_listen")}>🔈</button></td>'
                       f'<td class="pi{" t" if g.get("term") else ""}">{e(g["pi"])}</td><td>{e(g["en"])}</td>'
                       + ''.join(f'<td class="trg" data-lang="{l["code"]}">{e(g.get(l["code"], ""))}</td>' for l in SEL) +
                       f'<td class="gr">{e(g["grammar"])}</td></tr>' for g in v['gloss'])
        h.append(f'<details><summary>{T("su_gloss")}</summary><table>{rows}</table></details>')
    terms = list(dict.fromkeys(g['term'] for g in v['gloss'] if g.get('term')))
    notes = v['notes'] + [{'type': 'variant', 'text': f"line {x['line']}: {x['note']}", 'basis': 'VRI note (other editions: sī. = Sri Lanka, syā. = Thailand, kaṃ. = Cambodia, pī. = PTS)'} for x in v['variants']]
    if terms or notes:
        parts = []
        for tid in terms:
            t = GL[tid]
            r = ''.join(f'<li>{e(x["text"])} — <i>{e(x["by"])}</i></li>' for x in t['renderings'])
            parts.append(f'<div class="term"><b>{e(t["pali"])}</b>: {e(t["en"])}<span class="ja-only" lang="ja"> ／ {e(t["ja"])}</span><ul>{r}</ul>'
                         f'<div class="h-ja">{e(t["history_ja"])}</div><div class="h-en">{e(t["history_en"])}</div></div>')
        for n in notes:
            nl = n.get('lang')
            if nl and nl not in ('en', 'ja'):   # notes for readers of one language: shown only with that translation
                parts.append(f'<div class="note trnote" data-lang="{e(nl)}"><b>{e(n["type"])}</b> — {e(n["text"])} <i>[{e(n["basis"])}]</i></div>')
            else:
                parts.append(f'<div class="note"><b>{e(n["type"])}</b> — {e(n["text"])} <i>[{e(n["basis"])}]</i></div>')
        h.append(f'<details><summary>{T("r_notes")}</summary>' + ''.join(parts) + '</details>')
    h.append('</div>')
    return ''.join(h)

done = set()
for g in c.get('groups') or []:
    nums = g['verses']
    out.append(f'<section class="group"><div class="gtitle"><button class="gplay" {TT("su_play_this")}>▶\ufe0e</button> <span class="i-ja">{e(g["ja"])}</span><span class="i-en">{e(g["en"])}</span></div>')
    for n in nums:
        other = V[nums[1]] if len(nums) == 2 and n == nums[0] else (V[nums[0]] if len(nums) == 2 else None)
        out.append(verse_html(V[n], other)); done.add(n)
    out.append('</section>')
for v in c['verses']:
    if v['num'] not in done:
        out.append(f'<section class="group">{verse_html(v, None)}</section>')

_ver = c["meta"].get("source_commit", "")[:7]
out.append(f'<p class="meta"><span data-fmt="su_src" data-d="{e(_ver)}">{e(EN["su_src"].replace("{d}", _ver))}</span> Müller (1881): public domain. '
           f'{T("su_license")}</p></main>')

out.append('<div id="player">'
           f'<label>{T("su_audio")} <select id="amode">' + optsi([('pi', 'su_a_pi'), ('en', None), ('tr', 'su_a_tr'), ('pi+en', 'r_a_pien'),
                                                             ('pi+tr', 'r_a_pitr'), ('en+tr', 'r_a_entr'), ('all', 'r_a_all')]) + '</select></label>'
           '<select id="scope">' + optsi([('from', 'su_sc_from'), ('group', 'su_sc_sec'), ('verse', 'r_sc_verse')]) + '</select>'
           f'<button id="prev" {TT("r_prev_v")}>◀\ufe0e</button><button id="play">▶\ufe0e <span id="playlab">{T("su_play")}</span></button><button id="next" {TT("r_next_v")}>▶\ufe0e▶\ufe0e</button>'
           f'<select id="rate" {TT("su_speed")}><option value="0.8">0.8×</option><option value="1" selected>1×</option><option value="1.2">1.2×</option></select>'
           f'<span id="pstat">{T("r_st_choose")}</span></div>')

from audio_versions import versions
AV = versions()
NUMS = {v['num'] for v in c['verses']}
AVP = {k: h for k, h in AV.items() if k.startswith('dhammapada/words/') or
       (k.split('_dhp_')[-1][:3].isdigit() and int(k.split('_dhp_')[-1][:3]) in NUMS)}
TEN = {k: EN[k] for k in ('verse', 'su_st_done', 'su_st_missing', 'su_st_loading', 'su_st_noaudio', 'su_st_err', 'su_play', 'su_pause', 'soon',
                          'r_nofile', 'r_lastexp', 'r_sum_ch', 'r_sum_all', 'r_sum_last', 'r_reset_q', 'r_load_err', 'r_st_choose')}
out.append('<script>const R2=' + json.dumps(R2) + ';const AV=' + json.dumps(AVP, separators=(',', ':')) + ';const TEN=' + json.dumps(TEN, ensure_ascii=False) + ';</script>')
out.append(r'''<script>
(function(){
  function get(k,d){try{return localStorage.getItem('gatha-'+k)||d;}catch(e){return d;}}
  function put(k,v){try{localStorage.setItem('gatha-'+k,v);}catch(e){}}
  var $=function(id){return document.getElementById(id);};
  /* words from ui.json: the site bar (site_nav) script comes later, so English until it is ready */
  function T(k){return window.gathaT?window.gathaT(k):(TEN[k]||k);}
  function applyLang(code){
    document.body.classList.toggle('tr-ja',code==='ja');
    document.querySelectorAll('.tr,.trnote,.trg').forEach(function(el){el.classList.toggle('on',el.dataset.lang===code);});
    ['h','i'].forEach(function(p){
      document.querySelectorAll('.'+p+'-ja').forEach(function(el){el.classList.toggle('on',code==='ja');});
      document.querySelectorAll('.'+p+'-en').forEach(function(el){el.classList.toggle('on',code!=='ja');});
    });
  }
  function setup(id,def,fn){var s=$(id),v=get(id,def);if(s.querySelector('option[value="'+v+'"]'))s.value=v;fn(s.value);
    s.addEventListener('change',function(){fn(s.value);put(id,s.value);});}
  setup('lang','ja',applyLang);
  /* until a translation is chosen, follow the display language */
  document.addEventListener('gatha-ui',function(ev){if(get('lang',''))return;   /* English display: "English only" */
    var l=ev.detail==='en'?'none':ev.detail;if(!$('lang').querySelector('option[value="'+l+'"]'))return;$('lang').value=l;applyLang(l);});
  [['modern',1],['literal',0],['muller',1]].forEach(function(p){   /* three independent English versions */
    var box=$('en_'+p[0]),on=get('en_'+p[0],p[1]?'1':'0')==='1';box.checked=on;document.body.classList.toggle('show-'+p[0],on);
    box.addEventListener('change',function(){document.body.classList.toggle('show-'+p[0],box.checked);put('en_'+p[0],box.checked?'1':'0');});});
  setup('theme','dawn',function(v){document.documentElement.dataset.theme=v;});
  setup('amode','pi+tr',function(){});
  /* ---- audio: plays mp3 files in order; files not yet uploaded are skipped ---- */
  var verses=[].slice.call(document.querySelectorAll('.v')), audio=new Audio(), queue=[], qi=0, playing=false, anchor=0;
  function pad(n){return ('00'+n).slice(-3);}
  /* Pāli: the newer voice (pi-m) where it has been made, else the earlier one */
  function url(lang,num){var k='dhammapada/'+lang+'_dhp_'+pad(num)+'.mp3';if(lang==='pi'&&AV['dhammapada/pi-m_dhp_'+pad(num)+'.mp3'])k='dhammapada/pi-m_dhp_'+pad(num)+'.mp3';return R2+k+(AV[k]?'?v='+AV[k]:'');}
  var MODES={'pi':['pi'],'en':['en'],'tr':['TR'],'pi+en':['pi','en'],'pi+tr':['pi','TR'],'en+tr':['en','TR'],'all':['pi','en','TR']};
  setup('scope','from',function(){});
  /* which verses to play: this verse / this section (the frame it is in) / from this verse to the end of the chapter */
  function span(){var sc=$('scope').value,a=Math.max(0,Math.min(verses.length-1,anchor)),all=verses.map(function(v,i){return i;});
    if(sc==='verse')return [a];
    if(sc==='group'){var g=verses[a].closest('.group');return all.filter(function(i){return verses[i].closest('.group')===g;});}
    return all.filter(function(i){return i>=a;});}
  function build(){var tr=$('lang').value==='none'?'en':$('lang').value, ls=(MODES[$('amode').value]||['pi','TR']).map(function(l){return l==='TR'?tr:l;}), q=[];
    span().forEach(function(i){var n=verses[i].dataset.num;ls.forEach(function(l){q.push({i:i,src:url(l,n),lang:l});});});
    return q;}
  function select(i){anchor=i;verses.forEach(function(v,j){v.classList.toggle('sel',j===i);});}
  function mark(i){verses.forEach(function(v,j){v.classList.toggle('playing',j===i);});
    if(i>=0)verses[i].scrollIntoView({behavior:'smooth',block:'center'});}
  /* each item gets a number (gen); "ended", "error" and a refused play() may all fire for the same item,
     so only the first of them moves on. Before this fix a missing file skipped the next file too. */
  var gen=0, missing=0;
  function next(g,delay){if(g!==gen||!playing)return;gen++;qi++;setTimeout(step,delay);}
  function step(){if(!playing)return;
    if(qi>=queue.length){stop();$('pstat').textContent=T('su_st_done')+(missing?' · '+T('su_st_missing').replace('{n}',missing):'');return;}
    var g=gen, it=queue[qi], lab=T('verse')+' '+verses[it.i].dataset.num+' · '+it.lang; mark(it.i); select(it.i);
    $('pstat').textContent=lab+' — '+T('su_st_loading');
    audio.onplaying=function(){if(g===gen)$('pstat').textContent=lab;};
    audio.onended=function(){next(g,600);};
    audio.onerror=function(){missing++;$('pstat').textContent=lab+' — '+T('su_st_noaudio');next(g,250);};
    audio.src=it.src; audio.playbackRate=parseFloat($('rate').value);
    var pr=audio.play(); if(pr&&pr.catch)pr.catch(function(e){if(e&&e.name==='AbortError')return;
      $('pstat').textContent=lab+' — '+T('su_st_err');next(g,250);});}
  function stop(){playing=false;gen++;audio.pause();$('playlab').textContent=T('su_play');mark(-1);}
  function start(){queue=build();qi=0;missing=0;playing=true;gen++;audio.pause();$('playlab').textContent=T('su_pause');step();}
  $('play').addEventListener('click',function(){if(playing){stop();return;}start();});
  function jump(d){select(Math.max(0,Math.min(verses.length-1,anchor+d)));if(playing)start();else verses[anchor].scrollIntoView({behavior:'smooth',block:'center'});}
  $('prev').addEventListener('click',function(){jump(-1);});$('next').addEventListener('click',function(){jump(1);});
  $('rate').addEventListener('change',function(){audio.playbackRate=parseFloat($('rate').value);});
  function rebuild(){if(playing){select(queue[qi]?queue[qi].i:anchor);start();}}
  $('amode').addEventListener('change',rebuild);
  $('lang').addEventListener('change',rebuild);
  $('scope').addEventListener('change',rebuild);
  /* choose a verse: click it (not its buttons, links or fields); the ▶ buttons play this verse / this section */
  verses.forEach(function(v,i){
    v.addEventListener('click',function(ev){if(ev.target.closest('button,a,input,select,textarea,summary,label,details'))return;select(i);});
    v.querySelector('.vplay').addEventListener('click',function(){select(i);$('scope').value='verse';put('scope','verse');start();});});
  document.querySelectorAll('.gplay').forEach(function(b){b.addEventListener('click',function(){
    var g=b.closest('.group'),i=verses.findIndex(function(v){return v.closest('.group')===g;});
    if(i<0)return;select(i);$('scope').value='group';put('scope','group');start();});});
  /* opened at #dhpN (search results, voice search): that verse is the chosen one */
  (function(){var t=location.hash&&document.getElementById(location.hash.slice(1));var i=verses.indexOf(t);if(i>=0)select(i);})();
  window.addEventListener('hashchange',function(){var t=document.getElementById(location.hash.slice(1));var i=verses.indexOf(t);if(i>=0)select(i);});

  /* ---- word pronunciation (gloss) ---- */
  var wa=new Audio();
  document.querySelectorAll('.say').forEach(function(b){b.addEventListener('click',function(){
    if(!b.dataset.src){b.classList.add('na');return;}
    var k0=b.dataset.src,km=k0.replace('dhammapada/words/','dhammapada/words/m/');
    function go(k,fail){wa.onerror=fail;wa.src=R2+k+(AV[k]?'?v='+AV[k]:'');wa.play().catch(function(){});}
    function no(){b.classList.add('na');b.title=T('soon');}
    if(AV[km])go(km,function(){go(k0,no);});else go(k0,no);});});

  /* ---- your own music: kept in IndexedDB in this browser only ---- */
  var music=new Audio(); music.loop=true; var mvol=$('mvol'), murl=null;
  function db(fn){try{var r=indexedDB.open('gatha',1);r.onupgradeneeded=function(){r.result.createObjectStore('files');};
    r.onsuccess=function(){fn(r.result);};}catch(e){}}
  function loadMusic(blob,name){if(murl)URL.revokeObjectURL(murl);murl=URL.createObjectURL(blob);music.src=murl;$('mname').textContent=name||'music';}
  db(function(d){var t=d.transaction('files').objectStore('files').get('music');t.onsuccess=function(){var x=t.result;
    if(x){loadMusic(x.blob,x.name); if(get('mauto','0')==='1'){var go=function(){music.play().catch(function(){});document.removeEventListener('click',go);};
      music.play().catch(function(){document.addEventListener('click',go);});}}};});
  $('musicfile').addEventListener('change',function(){var f=this.files[0];if(!f)return;loadMusic(f,f.name);
    db(function(d){d.transaction('files','readwrite').objectStore('files').put({blob:f,name:f.name},'music');});music.play().catch(function(){});});
  $('mplay').addEventListener('click',function(){if(!music.src)return;if(music.paused)music.play().catch(function(){});else music.pause();});
  music.addEventListener('play',function(){$('mplay').textContent='❚❚';});music.addEventListener('pause',function(){$('mplay').textContent='▶';});
  mvol.value=get('mvol','0.35'); music.volume=parseFloat(mvol.value);
  mvol.addEventListener('input',function(){setDuck(duck);put('mvol',mvol.value);});
  $('mauto').checked=get('mauto','0')==='1'; $('mauto').addEventListener('change',function(){put('mauto',this.checked?'1':'0');});
  $('mforget').addEventListener('click',function(){music.pause();music.removeAttribute('src');$('mname').textContent=T('r_nofile');
    db(function(d){d.transaction('files','readwrite').objectStore('files').delete('music');});});
  var duck=false; $('mduck').checked=get('mduck','1')==='1';
  $('mduck').addEventListener('change',function(){put('mduck',this.checked?'1':'0');setDuck(duck);});
  function setDuck(on){duck=on;music.volume=(on&&$('mduck').checked)?mvol.value*0.3:parseFloat(mvol.value);}
  [audio,wa].forEach(function(a){a.addEventListener('play',function(){setDuck(true);});a.addEventListener('pause',function(){setDuck(false);});a.addEventListener('ended',function(){setDuck(false);});});
  $('musicbtn').addEventListener('click',function(){$('musicpanel').hidden=!$('musicpanel').hidden;});

  /* ---- reading record: saved in this browser; download / load / reset ---- */
  var PKEY='progress-dhp', P; try{P=JSON.parse(get(PKEY,'{}'));}catch(e){P={};} P.read=P.read||{};P.memo=P.memo||{};
  function save(){put(PKEY,JSON.stringify(P));show();
    try{if(navigator.storage&&navigator.storage.persist)navigator.storage.persist();}catch(e){}}
  function show(){var n=0;verses.forEach(function(v){var id=v.id,r=!!P.read[id];v.classList.toggle('read',r);v.querySelector('.readchk').checked=r;
      var m=v.querySelector('.memo');if(P.memo[id]){m.value=P.memo[id];m.hidden=false;} if(r)n++;});
    $('progcount').textContent=n; var all=Object.keys(P.read).length;
    $('lastexp').textContent=P.lastExport?'('+T('r_lastexp').replace('{d}',P.lastExport)+')':'';
    $('progsum').textContent=T('r_sum_ch').replace('{n}',n+'/'+verses.length)+' · '+T('r_sum_all').replace('{n}',all+'/423')+(P.last?' · '+T('r_sum_last').replace('{v}',P.last.replace('dhp','v.')):'');}
  verses.forEach(function(v){
    v.querySelector('.readchk').addEventListener('change',function(){if(this.checked){P.read[v.id]=new Date().toISOString().slice(0,10);P.last=v.id;}else delete P.read[v.id];save();});
    var sr=v.querySelector('.src');v.querySelector('.srcbtn').addEventListener('click',function(){sr.hidden=!sr.hidden;});
    var m=v.querySelector('.memo');v.querySelector('.memobtn').addEventListener('click',function(){m.hidden=!m.hidden;if(!m.hidden)m.focus();});
    m.addEventListener('input',function(){if(m.value.trim())P.memo[v.id]=m.value;else delete P.memo[v.id];save();});});
  $('progbtn').addEventListener('click',function(){$('progpanel').hidden=!$('progpanel').hidden;});
  $('progjump').addEventListener('click',function(){var t=P.last&&document.getElementById(P.last);if(t)t.scrollIntoView({behavior:'smooth',block:'center'});});
  $('progexport').addEventListener('click',function(){var b=new Blob([JSON.stringify(Object.assign({app:'gatha',text:'dhammapada',saved:new Date().toISOString()},P),null,1)],{type:'application/json'});
    var a=document.createElement('a');a.href=URL.createObjectURL(b);a.download='gatha-dhammapada-record.json';a.click();
    P.lastExport=new Date().toISOString().slice(0,10);save();});
  $('progimport').addEventListener('change',function(){var f=this.files[0];if(!f)return;f.text().then(function(t){try{var x=JSON.parse(t);
      P.read=Object.assign(P.read,x.read||{});P.memo=Object.assign(P.memo,x.memo||{});if(x.last)P.last=x.last;save();}catch(e){alert(T('r_load_err'));}});});
  $('progreset').addEventListener('click',function(){if(confirm(T('r_reset_q'))){P={read:{},memo:{}};save();
      verses.forEach(function(v){var m=v.querySelector('.memo');m.value='';m.hidden=true;});}});
  show();
  /* display language changed (site bar): refresh the words made here */
  document.addEventListener('gatha-ui',function(){show();$('playlab').textContent=T(playing?'su_pause':'su_play');
    if(!playing)$('pstat').textContent=T('r_st_choose');
    if(!music.src)$('mname').textContent=T('r_nofile');
    document.querySelectorAll('[data-fmt]').forEach(function(el){el.textContent=T(el.dataset.fmt).replace('{d}',el.dataset.d||'');});});
})();
</script>''' + nav_js('') + '</body></html>')
p = os.path.join(ROOT, f'html/review_ch{ch:02d}.html')
open(p, 'w', encoding='utf-8').write('\n'.join(out))
print('written', p)
