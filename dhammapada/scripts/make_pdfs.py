#!/usr/bin/env python3
"""Make the PDF files for download, with WeasyPrint and the fonts in ../fonts.

  pip install weasyprint                       
  python3 scripts/make_pdfs.py --list
  python3 scripts/make_pdfs.py --eds pi,pi-en  # only these editions
  python3 scripts/make_pdfs.py                 # all; existing files are kept (--force makes them again)

Editions
- pi            Pāli
- pi-<lang>     Pāli with translation
- gloss-<lang>  Pāli, word-by-word table and translation
A5 pages with cover, table of contents and one part per chapter.
Output: r2/dhammapada/dl/pdf/dhp_<edition>.pdf, listed in r2/dhammapada/dl/downloads.json
"""
import argparse, datetime, glob, html, json, os, sys, time
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.join(ROOT, 'r2', 'dhammapada', 'dl')
FONTS = os.path.join(ROOT, '..', 'fonts', 'pdf.css')   # complete fonts (see fonts/README.md)
U = json.load(open(os.path.join(ROOT, '..', 'ui.json'), encoding='utf-8'))
LANGS = {l['code']: l for l in json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']}
e = html.escape
FAM = {'ja': 'Noto Serif JP', 'th': 'Noto Serif Thai', 'my': 'Noto Serif Myanmar', 'km': 'Noto Serif Khmer', 'lo': 'Noto Serif Lao', 'si': 'Noto Serif Sinhala'}
BASE_FONTS = "'Noto Serif', 'Noto Serif JP', 'Noto Serif Thai', 'Noto Serif Myanmar', 'Noto Serif Khmer', 'Noto Serif Lao', 'Noto Serif Sinhala', serif"

def font_for(lang):
    f = FAM.get(lang)
    return (f"'{f}', " if f else '') + BASE_FONTS

def chapters():
    return [json.load(open(f, encoding='utf-8')) for f in sorted(glob.glob(os.path.join(ROOT, 'data/chapters/dhp_ch*.json')))]

def eds():
    return ['pi'] + [f'pi-{l}' for l in LANGS] + [f'gloss-{l}' for l in LANGS]

def css(lang):
    return f"""@import url('file://{os.path.abspath(FONTS)}');
@page {{ size: A5; margin: 16mm 14mm 18mm 14mm;
  @bottom-center {{ content: counter(page); font-family: 'Noto Serif', serif; font-size: 8pt; color: #666; }}
  @top-center {{ content: string(chap); font-family: {font_for(lang)}; font-size: 7.5pt; color: #888; }} }}
@page :first {{ @bottom-center {{ content: none; }} @top-center {{ content: none; }} }}
@page toc {{ @top-center {{ content: none; }} }}
html {{ font-family: {font_for(lang)}; font-size: 10pt; line-height: 1.55; color: #1a1a1a; }}
.cover {{ page-break-after: always; text-align: center; padding-top: 38mm; }}
.cover h1 {{ font-size: 24pt; font-weight: 400; margin: 0; letter-spacing: .02em; }}
.cover .sub {{ font-size: 13pt; margin-top: 4mm; }}
.cover .ed {{ font-size: 11pt; margin-top: 14mm; color: #444; }}
.cover .note {{ font-size: 8pt; color: #555; margin: 26mm 6mm 0; text-align: left; }}
.cover .site {{ font-size: 9pt; margin-top: 8mm; color: #777; letter-spacing: .08em; }}
.toc {{ page: toc; page-break-after: always; }}
.toc h2 {{ font-size: 13pt; font-weight: 400; margin: 0 0 3mm; }}
.toc ol {{ list-style: none; padding: 0; margin: 0; }}
.toc li {{ display: flex; font-size: 9pt; margin: .7mm 0; }}
.toc li a {{ color: inherit; text-decoration: none; flex: 1; }}
.toc li a::after {{ content: leader('. ') target-counter(attr(href), page); }}
h2.chap {{ page-break-before: always; font-size: 14pt; font-weight: 400; margin: 0 0 1mm; string-set: chap content(); }}
.chsub {{ color: #666; font-size: 9.5pt; margin-bottom: 6mm; }}
.v {{ margin: 0 0 5mm; page-break-inside: avoid; }}
.v.long {{ page-break-inside: auto; }}
.num {{ font-size: 7.5pt; color: #888; letter-spacing: .05em; }}
.pali {{ font-family: 'Noto Serif', serif; font-size: 11pt; margin: .6mm 0 1.4mm; }}
.pali div {{ margin: 0; }}
.tr {{ margin: 1mm 0 0; }}
table.gl {{ border-collapse: collapse; width: 100%; font-size: 8.2pt; margin: 1mm 0 1.5mm; }}
table.gl th {{ text-align: left; font-weight: 400; color: #777; border-bottom: .4pt solid #999; padding: .4mm 1.2mm; font-size: 7.4pt; }}
table.gl td {{ border-bottom: .3pt solid #ddd; padding: .5mm 1.2mm; vertical-align: top; }}
table.gl td.w {{ font-family: 'Noto Serif', serif; white-space: nowrap; }}
table.gl td.g {{ color: #666; font-family: 'Noto Serif', serif; font-size: 7.2pt; }}
.tr:lang(lo) {{ font-size: 11pt; }} table.gl td:lang(lo) {{ font-size: 9pt; }}   /* Lao looks smaller at the same size */
.end {{ font-family: 'Noto Serif', serif; color: #888; font-size: 8.5pt; text-align: center; margin: 4mm 0 0; }}
"""

def build(ed):
    kind, _, lang = ed.partition('-'); lang = lang or 'en'
    if kind == 'pi' and ed != 'pi': kind = 'pitr'          # pi-<lang>: Pāli with translation
    S = U['strings'].get(lang, U['strings']['en']); CH = U['chapters'].get(lang, U['chapters']['en'])
    if kind == 'pi': label = S['p_pi']
    elif kind == 'gloss': label = S['p_gloss'] + ' · ' + LANGS[lang]['native']
    else: label = S['p_pitr'] + ' · ' + LANGS[lang]['native']
    chs = chapters(); out = []
    today = datetime.date.today().isoformat()
    out.append(f'<section class="cover"><h1>Dhammapada</h1><div class="sub" lang="{lang}">{e(S["text_dhp"])}</div>'
               f'<div class="ed" lang="{lang}">{e(label)}</div><div class="note" lang="{lang}">{e(S["cover_note"])}</div>'
               f'<div class="site">ANUPADA · anupada.org · {today}</div></section>')
    toc = ''.join(f'<li><a href="#ch{c["chapter"]}">{c["chapter"]}. {e(c["title_pi"])} <span lang="{lang}">— {e(CH[c["chapter"] - 1])}</span></a></li>' for c in chs)
    out.append(f'<section class="toc"><h2 lang="{lang}">{e(S["toc"])}</h2><ol>{toc}</ol></section>')
    for c in chs:
        n = c['chapter']
        out.append(f'<h2 class="chap" id="ch{n}">{n}. {e(c["title_pi"])}</h2><div class="chsub" lang="{lang}">{e(S["chapter_n"].replace("{n}", str(n)))} · {e(CH[n - 1])}</div>')
        for v in c['verses']:
            body = f'<div class="num" lang="{lang}">{e(S["verse"])} {v["num"]}</div><div class="pali">' + ''.join(f'<div>{e(l)}</div>' for l in v['pali']) + '</div>'
            if kind == 'gloss':
                rows = ''.join(f'<tr><td class="w">{e(g["pi"])}</td><td lang="{lang}">{e(g.get(lang) or g.get("en", ""))}</td><td class="g">{e(g.get("grammar", ""))}</td></tr>' for g in v['gloss'])
                body += (f'<table class="gl"><tr><th lang="{lang}">{e(S["col_word"])}</th><th lang="{lang}">{e(S["col_meaning"])}</th><th lang="{lang}">{e(S["col_grammar"])}</th></tr>{rows}</table>')
            if kind != 'pi' and lang in v.get('tr', {}): body += f'<div class="tr" lang="{lang}">{e(v["tr"][lang])}</div>'
            out.append(f'<div class="v{" long" if kind == "gloss" and len(v["gloss"]) > 22 else ""}">{body}</div>')
        if c.get('end_pi'): out.append(f'<div class="end">{e(c["end_pi"])}</div>')
    return f'<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8"><title>Dhammapada — {e(label)}</title><style>{css(lang)}</style></head><body>{"".join(out)}</body></html>'

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--eds'); ap.add_argument('--list', action='store_true'); ap.add_argument('--force', action='store_true')
    ap.add_argument('--html', action='store_true', help='write HTML instead of PDF (for checking)')
    a = ap.parse_args()
    todo = a.eds.split(',') if a.eds else eds()
    if a.list: print(' '.join(todo)); return
    from weasyprint import HTML
    os.makedirs(os.path.join(OUT, 'pdf'), exist_ok=True)
    man_p = os.path.join(OUT, 'downloads.json')
    for ed in todo:
        out = os.path.join(OUT, 'pdf', f'dhp_{ed}.pdf'); t = time.time()
        if a.force or not os.path.exists(out):
            doc = build(ed)
            if a.html: open(out[:-4] + '.html', 'w', encoding='utf-8').write(doc); print('html', out[:-4] + '.html'); continue
            r = HTML(string=doc, base_url=ROOT).render(); r.write_pdf(out + '.part'); os.replace(out + '.part', out)
            pages = len(r.pages)
        else:
            pages = None
        man = json.load(open(man_p, encoding='utf-8')) if os.path.exists(man_p) else {}
        prev = (man.get('pdf') or {}).get(ed, {})
        man.setdefault('pdf', {})[ed] = {'file': f'dl/pdf/dhp_{ed}.pdf', 'bytes': os.path.getsize(out), 'pages': pages or prev.get('pages')}
        json.dump(man, open(man_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'{ed}: {man["pdf"][ed]["pages"]}  pages, {os.path.getsize(out) / 1e6:.1f} MB ({time.time() - t:.0f} s)')

if __name__ == '__main__':
    main()
