#!/usr/bin/env python3
"""Build the home page html/index.html (verse of the day, words heard at temples, list of texts from ../menu.json).
  python3 scripts/make_home.py
Run make_review.py for chapter 1 first; its colours are reused here.
"""
import glob, html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_nav import nav_css, nav_html, nav_js, T
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
e = html.escape
M = json.load(open(os.path.join(ROOT, '..', 'menu.json'), encoding='utf-8'))
LANGS = json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']
style = re.search(r'<style>(.*?)</style>', open(os.path.join(ROOT, 'html', 'review_ch01.html'), encoding='utf-8').read(), re.S).group(1)
style = style.split(':root{--nav-bg')[0]          # the CSS of the top bar is added again below
chs = []
for f in sorted(glob.glob(os.path.join(ROOT, 'data/chapters/dhp_ch*.json'))):
    c = json.load(open(f, encoding='utf-8')); chs.append((c['chapter'], c['title_pi'], c['title_ja'], c['title_en'], c['range']))

CSS = style + nav_css() + """
.texts{list-style:none;padding:0;margin:18px 0}
.text{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 18px;margin:14px 0}
.text h2{font-weight:500;font-size:1.25rem;margin:0;color:var(--gold)}.text h2 small{color:var(--sub);font-size:.9rem;margin-left:.5em}
.text p{margin:.4em 0;font-size:.92rem}
.text.soon{opacity:.55}.text.soon h2{color:var(--sub)}
.badge{font-size:.72rem;border:1px solid var(--line);color:var(--sub);border-radius:999px;padding:0 .6em;margin-left:.6em;vertical-align:middle}
.chs{columns:2;column-gap:24px;margin:.6em 0 0;padding:0;list-style:none;font-size:.9rem}@media(max-width:560px){.chs{columns:1}}
.chs li{break-inside:avoid;margin:.15em 0}.chs a{color:var(--text);text-decoration:none}.chs a:hover{color:var(--gold2)}
.chs .n{color:var(--sub);display:inline-block;min-width:1.8em}.chs small{color:var(--sub)}
.links a{color:var(--gold2);margin-right:1.2em}
.daily{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 18px;margin:18px 0}
.daily h2{font-weight:500;font-size:1.05rem;margin:0 0 .4em;color:var(--gold)}.daily .d-num{color:var(--sub);font-size:.85rem;margin-left:.6em}
.daily .d-pi{font-size:1.1rem;line-height:1.7;margin:.3em 0}.daily .d-tr{margin:.5em 0}
.daily button{font:inherit;font-size:.88rem;background:none;border:1px solid var(--line);color:var(--gold2);border-radius:999px;padding:.2em .9em;margin:.3em .5em 0 0;cursor:pointer}
.daily .d-read{color:var(--gold2);font-size:.88rem}
.sub-items{margin:.3em 0 0 1em;padding:0;font-size:.88rem;color:var(--sub)}
.tw-list{list-style:none;padding:0;margin:.4em 0 0}.tw-list li{border-top:1px solid var(--line);padding:.55em 0 .35em}
.tw-pi{font-size:1.15rem;line-height:1.6;margin:.1em 0}.tw-tr{margin:.2em 0}.tw button.on{border-color:var(--gold)}
"""
# Verse of the day: one small file per verse (html/v/dhpNNN.json); the page picks one by date
from site_config import FILES_BASE
from audio_versions import versions
AV = versions(); VDIR = os.path.join(ROOT, 'html', 'v'); os.makedirs(VDIR, exist_ok=True); NV = 0
for f in sorted(glob.glob(os.path.join(ROOT, 'data/chapters/dhp_ch*.json'))):
    for vv in json.load(open(f, encoding='utf-8'))['verses']:
        n = vv['num']; aud = {}
        for l in ['pi'] + [x['code'] for x in LANGS]:
            k = f'dhammapada/{l}_dhp_{n:03d}.mp3'
            if l == 'pi' and k.replace('/pi_', '/pi-m_') in AV: k = k.replace('/pi_', '/pi-m_')
            if k in AV: aud[l] = FILES_BASE + '/' + k + '?v=' + AV[k]
        d = {'num': n, 'chapter': vv['chapter'], 'pi': vv['pali'], 'tr': {l: s for l, s in vv['tr'].items() if s},
             'tr_status': vv.get('tr_status', {}), 'audio': aud}
        open(os.path.join(VDIR, f'dhp{n:03d}.json'), 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, separators=(',', ':'))); NV += 1

DAILY_JS = """<script>(function(){
var box=document.getElementById('daily');if(!box||!window.fetch)return;var N=%d,V=null,au=new Audio();
var d=new Date(),day=Math.floor(Date.UTC(d.getFullYear(),d.getMonth(),d.getDate())/864e5),num=((day*211)%%N)+1;
function pad(n,w){n=String(n);while(n.length<w)n='0'+n;return n;}
function lang(){return document.documentElement.lang||'en';}
function render(){if(!V)return;var l=V.tr[lang()]?lang():'en',pi=box.querySelector('.d-pi'),tr=box.querySelector('.d-tr');
  pi.textContent='';V.pi.forEach(function(s,i){if(i)pi.appendChild(document.createElement('br'));pi.appendChild(document.createTextNode(s));});
  tr.textContent=V.tr[l]||'';tr.lang=l;box.querySelector('.d-num').textContent='Dhammapada '+V.num;
  box.querySelector('[data-a=tr]').hidden=!V.audio[l];box.querySelector('[data-a=pi]').hidden=!V.audio.pi;
  box.querySelector('.d-read').href='review_ch'+pad(V.chapter,2)+'.html#dhp'+V.num;}
box.querySelectorAll('button[data-a]').forEach(function(b){b.addEventListener('click',function(){if(!V)return;
  var k=b.dataset.a==='pi'?'pi':(V.tr[lang()]?lang():'en');if(!V.audio[k])return;au.pause();au.src=V.audio[k];au.play();});});
fetch('v/dhp'+pad(num,3)+'.json').then(function(r){return r.json();}).then(function(v){V=v;render();box.hidden=false;}).catch(function(){});
new MutationObserver(render).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
})();</script>""" % NV

# Words heard at temples: short phrases of the Dhammacakkappavattana Sutta (../dhammacakka/data/phrases.json); meanings in ui.json (tw_<n>)
# a play button appears only if the audio of a phrase has been made
import csv, hashlib
TW = ''
_dc = next((t for t in M['texts'] if t['id'] == 'dhammacakka' and t['status'] == 'live' and t.get('page')), None)
_pp = os.path.join(ROOT, '..', 'dhammacakka', 'data', 'phrases.json')
if _dc and os.path.exists(_pp):
    _last, _log = {}, os.path.join(ROOT, '..', 'dhammacakka', 'audio_log.csv')
    if os.path.exists(_log):
        for row in csv.reader(open(_log, encoding='utf-8')):
            if len(row) >= 3: _last[row[1]] = row[0] + '|' + row[2]
    rows = []
    for p in json.load(open(_pp, encoding='utf-8'))['phrases']:
        k = f'dhammacakka/pi_dc_phrase_{p["n"]}.mp3'
        btn = (f'<button type="button" data-tw="{e(FILES_BASE + "/" + k + "?v=" + hashlib.sha1(_last[k].encode("utf-8")).hexdigest()[:6])}">{T("tw_listen")}</button> '
               if k in _last else '')
        rows.append(f'<li><p class="tw-pi" lang="pi">{e(p["pi"])}</p><p class="tw-tr">{T("tw_" + str(p["n"]))}</p>'
                    f'<p>{btn}<a class="d-read" href="{_dc["page"]}#dc{p["section"]}">{T("tw_read")}</a></p></li>')
    TW = (f'<section class="daily tw" id="temple"><h2>{T("tw_title")}</h2><p class="meta">{T("tw_sub")}</p><ul class="tw-list">{"".join(rows)}</ul></section>'
          '<script>(function(){var a=new Audio(),cur=null;document.querySelectorAll("[data-tw]").forEach(function(b){b.addEventListener("click",function(){'
          'if(cur===b&&!a.paused){a.pause();b.classList.remove("on");return;}if(cur)cur.classList.remove("on");cur=b;b.classList.add("on");'
          'a.src=b.dataset.tw;a.play().catch(function(){b.classList.remove("on");});});});'
          'a.addEventListener("ended",function(){if(cur)cur.classList.remove("on");});})();</script>')

langs = ' · '.join(e(l['native']) for l in LANGS)
cards = []
for t in M['texts']:
    if t['status'] == 'live' and t['id'] == 'dhammapada':
        lis = ''.join(f'<li><a href="review_ch{n:02d}.html"><span class="n">{n}</span>{e(pi)} <small><span data-ch="{n}">{e(en)}</span> · v.{e(r.replace("-", "–"))}</small></a></li>' for n, pi, ja, en, r in chs)
        cards.append(f'<li class="text"><h2>{T("text_dhp")}<small>Dhammapada</small></h2>'
                     f'<p>{T("dhp_desc")}</p>'
                     f'<p class="links"><a href="review_ch01.html">{T("start")}</a><a href="search.html">{T("search")}</a>'
                     f'<a href="#" data-sn="voice">{T("voice")}</a><a href="downloads.html">{T("downloads")}</a></p><ul class="chs">{lis}</ul></li>')
    elif t['status'] == 'live' and t.get('page'):   # a discourse on one page: Pāli name, title and introduction from ui.json (<ui>_title, <ui>_lead)
        u = t['ui']
        cards.append(f'<li class="text"><h2><span lang="pi">{e(t["pi"])}</span><small>{T(u + "_title")}</small></h2>'
                     f'<p>{T(u + "_lead")}</p><p class="links"><a href="{t["page"]}">{T("start")}</a></p></li>')
    else:
        sub = ''.join(f'<li><span data-en="{e(i["en"])}" data-ja="{e(i["ja"])}">{e(i["en"])}</span></li>' for i in t.get('items', []))
        cards.append(f'<li class="text soon"><h2><span data-en="{e(t["en"])}" data-ja="{e(t["ja"])}">{e(t["en"])}</span><span class="badge">{T("planned")}</span></h2>'
                     + (f'<ul class="sub-items">{sub}</ul>' if sub else '') + '</li>')

page = f'''<!DOCTYPE html><html lang="en" data-theme="dawn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Anupada — Verses and discourses in Pāli</title><style>{CSS}</style></head><body>{nav_html('', 'home')}<main>
<div class="kicker">anupada.org</div>
<h1>Anupada<small>{T("home_sub")}</small></h1>
<div class="intro">{T("home_intro")}<br><span class="meta">{langs}</span></div>
<section class="daily" id="daily" hidden><h2>{T("daily")}<span class="d-num"></span></h2><p class="d-pi" lang="pi"></p><p class="d-tr"></p><button type="button" data-a="pi">{T("daily_pi")}</button><button type="button" data-a="tr">{T("daily_tr")}</button> <a class="d-read" href="review_ch01.html">{T("daily_read")}</a></section>
{TW}
<ul class="texts">{"".join(cards)}</ul>
<p class="meta">{T("draft_note")}<br>Pāli: VRI, non-commercial use only · Translations and notes: CC BY-NC-SA 4.0 · Code: MIT</p>
</main>
<script>(function(){{try{{var t=localStorage.getItem('gatha-theme');if(t)document.documentElement.dataset.theme=t;}}catch(e){{}}
document.querySelectorAll('a[data-sn=voice]').forEach(function(a){{a.addEventListener('click',function(ev){{ev.preventDefault();}});}});}})();</script>
{DAILY_JS}
{nav_js('')}</body></html>'''
open(os.path.join(ROOT, 'html', 'index.html'), 'w', encoding='utf-8').write(page)
print('written html/index.html')

# put the same top bar into the separate voice search page
vp = os.path.join(ROOT, 'asr', 'web', 'voice_search.html'); v = open(vp, encoding='utf-8').read()
v = re.sub(r'<style id="sn-css">.*?</style>', lambda m: '<style id="sn-css">' + nav_css() + '</style>', v, flags=re.S)
v = re.sub(r'<!--sn-nav-->.*?<!--/sn-nav-->', lambda m: '<!--sn-nav-->' + nav_html('../../html/', 'voice') + '<!--/sn-nav-->', v, flags=re.S)
v = re.sub(r'<!--sn-js-->.*?<!--/sn-js-->', lambda m: '<!--sn-js-->' + nav_js('../../html/', '') + '<!--/sn-js-->', v, flags=re.S)
from site_config import model_url_js
v = re.sub(r"var MODEL_URL = [^\n]*?, DATA_URL", lambda m: 'var MODEL_URL = ' + model_url_js('') + ', DATA_URL', v, count=1)
open(vp, 'w', encoding='utf-8').write(v)
print('updated asr/web/voice_search.html (top bar)')
