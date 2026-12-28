#!/usr/bin/env python3
"""Build html/about.html from ../../about.json (English and Japanese).
  python3 scripts/make_about.py

- Readers switch between English and Japanese at the top; other display languages see a short notice.
- The section ids (site, maker, ai, sources, audio, privacy, license) are used by the menu (menu.json, "info").
"""
import html, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_nav import nav_css, nav_html, nav_js, ui, T
from page_style import CSS
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
e = html.escape
A = json.load(open(os.path.join(ROOT, '..', 'about.json'), encoding='utf-8'))
EN = ui()['strings']['en']

def both(x, tag='span'):
    return f'<{tag} class="ab-en" lang="en">{e(x["en"])}</{tag}><{tag} class="ab-ja" lang="ja">{e(x["ja"])}</{tag}>'

EXTRA = """
.ab-ja{display:none}body.show-ja .ab-ja{display:revert}body.show-ja .ab-en{display:none}
.abtog{display:flex;gap:8px;align-items:center;margin:12px 0}.abtog button[aria-pressed=true]{background:var(--gold);color:var(--optbg)}
.abtoc{font-size:.9rem;margin:.4em 0}.abtoc a{color:var(--gold2);margin-right:1em;white-space:nowrap}
.about h2{color:var(--gold);font-weight:500;font-size:1.2rem;margin:.1em 0 .5em}
.about p{margin:.55em 0}.ablinks{margin:.4em 0;padding-left:1.2em}.ablinks li{margin:.4em 0}.ablinks a{color:var(--gold2)}.about ol{margin:.4em 0;padding-left:1.4em}.about li{margin:.4em 0}
html:lang(en) .abonly,html:lang(ja) .abonly{display:none}
"""

secs = []
for s in A['sections']:
    body = []
    for b in s['blocks']:
        if 'p' in b:
            body.append(both(b['p'], 'p'))
        elif 'links' in b:
            body.append('<ul class="ablinks">' + ''.join(f'<li><a href="{e(x["url"])}" rel="noopener">{both(x)}</a></li>' for x in b['links']) + '</ul>')
        elif 'ol' in b:
            body.append('<ol>' + ''.join(f'<li>{both(x)}</li>' for x in b['ol']) + '</ol>')
    secs.append(f'<section class="group about" id="{s["id"]}"><h2>{both(s["title"])}</h2>{"".join(body)}</section>')
toc = ' '.join(f'<a href="#{s["id"]}">{both(s["title"])}</a>' for s in A['sections'])
upd = EN['ab_updated'].replace('{d}', A['updated'])

page = f'''<!DOCTYPE html><html lang="en" data-theme="dawn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>About — Anupada</title><meta name="description" content="{e(A["sections"][0]["blocks"][0]["p"]["en"])}">
<style>{CSS}{nav_css()}{EXTRA}</style></head><body>{nav_html('', 'about')}<main>
<div class="kicker">anupada.org</div>
<h1>{T("about")}<small>Anupada — Verses and discourses in Pāli</small></h1>
<div class="abtog" role="group" aria-label="Language of this page"><button type="button" id="ab-en" aria-pressed="true">English</button><button type="button" id="ab-ja" aria-pressed="false" lang="ja">日本語</button>
<span class="meta abonly">{T("ab_only")}</span></div>
<p class="abtoc">{toc}</p>
{"".join(secs)}
<p class="meta"><span data-fmt="ab_updated" data-d="{e(A["updated"])}">{e(upd)}</span></p>
</main>
<script>(function(){{
  try{{var t=localStorage.getItem('gatha-theme');if(t)document.documentElement.dataset.theme=t;}}catch(e){{}}
  var chosen=false;
  function set(l){{document.body.classList.toggle('show-ja',l==='ja');
    document.getElementById('ab-en').setAttribute('aria-pressed',l!=='ja');document.getElementById('ab-ja').setAttribute('aria-pressed',l==='ja');}}
  document.getElementById('ab-en').addEventListener('click',function(){{chosen=true;set('en');}});
  document.getElementById('ab-ja').addEventListener('click',function(){{chosen=true;set('ja');}});
  document.addEventListener('gatha-ui',function(ev){{if(!chosen)set(ev.detail==='ja'?'ja':'en');
    document.querySelectorAll('[data-fmt]').forEach(function(el){{el.textContent=window.gathaT(el.dataset.fmt).replace('{{d}}',el.dataset.d);}});}});
}})();</script>
{nav_js('')}</body></html>'''
open(os.path.join(ROOT, 'html', 'about.html'), 'w', encoding='utf-8').write(page)
print('written html/about.html —', len(A['sections']), 'sections')
