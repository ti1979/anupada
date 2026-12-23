#!/usr/bin/env python3
"""Build the data of the browser voice search. The scoring is that of asr/scripts/score_rec.py.

  python3 asr/web/make_web_data.py                       # → asr/web/data/vs_data.json (level 2, all reading styles)
  python3 asr/web/make_web_data.py --cands asr/rec_test/candidates.json --levels 0,1,2 --out /tmp/vs_check.json   # for comparison

Content
- classes[level]: groups of the model's 392 phonemes (0 is blank). member[phoneme] = group
- cands: id, Pāli text and places (refs: verses, sections such as dc5, chapters) of every line, word, phrase and term
- targets[level]: readings of each candidate, as groups written as characters (group + 0x30), with the reading
  styles that use them (acc). '*' is the basic reading used for everyone
"""
import argparse, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'asr', 'scripts'))
from score_rec import Classes, variants, ACCENT_SUB
from pali_phon import to_ipa

ACCENTS = ['ja', 'en', 'th', 'vi', 'si', 'my', 'lo', 'sw', 'fr']   # languages for --accent in score_rec.py (my_t and sw_s are part of my and sw)

def chapters():
    """[chapter, first verse, last verse], for the links to html/review_chNN.html#dhpN."""
    import glob
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/chapters/dhp_ch*.json'))):
        c = json.load(open(f, encoding='utf-8')); nums = [v['num'] for v in c['verses']]
        out.append([c['chapter'], min(nums), max(nums)])
    return out

def titles():
    """Titles as candidates, because people often try the heading first.
    Chapters: Yamakavaggo, Yamakavagga, Yamaka → refs ['ch01']. The text itself: Dhammapada → refs ['home']."""
    import glob
    out = [{'id': 'title.dhp.0', 'kind': 'title', 'pali': 'Dhammapada', 'refs': ['home']},
           {'id': 'title.dhp.1', 'kind': 'title', 'pali': 'Dhammapadapāḷi', 'refs': ['home']}]
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/chapters/dhp_ch*.json'))):
        c = json.load(open(f, encoding='utf-8')); t = c['title_pi']; n = c['chapter']
        base = t[:-len('vaggo')] if t.endswith('vaggo') else t
        for k, form in enumerate(dict.fromkeys([t, base + 'vagga', base])):
            out.append({'id': f'title.ch{n:02d}.{k}', 'kind': 'title', 'pali': form, 'refs': [f'ch{n:02d}']})
    for x in out: x['ipa'] = to_ipa(x['pali'])
    return out

def merge_extra(cands, files):
    """Add candidates of other texts. The same wording becomes one candidate with more refs."""
    import re, unicodedata
    key = lambda p: re.sub(r'[^a-z]', '', ''.join(c for c in unicodedata.normalize('NFD', p.lower()) if not unicodedata.combining(c)))
    by = {}
    for c in cands: by.setdefault(key(c['pali']), c)
    added = 0
    for f in files or []:
        if not os.path.exists(f): continue
        for x in json.load(open(f, encoding='utf-8')):
            k = key(x['pali'])
            if k in by:
                c = by[k]; c['refs'] = list(c.get('refs', [])) + [r for r in x['refs'] if r not in c.get('refs', [])]
            else:
                by[k] = x; cands.append(x); added += 1
    if files: print(f'candidates of other texts: {added} new')
    return cands

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cands', default=os.path.join(ROOT, 'asr/rec_test/candidates_partial.json'))
    ap.add_argument('--vocab', default=os.path.join(ROOT, 'asr/rec_test/accent/en_set01/emissions.npz'), help='phonemes of the model (vocab in an emissions.npz, or vocab.json)')
    ap.add_argument('--levels', default='2'); ap.add_argument('--bonus', type=float, default=2.0)
    ap.add_argument('--out', default=os.path.join(HERE, 'data', 'vs_data.json'))
    ap.add_argument('--no-titles', action='store_true', help='leave out the titles (for comparison)')
    ap.add_argument('--extra', nargs='*', default=[os.path.join(ROOT, 'asr/rec_test/candidates_dc.json')],
                    help='candidates of other texts (make_sutta_cands.py); --extra without a file adds none')
    a = ap.parse_args()
    if a.vocab.endswith('.npz'):
        import numpy as np; vocab = json.loads(str(np.load(a.vocab)['vocab']))
    else:
        vocab = json.load(open(a.vocab, encoding='utf-8'))
    cands = json.load(open(a.cands, encoding='utf-8'))
    if not a.no_titles: cands = cands + titles()
    cands = merge_extra(cands, a.extra)
    out = {'model': 'facebook/wav2vec2-xlsr-53-espeak-cv-ft', 'vocab_size': max(vocab.values()) + 1, 'bonus': a.bonus,
           'accents': ACCENTS, 'classes': {}, 'targets': {},
           'chapters': chapters(),
           'cands': [{'id': c['id'], 'pali': c['pali'], 'kind': c.get('kind', ''), 'refs': c.get('refs', [])} for c in cands]}
    for lv in [int(x) for x in a.levels.split(',')]:
        cls = Classes(vocab, lv)
        out['classes'][lv] = {'n': cls.n, 'member': cls.member.tolist(), 'names': cls.names}
        enc = lambda v: ''.join(chr(0x30 + t) for t in cls.target(v))
        rows = []
        for c in cands:
            tags = {}
            base = enc(c['ipa']); tags[base] = ['*']
            if lv >= 2:
                for acc in ACCENTS:
                    for v in variants(c['ipa'], lv, accents=(acc,)):
                        s = enc(v)
                        if s != base and acc not in tags.setdefault(s, []): tags[s].append(acc)
            rows.append([[s, ','.join(t)] for s, t in tags.items()])
        out['targets'][lv] = rows
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(out, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    nv = sum(len(r) for rows in out['targets'].values() for r in rows)
    print(f"{len(cands)} candidates, {nv} readings → {a.out} ({os.path.getsize(a.out)//1024} KB)")

if __name__ == '__main__':
    main()
