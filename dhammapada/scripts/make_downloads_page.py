#!/usr/bin/env python3
"""Build html/downloads.html (audio and PDF) from data/downloads.json.
  python3 scripts/make_downloads_page.py
The files are on files.anupada.org. Labels come from ui.json.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_nav import nav_css, nav_html, nav_js, T
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from site_config import FILES_BASE
R2 = FILES_BASE + '/dhammapada/'
_MAN = os.path.join(ROOT, 'data', 'downloads.json')                          # copy kept in the repository
_NEW = os.path.join(ROOT, 'r2', 'dhammapada', 'dl', 'downloads.json')        # written by make_downloads.py / make_pdfs.py
if os.path.exists(_NEW):
    open(_MAN, 'w', encoding='utf-8').write(open(_NEW, encoding='utf-8').read())
MAN = json.load(open(_MAN, encoding='utf-8'))
LANGS = json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']
style = re.search(r'<style>(.*?)</style>', open(os.path.join(ROOT, 'html', 'review_ch01.html'), encoding='utf-8').read(), re.S).group(1).split(':root{--nav-bg')[0]
CSS = style + nav_css() + """
.dl{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:14px 18px;margin:16px 0}
.dl h2{font-weight:500;font-size:1.15rem;margin:0 0 .4em;color:var(--gold)}
.item{border-top:1px solid var(--line);padding:10px 0}.item:first-of-type{border-top:0}
.item .t{font-size:1rem}.item .m{color:var(--sub);font-size:.82rem;margin-left:.4em}
.item a.big{display:inline-block;margin:.35em .6em .2em 0;color:var(--gold2);text-decoration:none;border:1px solid var(--gold);border-radius:999px;padding:2px 12px;font-size:.88rem}
.item a.big:hover{background:var(--btn)}
.chs{display:flex;flex-wrap:wrap;gap:4px;margin-top:.3em}
.chs a{min-width:2.1em;text-align:center;font-size:.8rem;color:var(--text);text-decoration:none;border:1px solid var(--line);border-radius:6px;padding:1px 4px}
.chs a:hover{border-color:var(--gold);color:var(--gold2)}
.soon{color:var(--sub);font-size:.85rem;font-style:italic}
.pick{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:10px 0}
"""
page = f'''<!DOCTYPE html><html lang="en" data-theme="dawn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Downloads — Anupada</title><style>{CSS}</style></head><body>{nav_html('', 'downloads')}<main>
<div class="kicker">Anupada · Dhammapada</div>
<h1>{T("dl_title")}<small>{T("text_dhp")}</small></h1>
<div class="intro">{T("dl_intro")}<br><span class="meta">{T("draft_note")}</span></div>
<div class="pick"><label for="dlang">{T("dl_lang")}</label><select id="dlang">{"".join(f'<option value="{l["code"]}">{l["native"]}</option>' for l in LANGS)}</select></div>
<section class="dl"><h2>{T("dl_audio")}</h2><div id="audio"></div></section>
<section class="dl"><h2>{T("dl_text")}</h2><div id="pdf"></div></section>
<p class="meta">Audio: Google Cloud Text-to-Speech / Azure Speech (synthesized voices). PDF fonts: Noto (SIL Open Font License). Pāli text and audio that contains Pāli: VRI Chaṭṭha Saṅgāyana, non-commercial use only, credit VRI. Translations: CC BY-NC-SA 4.0.</p>
</main>{nav_js('')}
<script>(function(){{var M={json.dumps(MAN, ensure_ascii=False, separators=(',', ':'))},R2={json.dumps(R2)};
var $=function(id){{return document.getElementById(id);}},T=window.gathaT||function(k){{return k;}};
function mb(b){{return (b/1e6).toFixed(b<1e7?1:0)+' MB';}}
function mins(s){{return Math.round(s/60)+' '+T('min');}}
function el(t,c,x){{var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e;}}
function audioItem(set,label){{var d=el('div','item'),a=M.audio[set];d.appendChild(el('span','t',label));
  if(!a||!a.all){{d.appendChild(el('div','soon',T('soon')));return d;}}
  var w=el('a','big',T('dl_whole')+' · '+mins(a.all.seconds)+' · '+mb(a.all.bytes));w.href=R2+a.all.file;w.setAttribute('download','');d.appendChild(w);
  d.appendChild(el('div','m',T('dl_chapters')));var cs=el('div','chs');
  for(var n=1;n<=26;n++){{var c=a.chapters[n];if(!c)continue;var x=el('a','',String(n));x.href=R2+c.file;x.title=T('chapter_n').replace('{{n}}',n)+' · '+mins(c.seconds)+' · '+mb(c.bytes);x.setAttribute('download','');cs.appendChild(x);}}
  d.appendChild(cs);return d;}}
function pdfItem(ed,label){{var d=el('div','item'),p=(M.pdf||{{}})[ed];d.appendChild(el('span','t',label));
  if(!p){{d.appendChild(el('div','soon',T('soon')));return d;}}
  var a=el('a','big','PDF · '+(p.pages||'?')+' p. · '+mb(p.bytes));a.href=R2+p.file;a.setAttribute('download','');d.appendChild(a);return d;}}
function render(){{T=window.gathaT||T;var l=$('dlang').value,nat=$('dlang').selectedOptions[0].textContent;
  var A=$('audio');A.innerHTML='';A.appendChild(audioItem('pi',T('k_pi')));A.appendChild(audioItem('pi-'+l,T('k_pitr')+' — '+nat));
  A.appendChild(audioItem(l,T('k_tr')+' — '+nat));A.appendChild(audioItem('pi-words',T('k_words')));
  var P=$('pdf');P.innerHTML='';P.appendChild(pdfItem('pi',T('p_pi')));P.appendChild(pdfItem('pi-'+l,T('p_pitr')+' — '+nat));P.appendChild(pdfItem('gloss-'+l,T('p_gloss')+' — '+nat));}}
var s='';try{{s=localStorage.getItem('gatha-dlang')||localStorage.getItem('gatha-ui')||'';}}catch(e){{}}
if(!$('dlang').querySelector('option[value="'+s+'"]'))s=(navigator.language||'en').slice(0,2);if(!$('dlang').querySelector('option[value="'+s+'"]'))s='en';$('dlang').value=s;
$('dlang').addEventListener('change',function(){{try{{localStorage.setItem('gatha-dlang',this.value);}}catch(e){{}}render();}});
document.addEventListener('gatha-ui',render);render();}})();</script></body></html>'''
open(os.path.join(ROOT, 'html', 'downloads.html'), 'w', encoding='utf-8').write(page)
print('written html/downloads.html')
