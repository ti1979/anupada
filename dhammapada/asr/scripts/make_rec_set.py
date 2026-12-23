#!/usr/bin/env python3
"""Make a script for a recording test, and the list of search candidates.

  python3 asr/scripts/make_rec_set.py --set 01 --lines 12 --terms 8 --seed 1
  → asr/rec_test/set01/items.json    20 items to read, in this order
    asr/rec_test/set01/script.html   the script (Pāli, simple Roman letters, kana)
    asr/rec_test/candidates.json     candidates: all 888 lines and the glossary terms
"""
import argparse, glob, json, os, random, re, sys, html
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from pali_phon import to_ipa, easy_romaji
from pali_kana import to_kana

def kana_line(t):
    return '　'.join(to_kana(w) for w in re.findall(r"[^\s,;.!?’'“”‘–—-]+", t))

def all_candidates():
    c = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/chapters/dhp_ch*.json'))):
        for v in json.load(open(f, encoding='utf-8'))['verses']:
            for i, line in enumerate(v['pali']):
                c.append({'id': f"{v['id']}.{i + 1}", 'kind': 'line', 'pali': line.strip(' ;,.')})
    g = json.load(open(os.path.join(ROOT, '..', 'glossary.json'), encoding='utf-8'))
    for t in g['terms']:
        for k, form in enumerate([x.strip() for x in t['pali'].split('/')]):
            c.append({'id': f"term.{t['id']}.{k}", 'kind': 'term', 'pali': form})
    for x in c:
        x['ipa'] = to_ipa(x['pali'])
    return c

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--set', default='01'); ap.add_argument('--lines', type=int, default=12)
    ap.add_argument('--terms', type=int, default=8); ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    cands = all_candidates()
    os.makedirs(os.path.join(ROOT, 'asr/rec_test'), exist_ok=True)
    json.dump(cands, open(os.path.join(ROOT, 'asr/rec_test/candidates.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    rnd = random.Random(a.seed)
    lines = rnd.sample([x for x in cands if x['kind'] == 'line'], a.lines)
    terms = rnd.sample([x for x in cands if x['kind'] == 'term' and len(x['pali']) > 3], a.terms)
    items = lines + terms; rnd.shuffle(items)
    out = os.path.join(ROOT, f'asr/rec_test/set{a.set}'); os.makedirs(out, exist_ok=True)
    for n, x in enumerate(items, 1):
        x['no'] = n; x['kana'] = kana_line(x['pali']); x['romaji'] = easy_romaji(x['pali'])
    json.dump(items, open(os.path.join(out, 'items.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    rows = '\n'.join(
        f'<div class="it"><div class="no">{x["no"]}</div><div><div class="pi">{html.escape(x["pali"])}</div>'
        f'<div class="ro">{html.escape(x["romaji"])}</div><div class="ka">{html.escape(x["kana"])}</div></div></div>'
        for x in items)
    page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Recording script set{a.set}</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{{font-family:"Noto Serif","Noto Sans JP",serif;max-width:860px;margin:2rem auto;padding:0 1rem;line-height:1.5;color:#222}}
h1{{font-size:1.3rem}}.note{{background:#f4f1e8;padding:.8rem 1rem;border-radius:8px;font-size:.95rem}}
.it{{display:flex;gap:1rem;border-bottom:1px solid #ddd;padding:.9rem 0;break-inside:avoid}}
.no{{font-size:1.6rem;font-weight:bold;width:2.2rem;color:#888}}.pi{{font-size:1.5rem}}
.ro{{font-size:1.25rem;color:#245;letter-spacing:.02em}}.ka{{font-size:1.05rem;color:#555}}</style></head><body>
<h1>Pāli recording test set{a.set} ({len(items)} items)</h1>
<div class="note">
<b>How to record everything in one go</b> (3 to 4 minutes)<br>
1. Use a quiet place, with the microphone about 20 cm from your mouth. After starting, stay silent for <b>3 seconds</b>.<br>
2. Read the items in order. <b>Do not read the numbers.</b> Stay silent for <b>at least 2 seconds</b> after each item.<br>
3. Read in the way that is natural for you; the blue letters are a help. To correct yourself, wait 2 seconds and read that item again.<br>
4. After the last item, stay silent for 3 seconds and stop. Save as WAV (16 kHz, mono): <code>arecord -f S16_LE -r 16000 -c 1 set{a.set}_take1.wav</code>
</div>
{rows}
</body></html>'''
    open(os.path.join(out, 'script.html'), 'w', encoding='utf-8').write(page)
    print(f'set{a.set}: {len(items)} items ({a.lines} lines, {a.terms} terms); candidates: {len(cands)}')
    for x in items:
        print(f"{x['no']:2d} {x['id']:16s} {x['romaji']}")

if __name__ == '__main__':
    main()
