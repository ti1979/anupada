#!/usr/bin/env python3
"""Build the search page html/search.html: one file that also works offline.
  python3 scripts/make_search.py

- Searches the Pāli text, all translations, glosses, notes, chapter introductions and the glossary.
- Ignores diacritics, upper and lower case, full and half width, and differences between kana.
- Widens the search with other names of a term (glossary.json: forms, aliases; Japanese readings from pali_kana.py).
- Results link to the verse and can play its audio.
Run it after make_review.py.
"""
import glob, html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pali_kana import to_kana
from site_nav import nav_css, nav_html, nav_js, T, ui

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from site_config import FILES_BASE
R2 = FILES_BASE + '/'
LANGS = json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']
GLOSS = json.load(open(os.path.join(ROOT, '..', 'glossary.json'), encoding='utf-8'))['terms']
e = html.escape

def notes_text(v):
    return ' '.join(n.get('text', '') if isinstance(n, dict) else (n[2] if len(n) > 2 else str(n)) for n in v.get('notes', []))

chapters, verses = [], []
term_verses = {}
for f in sorted(glob.glob(os.path.join(ROOT, 'data/chapters/dhp_ch*.json'))):
    c = json.load(open(f, encoding='utf-8'))
    n = c['chapter']
    page = f'review_ch{n:02d}.html'
    has_page = os.path.exists(os.path.join(ROOT, 'html', page))
    grp = c.get('groups') or []
    chapters.append({'ch': n, 'pi': c['title_pi'], 'en': c['title_en'], 'ja': c['title_ja'], 'range': c['range'],
                     'page': page if has_page else None,
                     'f': {'intro_en': (c.get('intro') or {}).get('en', ''), 'intro_ja': (c.get('intro') or {}).get('ja', ''),
                           'groups': ' / '.join(f"{g['en']} {g['ja']}" for g in grp)}})
    for v in c['verses']:
        gl = v.get('gloss') or []
        for g in gl:
            if g.get('term'):
                term_verses.setdefault(g['term'], []).append(v['num'])
        group = next((g for g in grp if v['num'] in g['verses']), None)
        f2 = {'pi': ' / '.join(v['pali']), 'gloss': ' · '.join(f"{g['pi']} {g['en']} {g['ja']}" for g in gl),
              'literal': v.get('en_literal') or '', 'muller': v.get('muller') or '', 'notes': notes_text(v)}
        for l in LANGS:
            if v['tr'].get(l['code']):
                f2[l['code']] = v['tr'][l['code']]
        verses.append({'n': v['num'], 'ch': n, 'id': v['id'], 'page': page if has_page else None,
                       'sc': v['links']['vri'], 'story': v.get('story_pi') or '',
                       'grp': group['en'] if group else '', 'grpja': group['ja'] if group else '',
                       'au': sorted(k for k in v.get('audio', {}) if v['tr'].get(k) or k == 'pi'), 'f': f2})

terms = []
for t in GLOSS:
    heads = [h.strip() for h in t['pali'].split('/')]
    kana = sorted({to_kana(w) for w in heads + t.get('forms', [])[:3] if w})
    terms.append({'id': t['id'], 'pali': t['pali'], 'en': t['en'], 'ja': t['ja'],
                  'forms': sorted(set(t.get('forms', []) + heads)), 'alias': sorted(set(t.get('aliases', []) + kana)),
                  'ren': ' / '.join(f"{r['text']} ({r['by']})" for r in t.get('renderings', [])),
                  'hen': t.get('history_en', ''), 'hja': t.get('history_ja', ''),
                  'vs': sorted(set(term_verses.get(t['id'], [])))})

# sections of the one-page discourses marked "live" in menu.json
sections = []
for t in json.load(open(os.path.join(ROOT, '..', 'menu.json'), encoding='utf-8'))['texts']:
    sp = os.path.join(ROOT, '..', t['id'], 'data', t['id'] + '.json')
    if t['status'] != 'live' or not t.get('page') or not os.path.exists(sp):
        continue
    for x in json.load(open(sp, encoding='utf-8'))['sections']:
        gl = x.get('gloss') or []
        f2 = {'pi': ''.join(r['t'] for r in x['reading']), 'gloss': ' · '.join(f"{g['pi']} {g.get('en', '')} {g.get('ja', '')}" for g in gl),
              'literal': x.get('en_literal') or '', 'notes': notes_text(x)}
        for l in LANGS:
            if x['tr'].get(l['code']):
                f2[l['code']] = x['tr'][l['code']]
        sections.append({'id': x['id'], 'n': int(x['num']), 'page': t['page'], 'name': t['pi'],
                         'ten': x['title_en'], 'tja': x['title_ja'], 'f': f2})

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_versions import versions
AV = {k: h for k, h in versions().items() if not k.startswith('dhammapada/words/')}
DATA = {'chapters': chapters, 'verses': verses, 'sections': sections, 'terms': terms, 'r2': R2, 'av': AV,
        'langs': [{'code': l['code'], 'native': l['native']} for l in LANGS]}

# same look as the chapter pages
style = ''
ref = os.path.join(ROOT, 'html', 'review_ch01.html')
if os.path.exists(ref):
    m = re.search(r'<style>(.*?)</style>', open(ref, encoding='utf-8').read(), re.S)
    style = m.group(1) if m else ''

CSS = style + """
.sbox{display:flex;gap:8px;align-items:center;margin:10px 0}
.sbox input{flex:1;font:inherit;font-size:1.05rem;padding:9px 14px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--text)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 10px}.chips button{font-size:.8rem}
.filters{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:.85rem;color:var(--sub);align-items:center}
#count{color:var(--sub);font-size:.85rem;margin:8px 0}
.r{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:10px 14px;margin:10px 0}
.r .h{font-size:.8rem;color:var(--sub)}.r .h b{color:var(--gold2);font-size:.95rem}
.r .p{font-style:italic;margin:.35em 0;font-size:1.25rem;line-height:1.65}.r .t{margin:.3em 0}.r .s{font-size:.84rem;color:var(--sub);margin:.3em 0}
.r .s i{font-style:normal;color:var(--gold);font-size:.75rem;margin-right:.4em}
.r mark{background:var(--mark);color:inherit;border-radius:3px;padding:0 1px}
.acts{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}.acts a,.acts button{font-size:.78rem}
.acts a{border:1px solid var(--line);border-radius:999px;padding:2px 10px;color:var(--gold2);text-decoration:none}
.acts button.na{opacity:.4}.acts button.on{border-color:var(--gold)}
.tag{display:inline-block;font-size:.72rem;border:1px solid var(--line);border-radius:999px;padding:0 8px;margin-right:6px}
.vs a{color:var(--gold2);margin-right:.35em;font-size:.82rem}
.help{font-size:.82rem;color:var(--sub)}
"""

body = f'''<!DOCTYPE html><html lang="en" data-theme="dawn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Search — Anupada</title><style>{CSS}{nav_css()}</style></head><body>{nav_html('', 'search')}<main>
<div class="kicker">anupada.org</div>
<h1>{T("search")}<small>{T("search_sub")}</small></h1>
<div class="sbox"><input id="q" type="search" autocomplete="off" placeholder="{e(ui()["strings"]["en"]["search_eg"])}" data-i18n-ph="search_eg" autofocus></div>
<div class="chips" id="chips"></div>
<div class="filters">
 <label><input type="checkbox" id="fv" checked> {T("s_f_verses")}</label>
 <label><input type="checkbox" id="ft" checked> {T("s_f_terms")}</label>
 <label><input type="checkbox" id="fc" checked> {T("s_f_ch")}</label>
 <label><input type="checkbox" id="fn" checked> {T("s_f_notes")}</label>
 <label>{T("su_tr")} <select id="lang"></select></label>
 <label>{T("su_theme")} <select id="theme"><option value="dawn">Dawn mist</option><option value="morning">Clear morning</option><option value="sunset">Sunset</option><option value="twilight">Twilight</option><option value="forest">Forest</option><option value="night">Night</option><option value="shijima-rain">Shijima-rain</option></select></label>
</div>
<div id="count"></div><div id="res"></div>
<p class="help">{T("s_help")}</p>
</main>
<script>const D={json.dumps(DATA, ensure_ascii=False, separators=(',', ':'))};</script>
<script>
''' + r'''(function(){
  var $=function(id){return document.getElementById(id);};
  function get(k,d){try{return localStorage.getItem('gatha-'+k)||d;}catch(e){return d;}}
  function put(k,v){try{localStorage.setItem('gatha-'+k,v);}catch(e){}}
  /* ---- make spellings comparable (diacritics, case, width, kana) ---- */
  function f1(c){
    var s=c.normalize('NFKD').replace(/[̀-ͯ]/g,'').toLowerCase();
    return s.replace(/[ァ-ヶ]/g,function(k){return String.fromCharCode(k.charCodeAt(0)-0x60);}).replace(/[ーっ・\s\-–—'’"“”(),.;:!?／/·「」『』（）、。]/g,'');
  }
  function fold(s){var o='';for(var c of s)o+=f1(c);return o;}
  function foldMap(s){var o='',m=[],i=0;for(var c of s){var x=f1(c);for(var j=0;j<x.length;j++)m.push(i);o+=x;i+=c.length;}return {t:o,m:m};}
  function esc(s){return s.replace(/[&<>"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
  /* ---- index ---- */
  var W={pi:6,ja:5,en:5,es:5,th:5,gloss:4,literal:3,muller:3,notes:2};
  D.verses.forEach(function(v){v.F={};for(var k in v.f)v.F[k]=foldMap(v.f[k]);});
  D.sections.forEach(function(v){v.F={};for(var k in v.f)v.F[k]=foldMap(v.f[k]);});
  var TEN=''' + json.dumps({k: ui()['strings']['en'][k] for k in ('su_found', 'su_sec_n', 'su_gloss', 's_notes', 'soon', 'tw_listen', 's_count_v', 's_count_t', 's_first', 's_mention', 's_tag_term',
                                                                       's_renderings', 's_in_verses', 's_tag_ch', 's_open_ch', 's_open', 'chapter_n', 's_tr_prep', 's_none')}, ensure_ascii=False) + r''';
  function T(k){return window.gathaT?window.gathaT(k):(TEN[k]||k);}   /* the script of the top bar is loaded later, so English comes first */
  D.terms.forEach(function(t){t.keys=[t.pali,t.en,t.ja].concat(t.forms,t.alias).map(fold);t.formsF=t.forms.map(fold).filter(function(x){return x.length>1;});
    t.F=foldMap([t.pali,t.forms.join(' '),t.en,t.ja,t.alias.join(' '),t.ren,t.hen,t.hja].join(' | '));});
  D.chapters.forEach(function(c){c.F=foldMap([c.pi,c.en,c.ja,c.f.intro_en,c.f.intro_ja,c.f.groups].join(' | '));});
  /* ---- widen each word with the other names of a term ---- */
  function expand(tok){
    var alts=[tok],hit=[];
    D.terms.forEach(function(t){
      var ok=t.keys.some(function(k){return k===tok||(tok.length>=3&&k.indexOf(tok)===0&&k.length-tok.length<=4);});
      if(ok){hit.push(t);t.formsF.forEach(function(f){if(alts.indexOf(f)<0)alts.push(f);});}
    });
    return {alts:alts,terms:hit};
  }
  function findIn(F,alts){var best=-1,len=0;alts.forEach(function(a){var i=F.t.indexOf(a);if(i>=0&&(best<0||a.length>len)){best=i;len=a.length;}});return best<0?null:[best,len];}
  function snip(text,F,pos,n){
    var a=F.m[pos[0]],b=F.m[Math.min(pos[0]+pos[1]-1,F.m.length-1)]+1;
    var s=Math.max(0,a-(n||50)),t=Math.min(text.length,b+(n||50));
    return (s>0?'…':'')+esc(text.slice(s,a))+'<mark>'+esc(text.slice(a,b))+'</mark>'+esc(text.slice(b,t))+(t<text.length?'…':'');
  }
  function LBL(k){return {pi:'Pāli',literal:'Literal',muller:'Müller 1881',gloss:T('su_gloss'),notes:T('s_notes')}[k]||LANGNAME[k]||k;}
  function JA(){return document.documentElement.lang==='ja';}
  /* ---- audio ---- */
  var au=new Audio(),cur=null;
  function play(btn){
    if(cur===btn&&!au.paused){au.pause();btn.classList.remove('on');return;}
    if(cur)cur.classList.remove('on');cur=btn;btn.classList.add('on');
    var k='dhammapada/'+btn.dataset.l+'_dhp_'+('00'+btn.dataset.n).slice(-3)+'.mp3',km=k.replace('/pi_','/pi-m_');if(D.av&&D.av[km])k=km;au.src=D.r2+k+(D.av&&D.av[k]?'?v='+D.av[k]:'');
    au.play().catch(function(){btn.classList.remove('on');btn.classList.add('na');btn.title=T('soon');});
  }
  au.addEventListener('ended',function(){if(cur)cur.classList.remove('on');});
  au.addEventListener('error',function(){if(cur){cur.classList.remove('on');cur.classList.add('na');cur.title=T('soon');}});
  /* ---- search ---- */
  var LANGNAME={};D.langs.forEach(function(l){LANGNAME[l.code]=l.native;});
  function run(){
    var raw=$('q').value.trim(),lang=$('lang').value,out=[],R=[];
    try{history.replaceState(null,'',raw?('?q='+encodeURIComponent(raw)):location.pathname);}catch(e){}
    if(!raw){$('count').textContent='';$('res').innerHTML='';return;}
    var num=raw.match(/^(?:dhp\s*)?(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?$/i);   /* verse numbers: 21 / dhp 21 / 21-25 */
    if(num){var lo=+num[1],hi=num[2]?+num[2]:lo;
      D.verses.forEach(function(v){if(v.n>=lo&&v.n<=hi)R.push({k:'v',s:100,v:v,p:null,f:null});});}
    var toks=num?[]:raw.split(/\s+/).map(fold).filter(Boolean).map(expand);
    if(!toks.length&&!num){$('res').innerHTML='';return;}
    var useN=$('fn').checked;
    if(toks.length&&$('fv').checked)D.verses.forEach(function(v){
      var score=0,first=null,firstKey=null;
      for(var i=0;i<toks.length;i++){
        var got=false;
        for(var k in v.F){
          if(k==='notes'&&!useN)continue;
          var p=findIn(v.F[k],toks[i].alts);
          if(p){got=true;score+=(W[k]||3);if(!first||(W[k]||3)>(W[firstKey]||3)){first=p;firstKey=k;}}
        }
        if(!got)return;
      }
      R.push({k:'v',s:score,v:v,p:first,f:firstKey});
    });
    /* sections of a discourse, searched like verses */
    if(toks.length&&$('fv').checked)D.sections.forEach(function(v){
      var score=0,first=null,firstKey=null;
      for(var i=0;i<toks.length;i++){
        var got=false;
        for(var k in v.F){
          if(k==='notes'&&!useN)continue;
          var p=findIn(v.F[k],toks[i].alts);
          if(p){got=true;score+=(W[k]||3);if(!first||(W[k]||3)>(W[firstKey]||3)){first=p;firstKey=k;}}
        }
        if(!got)return;
      }
      R.push({k:'s',s:score,v:v,p:first,f:firstKey});
    });
    if(toks.length&&$('ft').checked)D.terms.forEach(function(t){
      var score=0;
      for(var i=0;i<toks.length;i++){
        var direct=toks[i].terms.indexOf(t)>=0, p=findIn(t.F,[toks[i].alts[0]]);
        if(!direct&&!p)return; score+=direct?20:3;
      }
      R.push({k:'t',s:score,t:t});
    });
    if(toks.length&&$('fc').checked)D.chapters.forEach(function(c){
      var score=0,first=null;
      for(var i=0;i<toks.length;i++){var p=findIn(c.F,toks[i].alts);if(!p)return;score+=2;first=first||p;}
      R.push({k:'c',s:score,c:c,p:first});
    });
    /* order: terms that match directly, chapters, verses, terms that only mention the word */
    var rank=function(r){return r.k==='t'?(r.s>=20*toks.length?0:3):r.k==='c'?1:2;};
    R.sort(function(a,b){return rank(a)-rank(b)||b.s-a.s||((a.v&&b.v)?a.v.n-b.v.n:0);});
    var nv=R.filter(function(r){return r.k==='v';}).length,nt=R.filter(function(r){return r.k==='t';}).length,ns=R.filter(function(r){return r.k==='s';}).length;
    $('count').textContent=T('s_count_v').replace('{n}',nv)+' · '+(ns?T('su_found').replace('{n}',ns)+' · ':'')+T('s_count_t').replace('{n}',nt)+(R.length>200?' '+T('s_first').replace('{n}',200):'');
    R.slice(0,200).forEach(function(r){
      if(r.k==='t'){var t=r.t;
        if(rank(r)===3&&!out.mentioned){out.mentioned=1;out.push('<p class="help">'+esc(T('s_mention'))+'</p>');}
        out.push('<div class="r"><div class="h"><span class="tag">'+esc(T('s_tag_term'))+'</span><b>'+esc(t.pali)+'</b></div>'+
          '<div class="t">'+esc(t.en)+(JA()?' ／ '+esc(t.ja):'')+'</div>'+
          (t.ren?'<div class="s"><i>'+esc(T('s_renderings'))+'</i>'+esc(t.ren)+'</div>':'')+
          '<div class="s">'+esc(lang==='ja'?(t.hja||t.hen):(t.hen||t.hja))+'</div>'+
          (t.vs.length?'<div class="s vs"><i>'+esc(T('s_in_verses'))+'</i>'+t.vs.map(function(n){return '<a href="#" data-go="'+n+'">'+n+'</a>';}).join('')+'</div>':'')+'</div>');
      }else if(r.k==='s'){var v=r.v,tr=v.f[lang]||v.f.en||'',ttl=(document.documentElement.lang==='ja'?v.tja:v.ten);
        var main=r.f==='pi'?snip(v.f.pi,v.F.pi,r.p,160):null;
        if(!main){var pp=null;toks.some(function(t){pp=findIn(v.F.pi,t.alts);return pp;});main=pp?snip(v.f.pi,v.F.pi,pp,160):esc(v.f.pi.slice(0,240))+(v.f.pi.length>240?'…':'');}
        var pt=null;if(v.F[lang])toks.some(function(t){pt=findIn(v.F[lang],t.alts);return pt;});
        var trh=pt?snip(tr,v.F[lang],pt,200):esc(tr.slice(0,300))+(tr.length>300?'…':'');
        var sub=(r.f&&r.f!=='pi'&&r.f!==lang&&!pt)?'<div class="s"><i>'+esc(LBL(r.f))+'</i>'+snip(v.f[r.f],v.F[r.f],r.p)+'</div>':'';
        out.push('<div class="r"><div class="h"><b>'+esc(v.name)+'</b> · '+esc(T('su_sec_n').replace('{n}',v.n))+' · '+esc(ttl)+'</div>'+
          '<div class="p">'+main+'</div>'+(tr?'<div class="t">'+trh+'</div>':'')+sub+
          '<div class="acts"><a href="'+v.page+'#'+v.id+'">'+esc(T('s_open'))+' ↗</a></div></div>');
      }else if(r.k==='c'){var c=r.c;
        out.push('<div class="r"><div class="h"><span class="tag">'+esc(T('s_tag_ch'))+'</span><b>'+c.ch+'. '+esc(c.pi)+' · '+esc(JA()?c.ja:c.en)+'</b> (Dhp '+c.range.replace('-','–')+')</div>'+
          '<div class="s">'+snip([c.pi,c.en,c.ja,c.f.intro_en,c.f.intro_ja,c.f.groups].join(' | '),c.F,r.p,70)+'</div>'+
          (c.page?'<div class="acts"><a href="'+c.page+'">'+esc(T('s_open_ch'))+' ↗</a></div>':'')+'</div>');
      }else{var v=r.v,tr=v.f[lang]||v.f.en||'';
        var acts=(v.page?'<a href="'+v.page+'#'+v.id+'">'+esc(T('s_open'))+' ↗</a>':'<a href="'+v.sc+'" target="_blank" rel="noopener">VRI ↗</a>')+
          ['pi','en',lang].filter(function(l,i,a){return a.indexOf(l)===i&&(l==='pi'||v.f[l]);}).map(function(l){
            return '<button data-l="'+l+'" data-n="'+v.n+'" title="'+esc(T('tw_listen'))+'">🔈 '+(l==='pi'?'Pāli':esc(LANGNAME[l]||l))+'</button>';}).join('');
        var main=r.f==='pi'?snip(v.f.pi,v.F.pi,r.p,200):esc(v.f.pi);
        var pt=null;if(v.F[lang])toks.some(function(t){pt=findIn(v.F[lang],t.alts);return pt;});
        var trh=pt?snip(tr,v.F[lang],pt,300):esc(tr);
        if(!pt&&r.f!=='pi'&&v.F.pi){var pp=null;toks.some(function(t){pp=findIn(v.F.pi,t.alts);return pp;});if(pp)main=snip(v.f.pi,v.F.pi,pp,200);}
        var sub=(r.f&&r.f!=='pi'&&r.f!==lang&&!pt)?'<div class="s"><i>'+esc(LBL(r.f))+'</i>'+snip(v.f[r.f],v.F[r.f],r.p)+'</div>':'';
        out.push('<div class="r" id="r'+v.n+'"><div class="h"><b>Dhp '+v.n+'</b> · '+esc(T('chapter_n').replace('{n}',v.ch))+(v.grp?' · '+esc(JA()?v.grpja:v.grp):'')+'</div>'+
          '<div class="p">'+main+'</div>'+(tr?'<div class="t">'+trh+'</div>':'<div class="s">'+esc(T('s_tr_prep'))+'</div>')+sub+
          '<div class="acts">'+acts+'</div></div>');
      }
    });
    $('res').innerHTML=out.join('')||'<p class="help">'+esc(T('s_none'))+'</p>';
  }
  /* ---- page ---- */
  D.langs.forEach(function(l){var o=document.createElement('option');o.value=l.code;o.textContent=l.native;$('lang').appendChild(o);});
  $('lang').value=get('lang','')||'en';   /* follows the display language until one is chosen */
  $('theme').value=get('theme','dawn');document.documentElement.dataset.theme=$('theme').value;
  $('theme').addEventListener('change',function(){document.documentElement.dataset.theme=this.value;put('theme',this.value);});
  $('lang').addEventListener('change',function(){put('lang',this.value);run();});
  ['fv','ft','fc','fn'].forEach(function(id){$(id).addEventListener('change',run);});
  var tm;$('q').addEventListener('input',function(){clearTimeout(tm);tm=setTimeout(run,150);});
  var EX=''' + json.dumps(ui()['search_examples']['items'], ensure_ascii=False, separators=(',', ':')) + r''';
  function chips(){var l=document.documentElement.lang||'en',c=$('chips');c.textContent='';EX.forEach(function(x){
    var b=document.createElement('button');b.type='button';b.textContent=x.q+' · '+(x[l]||x.en);b.title=x.q;
    b.addEventListener('click',function(){$('q').value=x.q;run();});c.appendChild(b);});}
  chips();new MutationObserver(chips).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
  $('res').addEventListener('click',function(ev){
    var b=ev.target.closest('button[data-l]');if(b){play(b);return;}
    var g=ev.target.closest('[data-go]');if(g){ev.preventDefault();var n=+g.dataset.go,v=D.verses.find(function(x){return x.n===n;});
      if(v&&v.page)location.href=v.page+'#'+v.id;else if(v)window.open(v.sc,'_blank');}
  });
  var q0=new URLSearchParams(location.search).get('q');if(q0){$('q').value=q0;}run();
  document.addEventListener('gatha-ui',function(ev){if(!get('lang','')&&$('lang').querySelector('option[value="'+ev.detail+'"]'))$('lang').value=ev.detail;run();});   /* the display language changed: update the words in the results */
})();
</script>''' + nav_js('') + '</body></html>'
out = os.path.join(ROOT, 'html', 'search.html')
open(out, 'w', encoding='utf-8').write(body)
print(f'{len(verses)} verses, {len(terms)} terms, {len(chapters)} chapters → html/search.html ({os.path.getsize(out)//1024} KB)')
