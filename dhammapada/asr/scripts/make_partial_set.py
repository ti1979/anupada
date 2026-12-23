#!/usr/bin/env python3
"""Make the candidate list and a script for searching by single words and short phrases.

  python3 asr/scripts/make_partial_set.py --set 03 --seed 3
  → asr/rec_test/candidates_partial.json   every word, 2-word and 3-word phrase, line and key term, with the verses where it occurs (refs)
    asr/rec_test/set03/items.json, script.html   8 words, 6 two-word and 6 three-word phrases to read
Score: python3 asr/scripts/score_rec.py asr/rec_test/set03/take1 --cands asr/rec_test/candidates_partial.json
"""
import argparse, glob, json, os, random, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from pali_phon import to_ipa, easy_romaji
from make_rec_set import kana_line, all_candidates

def textkey(p):
    t = unicodedata.normalize('NFD', p.lower())
    return re.sub(r'[^a-z]', '', ''.join(c for c in t if not unicodedata.combining(c)))

def words(line):
    return [w for w in re.split(r"[\s,;.!?’'‘“”–—-]+", line) if w]

def build():
    base = all_candidates()                      # all lines and terms
    pool = {}
    def add(cid, kind, pali, ref):
        k = textkey(pali)
        if len(k) < 3: return
        if k not in pool:
            pool[k] = {'id': cid, 'kind': kind, 'pali': pali, 'refs': []}
        if ref and ref not in pool[k]['refs']: pool[k]['refs'].append(ref)
    for c in base:
        ref = c['id'].split('.')[0] if c['kind'] == 'line' else c['id']
        add(c['id'], c['kind'], c['pali'], ref)
        if c['kind'] != 'line': continue
        ws = [w.lower() for w in words(c['pali'])]
        for n in (1, 2, 3):
            for i in range(len(ws) - n + 1):
                g = ' '.join(ws[i:i + n])
                add(f'ng{n}.{textkey(g)}', f'ng{n}', g, ref)
    cands = list(pool.values())
    for x in cands: x['ipa'] = to_ipa(x['pali'])
    return cands

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--set', default='03'); ap.add_argument('--seed', type=int, default=3)
    a = ap.parse_args()
    cands = build()
    json.dump(cands, open(os.path.join(ROOT, 'asr/rec_test/candidates_partial.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    rnd = random.Random(a.seed)
    pick = lambda kind, n, minlen: rnd.sample([x for x in cands if x['kind'] == kind and len(textkey(x['pali'])) >= minlen], n)
    items = pick('ng1', 8, 6) + pick('ng2', 6, 9) + pick('ng3', 6, 12)
    rnd.shuffle(items)
    out = os.path.join(ROOT, f'asr/rec_test/set{a.set}'); os.makedirs(out, exist_ok=True)
    for n, x in enumerate(items, 1):
        x['no'] = n; x['kana'] = kana_line(x['pali']); x['romaji'] = easy_romaji(x['pali'])
    json.dump(items, open(os.path.join(out, 'items.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    src = open(os.path.join(ROOT, 'asr/rec_test/set01/script.html'), encoding='utf-8').read()
    head = src.split('<div class="it">')[0].replace('set01', f'set{a.set}').replace('Pāli recording test', 'Pāli recording test (words and phrases)')
    import html as H
    rows = '\n'.join(f'<div class="it"><div class="no">{x["no"]}</div><div><div class="pi">{H.escape(x["pali"])}</div>'
                     f'<div class="ro">{H.escape(x["romaji"])}</div><div class="ka">{H.escape(x["kana"])}</div></div></div>' for x in items)
    open(os.path.join(out, 'script.html'), 'w', encoding='utf-8').write(head + rows + '\n</body></html>')
    kinds = {}
    for x in cands: kinds[x['kind']] = kinds.get(x['kind'], 0) + 1
    print(f'candidates: {len(cands)} {kinds}')
    for x in items: print(f"{x['no']:2d} {x['kind']} {x['romaji']:40s} refs {len(x['refs'])}")

if __name__ == '__main__':
    main()
