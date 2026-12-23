#!/usr/bin/env python3
"""Score recordings by searching for them with the phoneme model.

  python3 asr/scripts/score_rec.py asr/rec_test/set01/take1
  (items.json is read from the folder above the take, or give --items)

How it works
- The model facebook/wav2vec2-xlsr-53-espeak-cv-ft (Apache-2.0) gives the likely phonemes for every moment.
- For every candidate (candidates.json: 888 lines and the glossary terms) the CTC probability of its phonemes is computed.
  The best one is the search result. It is a hit if it is the right verse or term.
- Tolerance (--levels): 0 strict; 1 ignores aspiration, retroflex sounds and kinds of r;
  2 also ignores vowel length, l/r, kinds of nasals and v/b. The website uses 2.
- Output in the take folder: report.csv (place, best candidates, sounds heard), summary.json, emissions.npz (model output).

Needs: pip install torch transformers huggingface_hub numpy (the first run downloads a model of about 1.3 GB)
"""
import argparse, csv, json, os, sys, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
MODEL = 'facebook/wav2vec2-xlsr-53-espeak-cv-ft'
SPECIAL = {'<pad>', '<s>', '</s>', '<unk>', '|', ' '}
MODS = 'ːʰʱ'

def canon(sym, level):
    s = sym
    if level >= 1:
        s = s.replace('ʰ', '').replace('ʱ', '')
        s = {'ʈ': 't', 'ɖ': 'd', 'ɳ': 'n', 'ɭ': 'l', 'ɡ': 'g', 'ʋ': 'v', 'ɾ': 'r', 'ɹ': 'r', 'ɽ': 'r',
             'ɐ': 'a', 'ə': 'a', 'ä': 'a', 'ɑ': 'a', 'ʌ': 'a', 'ɛ': 'e', 'ɔ': 'o', 'ɪ': 'i', 'ʊ': 'u',
             'y': 'u', 'ø': 'u', 'ɯ': 'u', 'ʉ': 'u', 'ç': 'h', 'x': 'h'}.get(s, s)   # Japanese u and hi
        s = s.replace('ʈ', 't').replace('ɖ', 'd')
    if level >= 2:
        s = s.replace('ː', '')
        s = {'l': 'r', 'ŋ': 'n', 'ɲ': 'n', 'm̩': 'm', 'v': 'b', 'w': 'b', 'β': 'b', 'ʃ': 's', 'tʃ': 'tʃ'}.get(s, s)
    return s

VOICELESS = {'p', 'pʰ', 't', 'tʰ', 'ʈ', 'ʈʰ', 'k', 'kʰ', 'tʃ', 'tʃʰ', 's', 'h'}

# How speakers of each language tend to read Pāli. Added as extra readings of the candidates at level 2.
ACCENT_SUB = {
    # English: c as in English (s before i and e, otherwise k), ñ as n, th as θ, jh as j
    'en': [('tʃ', lambda nxt: 's' if nxt and nxt[0] in 'ie' else 'k'), ('ɲ', 'n'), ('tʰ', 'θ'), ('dʒʱ', 'dʒ')],
    # Thai: voiced stops become voiceless (g→k, d→t, b→p, j→tʃ), v as w
    # Vietnamese: y as z (northern d), k as g, ñ as n, bh as f (ph), dh as th
    'vi': [('j', 'z'), ('k', 'ɡ'), ('ɲ', 'n'), ('bʱ', 'f'), ('dʱ', 'tʰ')],
    # Burmese: s as θ, r as j, c and ch as s, j as z, voiced aspirates without aspiration, v as w
    'my': [('s', 'θ'), ('r', 'j'), ('tʃ', 's'), ('tʃʰ', 's'), ('dʒ', 'z'), ('dʒʱ', 'z'), ('bʱ', 'b'), ('dʱ', 'd'), ('ɡʱ', 'ɡ'),
           ('ɖʱ', 'ɖ'), ('ʋ', 'w')],
    # Burmese, second form: θ heard as t. Added together with "my"
    'my_t': [('s', 't'), ('r', 'j'), ('tʃ', 's'), ('tʃʰ', 's'), ('dʒ', 'z'), ('dʒʱ', 'z'), ('bʱ', 'b'), ('dʱ', 'd'), ('ɡʱ', 'ɡ'),
             ('ɖʱ', 'ɖ'), ('ʋ', 'w')],
    # Sinhala: aspirates often without aspiration, v as w
    'si': [('kʰ', 'k'), ('ɡʱ', 'ɡ'), ('tʃʰ', 'tʃ'), ('dʒʱ', 'dʒ'), ('ʈʰ', 'ʈ'), ('ɖʱ', 'ɖ'), ('tʰ', 't'), ('dʱ', 'd'),
           ('pʰ', 'p'), ('bʱ', 'b'), ('ʋ', 'w')],
    # Lao: g→kʰ, d→tʰ, b→pʰ, j and ch→s, r as l, v as w
    'lo': [('ɡ', 'kʰ'), ('ɡʱ', 'kʰ'), ('d', 'tʰ'), ('dʱ', 'tʰ'), ('ɖ', 'tʰ'), ('ɖʱ', 'tʰ'), ('b', 'pʰ'), ('bʱ', 'pʰ'),
           ('dʒ', 's'), ('dʒʱ', 's'), ('tʃʰ', 's'), ('r', 'l'), ('ʋ', 'w')],
    # Swahili: th as θ, dh as ð, other aspirates without aspiration, ñ as n
    'sw': [('tʰ', 'θ'), ('ʈʰ', 'θ'), ('dʱ', 'ð'), ('ɖʱ', 'ð'), ('kʰ', 'k'), ('ɡʱ', 'ɡ'), ('pʰ', 'p'), ('bʱ', 'b'),
           ('tʃʰ', 'tʃ'), ('dʒʱ', 'dʒ'), ('ʋ', 'v'), ('ɲ', 'n')],
    # Swahili, second form: c as s or ts. Added together with "sw"
    'sw_s': [('tʰ', 'θ'), ('ʈʰ', 'θ'), ('dʱ', 'ð'), ('ɖʱ', 'ð'), ('kʰ', 'k'), ('ɡʱ', 'ɡ'), ('pʰ', 'p'), ('bʱ', 'b'),
             ('tʃ', 's'), ('tʃʰ', 's'), ('dʒʱ', 'dʒ'), ('ʋ', 'v'), ('ɲ', 'n')],
    # French: u→y, h silent, ch→ʃ, j→ʒ, c→s before e and i otherwise k, ph→f, r→ʁ, no aspiration
    'fr': [('u', 'y'), ('uː', 'y'), ('h', ''), ('tʃ', lambda nxt: 's' if nxt and nxt[0] in 'ie' else 'k'), ('tʃʰ', 'ʃ'), ('dʒ', 'ʒ'),
           ('dʒʱ', 'ʒ'), ('pʰ', 'f'), ('kʰ', 'k'), ('ɡʱ', 'ɡ'), ('tʰ', 't'), ('dʱ', 'd'), ('ʈʰ', 't'), ('ɖʱ', 'd'), ('bʱ', 'b'),
           ('r', 'ʁ'), ('ʋ', 'v'), ('ɲ', 'n')],
    'th': [('ɡ', 'k'), ('ɡʱ', 'kʰ'), ('d', 't'), ('dʱ', 'tʰ'), ('b', 'p'), ('bʱ', 'pʰ'), ('dʒ', 'tʃ'), ('dʒʱ', 'tʃʰ'), ('ʋ', 'w')],
}

def accent_variant(ipa, acc):
    rules = dict(ACCENT_SUB[acc]); out = []
    for k, u in enumerate(ipa):
        r = rules.get(u)
        if r is None: out.append(u)
        elif callable(r): out.append(r(ipa[k + 1] if k + 1 < len(ipa) else None))
        else: out.append(r)
    return out

def variants(ipa, level, limit=8, accents=('ja',)):
    """Add the reading habits as extra forms (level 2 only). For Japanese:
    - i and u between voiceless consonants may disappear (sudesitaṃ → sudeshta)
    - ṃ at the end or before a consonant may be n or m"""
    out = [list(ipa)]
    if level < 2: return out
    accents = tuple(accents) + (('my_t',) if 'my' in accents else ()) + (('sw_s',) if 'sw' in accents else ())   # my and sw have two forms each
    out += [accent_variant(ipa, acc) for acc in accents if acc in ACCENT_SUB]
    if 'ja' not in accents:
        return [list(v) for v in dict.fromkeys(tuple(v) for v in out)][:limit]
    idx = [k for k in range(1, len(ipa) - 1) if ipa[k] in ('i', 'u') and ipa[k - 1] in VOICELESS and ipa[k + 1] in VOICELESS]
    base = list(out)
    for k in idx[:3]:
        out += [v[:k] + [None] + v[k + 1:] for v in out if len(v) == len(ipa)]
    out = [[x for x in v if x is not None] for v in out]
    more = []
    for v in out:
        if v and v[-1] == 'ŋ': more.append(v[:-1] + ['m'])
    seen, res = set(), []
    for v in out + more:
        t = tuple(v)
        if t not in seen: seen.add(t); res.append(v)
    return res[:limit]

FALLBACK = {'ɡ': ['g'], 'ʋ': ['v', 'w'], 'r': ['ɾ', 'ɹ'], 'tʃ': ['t', 'ʃ'], 'dʒ': ['d', 'ʒ'], 'ɲ': ['n', 'j'],
            'ɳ': ['n'], 'ʈ': ['t'], 'ɖ': ['d'], 'ɭ': ['l'], 'j': ['i']}

class Classes:
    """Groups the phonemes of the model that count as the same at a tolerance level."""
    def __init__(self, vocab, level):
        self.level = level
        self.blank = vocab.get('<pad>', 0)
        names = sorted({canon(t, level) for t in vocab if t not in SPECIAL})
        self.idx = {n: i + 1 for i, n in enumerate(names)}        # 0 is blank
        self.n = len(names) + 2                                    # the last one collects the special symbols
        self.member = np.full(len(vocab), self.n - 1)
        for t, i in vocab.items():
            if i == self.blank: self.member[i] = 0
            elif t not in SPECIAL: self.member[i] = self.idx[canon(t, level)]
        self.names = ['_'] + names + ['?']

    def merge(self, logp):  # logp: (T, V) → (T, n)
        out = np.full((logp.shape[0], self.n), -1e9, dtype=np.float32)
        for c in range(self.n):
            cols = np.where(self.member == c)[0]
            if len(cols):
                m = logp[:, cols].max(1, keepdims=True)
                out[:, c] = (m + np.log(np.exp(logp[:, cols] - m).sum(1, keepdims=True)))[:, 0]
        return out

    def target(self, ipa):
        ids = []
        for u in ipa:
            for v in self.expand(u):
                c = canon(v, self.level)
                if c in self.idx: ids.append(self.idx[c])
        return ids

    def expand(self, u):
        c = canon(u, self.level)
        if c in self.idx or u in self.idx: return [u]
        base = u.rstrip(MODS); mods = [m for m in u[len(base):] if canon(m, self.level) in self.idx]
        if canon(base, self.level) in self.idx: return [base] + mods
        for f in FALLBACK.get(base, []):
            if canon(f, self.level) in self.idx: return [f] + mods
        if len(base) > 1: return [x for ch in base for x in self.expand(ch)]
        return []

def ctc_scores(logp, targets, blank=0, norm='none', bonus=0.0):
    """Score of each candidate (higher fits better). norm='none': the probability itself, fair for one recording;
    norm='len': divided by the number of sounds, which favours long candidates."""
    import torch, torch.nn.functional as F
    lp = torch.from_numpy(logp).log_softmax(-1)  # normalize again after grouping
    T = lp.shape[0]; out = []
    for k in range(0, len(targets), 128):
        chunk = targets[k:k + 128]
        L = [max(len(t), 1) for t in chunk]
        tg = torch.tensor([x for t in chunk for x in (t or [blank + 1])])
        loss = F.ctc_loss(lp.unsqueeze(1).expand(T, len(chunk), lp.shape[1]), tg,
                          torch.full((len(chunk),), T, dtype=torch.long), torch.tensor(L),
                          blank=blank, reduction='none', zero_infinity=False)
        out += [(-l / (n if norm == 'len' else 1) + bonus * n) if np.isfinite(l) else -1e9 for l, n in zip(loss.tolist(), L)]
    return np.array(out)

def greedy(logp, cls):
    best = logp.argmax(1); s, prev = [], -1
    for b in best:
        if b != prev and b != 0: s.append(cls.names[b])
        prev = b
    return ' '.join(s)

def group(cid):  # a hit is the same verse (any line) or the same term (any form)
    p = cid.split('.')
    if cid.startswith('term.'): return '.'.join(p[:2])
    if cid.startswith('dhp'): return p[0]
    return cid                                  # words and phrases are compared by their text

def textkey(pali):  # text without diacritics and punctuation; equal texts count as the same
    import unicodedata, re
    t = unicodedata.normalize('NFD', pali.lower())
    return re.sub(r'[^a-z]', '', ''.join(c for c in t if not unicodedata.combining(c)))

def read_wav(p):
    with wave.open(p) as w:
        assert w.getframerate() == 16000 and w.getnchannels() == 1, p
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('take'); ap.add_argument('--items'); ap.add_argument('--levels', default='0,1,2')
    ap.add_argument('--model', default=MODEL); ap.add_argument('--top', type=int, default=5)
    ap.add_argument('--norm', default='none', choices=['none', 'len'], help='how the score is computed (default none)')
    ap.add_argument('--bonus', type=float, default=2.0, help='points added per sound, so that short candidates are not favoured')
    ap.add_argument('--accent', default='ja', help='reading styles, separated by commas: ja,en,th,vi,si,my,lo,sw,fr')
    ap.add_argument('--from-cache', action='store_true', help='score again from the saved emissions.npz (no model needed)')
    ap.add_argument('--cands', help='candidate list (default asr/rec_test/candidates.json; for words and phrases candidates_partial.json)')
    a = ap.parse_args()
    import torch
    items = json.load(open(a.items or os.path.join(os.path.dirname(os.path.abspath(a.take)), 'items.json'), encoding='utf-8'))
    segs = json.load(open(os.path.join(a.take, 'segments.json')))['segments']
    if len(segs) != len(items):
        sys.exit(f'{len(segs)} recordings but {len(items)} items; check the result of segment.py')
    cands = json.load(open(a.cands or os.path.join(ROOT, 'asr/rec_test/candidates.json'), encoding='utf-8'))
    print(f'{len(cands)} candidates; a few seconds per item')
    cache = os.path.join(a.take, 'emissions.npz')
    if a.from_cache:
        z = np.load(cache, allow_pickle=False)
        vocab = json.loads(str(z['vocab'])); emis = [z[f'e{k}'] for k in range(len(segs))]
    else:
        from transformers import AutoModelForCTC, Wav2Vec2FeatureExtractor
        from huggingface_hub import hf_hub_download
        vocab = json.load(open(hf_hub_download(a.model, 'vocab.json')))
        fe = Wav2Vec2FeatureExtractor.from_pretrained(a.model)
        model = AutoModelForCTC.from_pretrained(a.model).eval()
        torch.set_num_threads(max(1, os.cpu_count() or 1))
        emis = []
        for s in segs:
            x = read_wav(os.path.join(a.take, s['file']))
            with torch.no_grad():
                lg = model(fe(x, sampling_rate=16000, return_tensors='pt').input_values).logits[0]
            emis.append(lg.log_softmax(-1).numpy().astype(np.float16))
        np.savez_compressed(cache, vocab=json.dumps(vocab, ensure_ascii=False), **{f'e{k}': e for k, e in enumerate(emis)})
    emis = [e.astype(np.float32) for e in emis]
    levels = [int(v) for v in a.levels.split(',')]
    summary = {'take': os.path.relpath(os.path.abspath(a.take), os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))), 'model': a.model, 'norm': a.norm, 'bonus': a.bonus, 'n': len(items), 'candidates': len(cands), 'levels': {}}
    rows = []
    for lv in levels:
        cls = Classes(vocab, lv)
        targets, owner = [], []
        for ci, c in enumerate(cands):
            for v in variants(c['ipa'], lv, accents=tuple(a.accent.split(','))):
                targets.append(cls.target(v)); owner.append(ci)
        owner = np.array(owner)
        set_ids = {it['id'] for it in items}
        hit1 = hit5 = hit_set = 0
        for it, e in zip(items, emis):
            m = cls.merge(e); raw = ctc_scores(m, targets, norm=a.norm, bonus=a.bonus)
            sc = np.full(len(cands), -1e9); np.maximum.at(sc, owner, raw)
            order = np.argsort(-sc)
            g, tk = group(it['id']), textkey(it['pali'])
            r = next((k + 1 for k, i in enumerate(order) if group(cands[i]['id']) == g or textkey(cands[i]['pali']) == tk), 9999)
            in_set = [i for i in order if cands[i]['id'] in set_ids]
            hit1 += r == 1; hit5 += r <= a.top
            hit_set += group(cands[in_set[0]]['id']) == g or textkey(cands[in_set[0]]['pali']) == tk
            rows.append({'level': lv, 'no': it['no'], 'expected': it['id'], 'romaji': it['romaji'], 'rank': r,
                         'top': ' / '.join(f"{cands[i]['pali']}:{sc[i]:.2f}" for i in order[:a.top]),
                         'top1_refs': ' '.join(cands[order[0]].get('refs', [])[:8]),
                         'heard': greedy(m, cls), 'expected_phones': ' '.join(cls.names[t] for t in cls.target(it['ipa']))})
        n = len(items)
        summary['levels'][lv] = {'top1_all': round(hit1 / n, 3), f'top{a.top}_all': round(hit5 / n, 3), 'top1_within_set': round(hit_set / n, 3)}
        print(f'level {lv}: first among all {hit1}/{n}  in the top {a.top} {hit5}/{n}  first within the set {hit_set}/{n}')
    with open(os.path.join(a.take, 'report.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    json.dump(summary, open(os.path.join(a.take, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('->', os.path.join(a.take, 'report.csv'))

if __name__ == '__main__':
    main()
