#!/usr/bin/env python3
"""Voice search in the languages of the site: speak your own language, find the passage.

Nothing is transcribed. The speech model gives the likely sounds of every moment; they are compared with
the sounds of the words and lines of the translations. A small table for each language (sounds/<lang>.json)
says how the model hears the sounds of that language. Only this table is trained, not the model.

  python3 asr/lang/lang_search.py emissions AUDIO_DIR     # run the model on <lang>_dhp_<NNN>.mp3, writes AUDIO_DIR/em/*.npz
  python3 asr/lang/lang_search.py evaluate AUDIO_DIR en   # accuracy; tested verses are never used for training
  python3 asr/lang/lang_search.py train AUDIO_DIR en ja   # writes sounds/<lang>.json
  python3 asr/lang/lang_search.py train AUDIO_DIR vi --learner   # a second table for learners, with <lang>-learner_dhp_<NNN>.npz
  python3 asr/lang/lang_search.py build en ja             # writes asr/web/data/lang/<lang>.json for the browser

"build" needs only the text data, so run it after changing a translation.
Needs: numpy, gcc (for ctc.c), espeakng-loader, phonemizer-fork, fugashi, unidic-lite, tltk, khmerphonemizer, laonlp;
for "emissions" also onnxruntime, ffmpeg and the model in asr/web/model/.
"""
import ctypes, glob, json, os, random, re, subprocess, sys, unicodedata
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..')); TOP = os.path.dirname(ROOT)
sys.path.insert(0, HERE)
load = lambda p: json.load(open(p, encoding='utf-8'))
VOCAB = load(os.path.join(HERE, 'vocab.json'))          # the 392 symbols of the model; the first is "nothing"
OFTEN, TERM = 0.5, 1.5      # small preference for words found in many places, and for key terms
WHOLE, PART = 1.0, 1.5     # small preference for whole clauses and single words; against pieces that begin or end with a word like "of"
OTHER = {'vi': 1}          # a second way to say a word (southern Vietnamese) counts a little less than the first
BONUS = {'vi': 2.6}         # reward for each sound that fits, so that short words do not always win; 2.0 in the other languages
SHORT = ('vi', 'th', 'lo', 'km', 'my')                  # languages with many words of one syllable

# ---- sounds ----
def simple(s):
    """A symbol without length, aspiration and tone."""
    s = unicodedata.normalize('NFD', s); s = 'ə' if s == 'ɜ' else re.sub(r'[0-9ːʰʱʲˤ^.:\["̪̥̩̝̞̆ɜˈˌ]', '', s)
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn' or c == '̃')
LIKE = {'ʈ':'t','ɖ':'d','ɗ':'d','ɓ':'b','ɳ':'n','ɭ':'l','ɡ':'g','ʋ':'v','ɾ':'r','ɹ':'r','ɽ':'r','ʁ':'r','ɻ':'r','ɐ':'a','ə':'a','ɑ':'a','ʌ':'a','æ':'a',
        'ɒ':'a','ɚ':'a','ɛ':'e','ɔ':'o','ɪ':'i','ʊ':'u','ᵻ':'i','ɯ':'u','ɨ':'i','ʉ':'u','y':'u','ɤ':'a','ø':'e','œ':'e','ɲ':'n','ŋ':'n','β':'b','ð':'d',
        'ɣ':'g','v':'b','w':'u','j':'i','ʃ':'s','ʂ':'s','ɕ':'s','ʑ':'z','ʒ':'z','dʒ':'z','dʑ':'z','ɟ':'z','tɕ':'tʃ','c':'tʃ','ts':'tʃ','θ':'s','z':'s',
        'x':'h','χ':'h','ħ':'h','ç':'h','ɸ':'f','ʎ':'l'}
def rough(s):
    s = ''.join(c for c in simple(s) if not unicodedata.combining(c)); return LIKE.get(s, s)

# ---- texts ----
# A text is a list of clauses, a clause a list of units, a unit a list of words (text, sounds, [other sounds], kind, base form).
# A unit is one word; in Japanese it is a phrase such as 渇愛は (a word with its particles).
def squash(q): return [x for i, x in enumerate(q) if not i or x != q[i - 1]]
def plain(l):
    """norm(text) -> units"""
    import g2p
    one = lambda q: squash([simple(p) or p for p in q])
    if l == 'ja': return lambda t: [[(w, one(q), [one(x) for x in more], k, (b[0], one(b[1])) if b else None) for w, q, more, k, b in u if q] for u in g2p.ja_units(t)]
    if l == 'vi': return lambda t: [[(w, one(q), g2p.vi_other(w, one(q)), '', None)] for w, q in g2p.words(l, t) if q]
    return lambda t: [[(w, one(q), [], '', None)] for w, q in g2p.words(l, t) if q]
def read_texts(l):
    """[(place, clauses)]; and single terms [(text, units, places, Pāli words)]"""
    cut = re.compile(r'[\.,;:!?。、！？;…៕។၊။]+|\s[—–]\s' + (r'|\s+' if l in ('th', 'lo', 'km') else ''))
    norm = plain(l); clean = lambda t: re.sub(r'[（(\[].*?[)）\]]', '', t); texts, extra, terms, key = [], {}, {}, set()
    def gloss(items, place):
        for g in items:
            for t in re.split(r'[;,、，/;]', clean(g.get(l, ''))):
                t = t.strip(' 〜~-…')
                if t: extra.setdefault(t, [set(), {}]); extra[t][0].add(place); extra[t][1][g['pi']] = 1
            if g.get('term'):
                terms.setdefault(g['term'], set()).add(place); key.update(t.strip(' 〜~-…') for t in re.split(r'[;,、，/;]', clean(g.get(l, ''))))
    def clauses(t):
        out, at, t = [], 0, clean(t)
        for m in list(cut.finditer(t)) + [None]:
            e = m.start() if m else len(t); u = [x for x in norm(t[at:e]) if x] if t[at:e].strip() else []
            if u: out.append((u, m[0].strip() if m else ''))
            at = m.end() if m else e
        return out
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/chapters/dhp_ch*.json'))):
        for v in load(f)['verses']: texts.append((v['id'], clauses(v['tr'].get(l, '')))); gloss(v['gloss'], v['id'])
    for s in load(os.path.join(TOP, 'dhammacakka/data/dhammacakka.json'))['sections']: texts.append((s['id'], clauses(s['tr'].get(l, '')))); gloss(s['gloss'], s['id'])
    # other lines shown on the pages: section titles, renderings in plain language, the three lines of the home page
    more, ui = [], load(os.path.join(TOP, 'ui.json'))['strings'][l]
    for s in load(os.path.join(TOP, 'dhammacakka/data/dhammacakka.json'))['sections']:
        for t in [s.get('title_' + l, '')] + [n['text'] for n in s['notes'] if n['type'] == 'plain' and n['lang'] == l]: more.append((s['id'], clauses(t)))
    more += [(p, clauses(ui.get(k, ''))) for k, p in (('tw_1', 'dc5'), ('tw_2', 'dc9'), ('tw_3', 'dc16'))]
    words, pali = [], []
    for t in load(os.path.join(TOP, 'glossary.json'))['terms']:
        if l in ('en', 'ja'):
            al = [a for a in t.get('aliases', []) if bool(re.match(r'[\x00-ɏ]+$', a)) == (l == 'en')]
            for x in re.split(r'[;,、]', clean(t[l])) + al:
                x = x.strip()
                if x: key.add(x); extra.setdefault(x, [set(), {}]); extra[x][0] |= terms.get(t['id'], set()); extra[x][1][t['pali']] = 1
        pali.append((t['pali'], terms.get(t['id'], set())))
    for t, (p, pi) in extra.items():
        u = [x for x in norm(t) if x]
        if p and u: words.append((t, u, p, list(pi)))
    return texts, more, words, pali, key

class Lang:
    def __init__(s, l):
        import g2p
        s.l = l; s.texts, more, words, pali, key = read_texts(l); s.at = dict(s.texts); s.texts = s.texts + [m for m in more if m[1]]
        toks = [w for _, cs in s.texts for u, _ in cs for x in u for w in x] + [w for _, u, _, _ in words for x in u for w in x]
        s.ph = [''] + sorted({p for w in toks for q in [w[1]] + w[2] + ([w[4][1]] if w[4] else []) for p in q}); s.ix = {p: i for i, p in enumerate(s.ph)}
        near = lambda q: [next((p for p in s.ph[1:] if p == simple(x)), None) or next((p for p in s.ph[1:] if rough(p) == rough(x)), None) for x in q]
        # words found in very many places (of, the, to ...): poor beginnings and endings
        n, df = len(s.texts), {}
        for _, cs in s.texts:
            for w in {w[0].lower() for u, _ in cs for x in u for w in x}: df[w] = df.get(w, 0) + 1
        common = lambda w: l != 'ja' and df.get(w.lower(), 0) > 0.07 * n
        sp = '' if l in ('ja', 'th', 'lo', 'km', 'my') else ' '
        cand, least = {}, 2 if l in SHORT else 3
        def add(units, places, prior, pi=(), text=None, word=False, term=False):
            ws = [w for u in units for w in u]; keys = [tuple(squash([p for w in ws for p in w[1]]))]
            for k in range(max((len(w[2]) for w in ws), default=0)): keys.append(tuple(squash([p for w in ws for p in (w[2][min(k, len(w[2]) - 1)] if w[2] else w[1])])))
            keys = [k for k in dict.fromkeys(keys) if least <= len(k) <= 90]
            if not keys: return
            text = text or sp.join(w[0] for w in ws); c = cand.setdefault(text, {'keys': {}, 'refs': {}, 'pi': {}, 'prior': prior, 'word': False, 'term': False})
            c['prior'] = max(c['prior'], prior); c['word'] |= word; c['term'] |= term
            for k in keys: c['keys'][k] = 1
            for x in places: c['refs'][x] = 1
            for x in pi: c['pi'][x] = 1
        for place, cs in s.texts:
            for u, _ in cs:
                add(u, [place], WHOLE)
                for k in (1, 2, 3):
                    for i in range(len(u) - k + 1):
                        g = u[i:i + k]; bad = common(g[0][0][0]) + common(g[-1][-1][0])
                        w1 = k == 1 and len(g[0]) == 1; add(g, [place], -PART * bad if bad else (WHOLE if w1 else 0), word=w1 and not bad)
                if l == 'ja':
                    for x in u:
                        j = next((i for i, w in enumerate(x) if w[3] in ('助詞', '助動詞')), len(x))
                        if 0 < j < len(x): add([x[:j]], [place], WHOLE, word=True)                                   # without particles
                        if j and x[j - 1][4]: add([x[:j - 1] + [(x[j - 1][4][0], x[j - 1][4][1], [], '', None)]], [place], WHOLE, word=True)   # dictionary form
        for t, u, places, pi in words: add(u, places, WHOLE, pi, t, word=True, term=t in key)
        for w, places in pali:                                                                      # Pāli key terms, said with the sounds of the language
            q = g2p.pali(l, w, near)
            if places and None not in q:
                q = [simple(x) or x for x in q]
                if all(x in s.ix for x in q): add([[(g2p.pali_text(l, w), squash(q), [], '', None)]], places, WHOLE, [w], word=True, term=True)
        cand = {t: c for t, c in cand.items() if len(c['refs']) <= 80 or c['pi']}
        # the same sounds: one entry with several spellings
        g = {}
        for t, c in cand.items(): g.setdefault(tuple(sorted(c['keys'])), []).append((t, c))
        s.cand = []
        for keys, L in g.items():
            L.sort(key=lambda x: -len(x[1]['refs']))
            s.cand.append({'text': [t for t, _ in L][:3], 'keys': list(keys), 'refs': {r: 1 for _, c in L for r in c['refs']}, 'pi': {p: 1 for _, c in L for p in c['pi']}, 'prior': max(c['prior'] for _, c in L), 'word': any(c['word'] for _, c in L), 'term': any(c['term'] for _, c in L)})
        s.pos = {k: c for c in s.cand for k in c['keys']}
        # first table, before training: symbols that sound alike
        P = len(s.ph); W = np.full((P, len(VOCAB)), 0.03 / P); W[0] += 0.02
        for j, sy in enumerate(VOCAB):
            if j == 0: W[:, 0] = 0.002 / P; W[0, 0] = 1; continue
            same = [i for i in range(1, P) if simple(s.ph[i]) == simple(sy)]; close = [i for i in range(1, P) if rough(s.ph[i]) == rough(sy)]
            if not close and len(simple(sy)) > 1: close = [i for i in range(1, P) if rough(s.ph[i]) in {rough(c) for c in simple(sy)}]
            for i in same: W[i, j] += 1
            for i in close: W[i, j] += .5
        s.W0 = W / W.sum(0)
    def data(s, W, W2=None):
        """The file for the browser."""
        num = lambda r: (r[:2] != 'dc', int(re.sub(r'\D', '', r))); code = lambda q: ''.join(chr(48 + s.ix[p]) for p in q)
        cands = [[' / '.join(c['text']), ' '.join(sorted(c['refs'], key=num)[:40]), ' '.join(code(k) for k in c['keys']), len(c['refs']), ' '.join(list(dict.fromkeys(w for x in c['pi'] for w in x.split() if w != '/'))[:4]), round(c['prior'] + (OFTEN * float(np.log2(len(c['refs']))) if c['word'] else 0) + (TERM if c['term'] else 0), 1)] for c in s.cand]
        sp = '' if s.l in ('ja', 'th', 'lo', 'km', 'my') else ' '; gap = ' ' if s.l != 'ja' else ''; texts = []
        for place, cs in s.texts:
            T, A, B = [], [], []
            for u, mark in cs:
                for i, x in enumerate(u):
                    T.append((sp if s.l != 'ja' else '').join(w[0] for w in x) + (mark + gap if i == len(u) - 1 else sp)); A.append(code(squash([p for w in x for p in w[1]]))); B.append(code(squash([p for w in x for p in (w[2][0] if w[2] else w[1])])))
            texts.append([place, T, ' '.join(A)] + ([' '.join(B)] if A != B else []))
        rows = lambda W: [[[i, round(float(W[i, j]), 4)] for i in range(len(s.ph)) if W[i, j] > 0.002] for j in range(len(VOCAB))]
        return {'lang': s.l, 'sounds': s.ph, 'bonus': BONUS.get(s.l, 2.0), 'other': OTHER.get(s.l, 0), 'table': rows(W), **({'learner': rows(W2)} if W2 is not None else {}), 'cands': cands, 'texts': texts}
    def words(s, place): return [w for u, _ in s.at[place] for x in u for w in x]
    def ids(s, ph): return np.array([s.ix[p] for p in ph], np.int32)
    def whole(s, place): return [p for w in s.words(place) for p in w[1]]
    def table(s, kind=''):
        d = load(os.path.join(HERE, 'sounds', s.l + kind + '.json')); W = s.W0.copy(); row = {p: i for i, p in enumerate(d['sounds'])}
        for i, p in enumerate(s.ph):
            if p in row: W[i] = np.array(d['table'][row[p]]) / 1000
        return W / W.sum(0)
    def train(s, em, W=None, rounds=6, keep=3.0):
        """Expectation maximisation: which sound was meant whenever the model gave a symbol?"""
        W = s.W0 if W is None else W
        for _ in range(rounds):
            N = np.zeros_like(W)
            for place, E in em:
                g, _ = s.align(E, s.whole(place), W)
                if g is not None: N += W * ((g / (E @ W.T + 1e-9)).T @ E)
            W = N + keep * s.W0; W /= W.sum(0)
        return W
    def align(s, E, ph, W):
        t = s.ids(ph); b = np.ascontiguousarray(E @ W.T) + 1e-9; g = np.zeros_like(b); at = np.zeros(len(t), np.int32)
        return (g, at) if C().fb(b, len(b), b.shape[1], t, len(t), g, at) > -1e8 else (None, None)

_c = None
def C():
    global _c
    if _c is None:
        so = os.path.join(HERE, 'ctc.so'); src = os.path.join(HERE, 'ctc.c')
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
            subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', src, '-o', so, '-lm'], check=True)
        _c = ctypes.CDLL(so); d, i = (np.ctypeslib.ndpointer(t, flags='C') for t in (np.float64, np.int32)); I = ctypes.c_int
        _c.fb.restype = ctypes.c_double; _c.fb.argtypes = [d, I, I, i, I, d, i]
    return _c

def read_em(folder, l):
    out = {}
    for f in sorted(glob.glob(os.path.join(folder, 'em', f'{l}_dhp_*.npz'))):
        q = np.load(f)['q'].astype(float); e = np.exp(-q / 12); e[q == 255] = 0; out['dhp%d' % int(f[-7:-4])] = e / e.sum(1, keepdims=True)
    if not out: sys.exit(f'no model output for {l} in {folder}/em (run "emissions" first)')
    return out

def emissions(folder):
    import onnxruntime as ort
    o = ort.SessionOptions(); o.intra_op_num_threads = 2
    s = ort.InferenceSession(os.path.join(ROOT, 'asr/web/model/phoneme_int8.onnx'), o, providers=['CPUExecutionProvider'])
    os.makedirs(os.path.join(folder, 'em'), exist_ok=True)
    for f in sorted(glob.glob(os.path.join(folder, '*_dhp_*.mp3'))):
        out = os.path.join(folder, 'em', os.path.basename(f)[:-4] + '.npz')
        if os.path.exists(out): continue
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ar', '16000', '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
        y = s.run(None, {s.get_inputs()[0].name: x[None]})[0]; q = np.clip(np.round(-y.reshape(-1, y.shape[-1]) * 12), 0, 255).astype(np.uint8); q[q > 200] = 255
        np.savez_compressed(out, q=q); print(out)

RUN = r"""
const fs=require('fs'),[,,vs,data,dir]=process.argv,VS=require(vs),D=JSON.parse(fs.readFileSync(data));
const out=JSON.parse(fs.readFileSync(dir+'/q.json')).map(m=>{const b=fs.readFileSync(dir+'/'+m.f),e=new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length));
  const t=Date.now(),r=VS.searchLang(D,e,m.T,{top:5});return {ms:Date.now()-t,r:r.map(x=>({text:x.text,refs:x.refs,sounds:x.sounds}))};});
fs.writeFileSync(dir+'/out.json',JSON.stringify(out));
"""
def ask(data, queries):
    """Search with the code of the website. queries: [model output, ...]"""
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        q = []
        for i, E in enumerate(queries): np.log(E + 1e-9).astype('<f4').tofile(f'{t}/{i}.f32'); q.append({'f': f'{i}.f32', 'T': len(E)})
        json.dump(q, open(t + '/q.json', 'w')); json.dump(data, open(t + '/d.json', 'w')); open(t + '/run.js', 'w').write(RUN)
        subprocess.run(['node', t + '/run.js', os.path.join(ROOT, 'asr/web/vs_score.js'), t + '/d.json', t], check=True); return json.load(open(t + '/out.json'))
def evaluate(folder, l, show=False):
    """Cut pieces out of the recordings and search for them. A hit: the words that were said; for lines, the right verse."""
    s = Lang(l); em = read_em(folder, l); more = read_em(folder, l + '-learner') if glob.glob(os.path.join(folder, 'em', l + '-learner_*')) else {}; vs = sorted(em); R, ms = {}, []; sep = ''; bare = lambda t: re.sub(r'[\s、。,.;:!?၊။។…]', '', t.lower())
    for k in range(3):
        test = vs[k::3]; keep = [(v, em[v]) for v in vs if v not in test]; W = s.train(keep); W2 = s.train(keep + [(v, E) for v, E in more.items() if v not in test]) if more else None; rng = random.Random(k); Q = []
        for v in test:
            ph = s.whole(v); _, at = s.align(em[v], ph, W); T = len(em[v]); n = 0; cl = []
            if at is None: continue
            for u, _ in s.at[v]:
                c = []
                for x in u: m = sum(len(w[1]) for w in x); c.append((n, n + m, sep.join(w[0] for w in x))); n += m
                cl.append(c)
            words_at = [w for c in cl for w in c]; said_text = lambda a, b: bare(''.join(w[2] for w in words_at if a <= w[0] and w[1] <= b))
            pick = lambda x, m: rng.sample(x, min(m, len(x))); long = 3 if l in SHORT else 4; best = {t for c in s.cand if c['prior'] > 0 for t in c['text']}
            P = [('line', c[0][0], c[-1][1]) for c in pick([c for c in cl if len(c) > 2 or l == 'ja'], 3)]
            P += [('lines', cl[i][0][0], cl[i + j][-1][1]) for i, j in pick([(i, j) for j in (1, 2) for i in range(len(cl) - j)], 3)]
            P += [('phrase', c[i][0], c[i + 1 + (l != 'ja')][1]) for c, i in pick([(c, i) for c in cl for i in range(len(c) - 1 - (l != 'ja'))], 3)]
            P += [('word', a, b) for a, b, t in pick([x for c in cl for x in c if x[1] - x[0] >= long and x[2] in best], 4)]
            for kind, a, b in P:
                x = 0 if a == 0 else (at[a - 1] + at[a] + 1) // 2; y = T if b >= len(at) else (at[b - 1] + at[b] + 1) // 2 + 1
                if y - x > b - a: Q.append((kind, v, (''.join(squash(ph[a:b])), said_text(a, b)), em[v][x:y]))
        for (kind, v, said, _), o in zip(Q, ask(s.data(W, W2), [q[3] for q in Q])):
            ms.append(o['ms']); r = next((i + 1 for i, x in enumerate(o['r']) if any(z == said[0] for z in x['sounds']) or (kind[:4] == 'line' and v in x['refs'] or said[1] == bare(x['text']) or kind == 'phrase' and v in x['refs'] and said[1] in bare(x['text']))), 9); R.setdefault(kind, []).append(r)
            if show and r > 1: print('  ', kind, v, said, r, [x['text'] for x in o['r'][:3]])
    pc = lambda k, m: f'{100 * np.mean(np.array(R[k]) <= m):.0f}%'
    print(f'| {l} | {len(s.cand)} | ' + ' | '.join(f'{pc(k, 1)} / {pc(k, 5)}' for k in ('line', 'lines', 'phrase', 'word')) + f' | {np.mean(ms):.0f} ms', flush=True)

def train(folder, l, kind=''):
    s = Lang(l); em = list(read_em(folder, l).items()) + (list(read_em(folder, l + '-learner').items()) if kind else []); W = s.train(em); os.makedirs(os.path.join(HERE, 'sounds'), exist_ok=True)
    rows = ',\n'.join('  ' + json.dumps([round(float(x) * 1000, 1) if x > 5e-5 else 0 for x in r]).replace('.0,', ',').replace(' ', '') for r in W)
    open(os.path.join(HERE, 'sounds', l + kind + '.json'), 'w', encoding='utf-8').write('{"sounds": ' + json.dumps(s.ph, ensure_ascii=False) + ',\n "table": [\n' + rows + '\n ]}\n')
    print(l + kind, 'trained on', len(em), 'recordings')

def build(l):
    s = Lang(l); out = os.path.join(ROOT, 'asr/web/data/lang', l + '.json'); os.makedirs(os.path.dirname(out), exist_ok=True)
    d = s.data(s.table(), s.table('_learner') if os.path.exists(os.path.join(HERE, 'sounds', l + '_learner.json')) else None)
    json.dump(d, open(out, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f'{l}: {len(d["cands"])} words, phrases and lines ({os.path.getsize(out) // 1024} KB)', flush=True)

if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] not in ('emissions', 'evaluate', 'train', 'build'): sys.exit(__doc__)
    if a[0] == 'emissions': emissions(a[1])
    elif a[0] == 'build':
        for l in a[1:] or [x['code'] for x in load(os.path.join(TOP, 'languages.json'))['languages']]: build(l)
    else:
        if a[-1] == '--show': a.pop(); [evaluate(a[1], l, True) for l in a[2:]]; sys.exit()
        learner = a[-1] == '--learner' and bool(a.pop())
        for l in a[2:]: evaluate(a[1], l) if a[0] == 'evaluate' else train(a[1], l, '_learner' if learner else '')
