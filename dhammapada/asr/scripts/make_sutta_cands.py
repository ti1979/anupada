#!/usr/bin/env python3
"""List the search candidates of one-page discourses (those marked "live" in menu.json).

make_web_data.py joins them with the Dhammapada candidates in vs_data.json.
- line: the reading text cut at punctuation. Very short parts are joined, long ones cut after 12 words.
- ng1, ng2, ng3: single words, 2-word and 3-word phrases
- title: the name of the discourse; leads to the top of the page
refs are section ids (dc5 → dhammacakka.html#dc5).
"""
import json, os, re, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))          # dhammapada/
TOP = os.path.normpath(os.path.join(ROOT, '..'))                 # pali-texts/
sys.path.insert(0, HERE)
from pali_phon import to_ipa

def textkey(p):
    t = unicodedata.normalize('NFD', p.lower())
    return re.sub(r'[^a-z]', '', ''.join(c for c in t if not unicodedata.combining(c)))

def clean(s):
    s = re.sub(r"[‘’“”'\"]", '', s)
    return re.sub(r'\s+', ' ', s).strip(' ,.;?!–—-')

def clauses(text):
    text = re.sub(r"[’']+(n?ti)\b", r"\1", text)     # …dhamma’’nti → …dhammanti: the closing "ti" belongs to the word, as in the Dhammapada lines
    parts = [clean(x) for x in re.split(r"[,.;?!–—]|[‘’“”]{2}", text)]
    parts = [p for p in parts if p]
    out, cur = [], []
    for p in parts:
        cur += p.split()
        if len(cur) >= 3:
            out.append(cur); cur = []
    if cur:
        if out: out[-1] += cur
        else: out.append(cur)
    res = []
    for ws in out:
        for i in range(0, len(ws), 12):
            res.append(' '.join(ws[i:i + 12]))
    return res

def build():
    d = json.load(open(os.path.join(TOP, 'dhammacakka', 'data', 'dhammacakka.json'), encoding='utf-8'))
    pool = {}
    def add(cid, kind, pali, ref):
        k = textkey(pali)
        if len(k) < 3: return
        if k not in pool: pool[k] = {'id': cid, 'kind': kind, 'pali': pali, 'refs': []}
        if ref not in pool[k]['refs']: pool[k]['refs'].append(ref)
    for s in d['sections']:
        ref = s['id']
        text = ''.join(x['t'] for x in s['reading'])
        for j, line in enumerate(clauses(text), 1):
            add(f'{ref}.{j}', 'line', line[0].upper() + line[1:], ref)
            ws = [w.lower() for w in line.split()]
            for n in (1, 2, 3):
                for i in range(len(ws) - n + 1):
                    g = ' '.join(ws[i:i + n])
                    add(f'ng{n}.{textkey(g)}', f'ng{n}', g, ref)
    for p in json.load(open(os.path.join(TOP, 'dhammacakka', 'data', 'phrases.json'), encoding='utf-8'))['phrases']:
        add(f'dc{p["section"]}.phrase{p["n"]}', 'line', p['pi'], f'dc{p["section"]}')
    for k, t in enumerate(['Dhammacakkappavattana Sutta', 'Dhammacakkappavattanasutta', 'Dhammacakka']):
        add(f'title.dc.{k}', 'title', t, 'dc')
    cands = list(pool.values())
    for x in cands: x['ipa'] = to_ipa(x['pali'])
    return cands

if __name__ == '__main__':
    cands = build()
    out = os.path.join(ROOT, 'asr', 'rec_test', 'candidates_dc.json')
    json.dump(cands, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    kinds = {}
    for x in cands: kinds[x['kind']] = kinds.get(x['kind'], 0) + 1
    print(f'{len(cands)} candidates {kinds} → {os.path.relpath(out, ROOT)}')
