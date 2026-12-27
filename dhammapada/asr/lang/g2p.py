"""Text in the languages of the site -> words with their sounds (phonemes).

  words('en', 'All fear death') -> [('All', ['ɔː','l']), ('fear', [...]), ...]

English, Spanish, French, Swahili, Vietnamese, Sinhala, Swedish: espeak-ng. Japanese: fugashi with unidic-lite, compared with pyopenjtalk-plus.
Thai: tltk. Khmer: khmerphonemizer. Lao and Burmese: the rules below, from spelling to sound.
Tones and vowel length are not used by the search, so they are left out.
"""
import functools, json, os, re, sys, unicodedata
import espeakng_loader
from phonemizer.backend import EspeakBackend
from phonemizer.backend.espeak.wrapper import EspeakWrapper
from phonemizer.separator import Separator
EspeakWrapper.set_library(espeakng_loader.get_library_path()); EspeakWrapper.set_data_path(espeakng_loader.get_data_path())
SEP=Separator(phone=' ',word=' | '); ES=dict(en='en-us',es='es',fr='fr-fr',sw='sw',vi='vi',si='si',my='my',th='th',sv='sv')
@functools.lru_cache(None)
def be(l): return EspeakBackend(ES[l],language_switch='remove-flags',with_stress=False)
PUN=re.compile(r'[\.,;:!?。、！？「」『』（）()“”"«»…។៕၊။|—–\-\u200b]+')
def esp(l,words):
    o=be(l).phonemize(words,separator=SEP,strip=True)
    return [[p for p in x.replace('|',' ').split()] for x in o]
K={}   # katakana -> sounds
def kana():
    rows={'':'アイウエオ','k':'カキクケコ','s':'サシスセソ','t':'タチツテト','n':'ナニヌネノ','h':'ハヒフヘホ','m':'マミムメモ','r':'ラリルレロ','ɡ':'ガギグゲゴ','z':'ザジズゼゾ','d':'ダヂヅデド','b':'バビブベボ','p':'パピプペポ'}
    for c,r in rows.items():
        for v,k in zip('aiɯeo',r): K[k]=[x for x in (c,v) if x]
    K.update({'シ':['ʃ','i'],'チ':['tʃ','i'],'ツ':['ts','ɯ'],'フ':['f','ɯ'],'ジ':['dʒ','i'],'ヂ':['dʒ','i'],'ヅ':['z','ɯ'],'ヤ':['j','a'],'ユ':['j','ɯ'],'ヨ':['j','o'],'ワ':['w','a'],'ヲ':['o'],'ン':['n'],'ヴ':['b','ɯ']})
kana(); SM={'ャ':'a','ュ':'ɯ','ョ':'o','ァ':'a','ィ':'i','ゥ':'ɯ','ェ':'e','ォ':'o'}
def kana2(s):
    o=[]
    for ch in s:
        if ch in SM and o:
            b=o.pop(); 
            if ch in 'ャュョ' and o and o[-1] not in('ʃ','tʃ','dʒ'): o.append('j')
            o.append(SM[ch])
        elif ch in K: o+=K[ch]
        if len(o)>1 and o[-1]==o[-2]: o.pop()   # long vowels: length is not told apart
        # ー and ッ: length is not told apart at level 2
    return o
# ---- Japanese: two reading engines, and the readings fixed for the audio of this site ----
@functools.lru_cache(None)
def tg():
    import fugashi; return fugashi.Tagger()
KANJI = re.compile('[々一-鿿]+')
to_kata = lambda k: ''.join(chr(ord(c) + 96) if 'ぁ' <= c <= 'ゖ' else c for c in unicodedata.normalize('NFKC', k))
long_vowel = lambda k: re.sub('(?<=[オコソトノホモヨロゴゾドボポョュウクスツヌフムユルグズブプ])ウ', 'ー', k)
ALSO = {'眼': 'ゲン', '慧': 'ケー', '明': 'メー', '生': 'ショー'}   # other readings that people use
@functools.lru_cache(None)
def fixed():
    """[(pattern, reading)] from the lists used for the audio; the longest pattern comes first."""
    top = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')); L = []
    for p in ('dhammacakka/scripts/tts_readings_dc.json', 'dhammapada/scripts/tts_readings.json'):
        L += json.load(open(os.path.join(top, p), encoding='utf-8'))['ja']
    long = long_vowel
    return [(re.compile(a), long(to_kata(r))) for a, r in L]
def runs(t):
    """{(start, end): reading} for the groups of kanji whose reading is fixed"""
    out = {}
    for pat, r in fixed():
        for m in pat.finditer(t):
            parts = re.split('([々一-鿿]+)', m[0]); k = re.fullmatch(''.join('(.+?)' if KANJI.fullmatch(x) else re.escape(long_vowel(to_kata(x))) for x in parts), r)
            if not k: continue
            at, i = m.start(), 1
            for x in parts:
                if KANJI.fullmatch(x):
                    if not any(a < at + len(x) and at < b for a, b in out): out[at, at + len(x)] = k[i]
                    i += 1
                at += len(x)
    return out
CONTENT = ('名詞', '動詞', '形容詞', '副詞', '代名詞', '形状詞', '連体詞', '接頭辞', '感動詞', '接続詞')
def ja_units(t):
    """Phrases (bunsetsu) of a text: [[(text, sounds, [other sounds], part of speech, base form or None), ...], ...]"""
    import pyopenjtalk
    fix, toks, pos = runs(t), [], 0
    for w in tg()(t):
        i = t.index(w.surface, pos); pos = i + len(w.surface); f = w.feature
        if f.pos1 in ('補助記号', '記号', '空白'): continue
        toks.append([i, pos, w.surface, to_kata(getattr(f, 'pron', None) or getattr(f, 'kana', None) or w.surface), f.pos1, f.pos2, (f.orthBase, to_kata(f.pronBase or '')) if f.pos1 in ('動詞', '形容詞') else None])
    # second engine: readings by position
    second, pos = [], 0
    for d in pyopenjtalk.run_frontend(t):
        x = d['string']; n = unicodedata.normalize('NFKC', x); i = unicodedata.normalize('NFKC', t).find(n, pos) if len(unicodedata.normalize('NFKC', t)) == len(t) else -1
        if i < 0: second = []; break
        second.append((i, i + len(n), to_kata(d['pron'].replace('’', '')))); pos = i + len(n)
    out, k = [], 0
    while k < len(toks):
        a, b, sf, rd, p1, p2, base = toks[k]; hit = [(x, y) for x, y in fix if x < b and a < y]
        while hit and max(y for _, y in hit) > b and k + 1 < len(toks):          # a fixed reading over several words: join them
            k += 1; b = toks[k][1]; rd += toks[k][3]; sf = t[a:b]; base = None
        alt = None; x = [s for s in second if a <= s[0] and s[1] <= b]
        if x and x[0][0] == a and x[-1][1] == b and all(x[i][1] == x[i + 1][0] for i in range(len(x) - 1)): alt = ''.join(s[2] for s in x)
        if hit and all(x >= a and y <= b for x, y in hit):
            r, at = '', a
            for x, y in sorted(hit): r += to_kata(t[at:x]) + fix[x, y]; at = y
            r += to_kata(t[at:b])
            if not KANJI.search(r): alt = rd if alt is None or kana2(alt) == kana2(r) else alt; rd = r
        elif alt and p1 in ('形容詞', '副詞', '動詞') and kana2(alt) != kana2(rd): rd, alt = alt, rd   # this engine is better with verbs and adjectives
        q = kana2(rd); more = [x for x in (kana2(k) for k in (alt, ALSO.get(sf)) if k) if x and x != q]
        tok = (sf, q, more, p1, (base[0], kana2(base[1])) if base and base[1] and base[0] != sf else None)
        head = p1 in CONTENT and p2 != '非自立可能' or (p1 in CONTENT and (not out or out[-1][-1][3] not in ('助詞', '動詞')))
        if not out or (head and out[-1][-1][3] != '接頭辞' and not (p1 == '名詞' and out[-1][-1][3] == '名詞' and toks[k - 1][1] == a)): out.append([tok])
        else: out[-1].append(tok)
        k += 1
    return [u for u in out if any(q for _, q, *_ in u)]
def ja(t): return [(w, q) for u in ja_units(t) for w, q, *_ in u]
def pali_text(l, w):
    if l != 'ja': return w
    import pali_kana; return pali_kana.to_kana(w)
def pali(l, w, have):
    """A Pāli word as a speaker of the language would say it, in sounds that the language has."""
    top = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    for d in ('scripts', 'asr/scripts'):
        if os.path.join(top, d) not in sys.path: sys.path.append(os.path.join(top, d))
    if l == 'ja': return kana2(pali_text(l, w))
    import pali_phon; return have(pali_phon.to_ipa(w))

# ---- Lao: the spelling is close to the sound; one pattern per vowel ----
LC=dict(zip('ກຂຄງຈສຊຍດຕຖທນບປຜຝພຟມຢຣລວຫອຮຽ','k kʰ kʰ ŋ tʃ s s ɲ d t tʰ tʰ n b p pʰ f pʰ f m j r l w h  h ia'.replace('h  h','h _ h').split()))
def lo(w):
    w=unicodedata.normalize('NFC',w); w=re.sub('[່້໊໋໌]','',w).replace('ໍາ','ຳ').replace('ຫຼ','ລ').replace('ໜ','ນ').replace('ໝ','ມ')
    w=re.sub('ຫ(?=[ງຍນມລວຣ][ະາິີຶືຸູັົຽອຳ])','',w); w=re.sub('(?<=[ເແໂໃໄ])ຫ(?=[ງຍນມລວ])','',w)
    C='[ກຂຄງຈສຊຍດຕຖທນບປຜຝພຟມຢຣລວຫອຮ]'; F='[ກງຍດນບມວລຣສຕປທ]'
    pats=[('ເ(C)ົາ','aw'),('ເ(C)ັ(F)','eF'),('ເ(C)ິ(F)','ɤF'),('ເ(C)ີ(F)?','ɤF'),('ເ(C)ຶອ(F)?','ɯaF'),('ເ(C)ືອ(F)?','ɯaF'),('ເ(C)ຍ','ia'),('ເ(C)ັຍ','ia'),('ເ(C)າະ','o'),('ເ(C)ະ','e'),('ເ(C)(F)?(?![ະາິີຶືຸູັົຳຽ])','eF'),
     ('ແ(C)ະ','ɛ'),('ແ(C)ັ(F)','ɛF'),('ແ(C)(F)?(?![ະາິີຶືຸູັົຳຽ])','ɛF'),('ໂ(C)ະ','o'),('ໂ(C)(F)?(?![ະາິີຶືຸູັົຳຽ])','oF'),('[ໃໄ](C)','aj'),
     ('(C)ຳ','am'),('(C)ັວະ','ua'),('(C)ົວ','ua'),('(C)ັ(F)','aF'),('(C)ົ(F)','oF'),('(C)ະ','a'),('(C)າ(F)?(?![ະາິີຶືຸູັົຳຽ])','aF'),('(C)ິ(F)?(?![ະາິີຶືຸູັົຳຽ])','iF'),('(C)ີ(F)?(?![ະາິີຶືຸູັົຳຽ])','iF'),
     ('(C)[ຶື](F)?(?![ະາິີຶືຸູັົຳຽ])','ɯF'),('(C)[ຸູ](F)?(?![ະາິີຶືຸູັົຳຽ])','uF'),('(C)ໍ','ɔ'),('(C)ຽ(F)','iaF'),('(C)ວ(F)','uaF'),('(C)ອ(F)?(?![ະາິີຶືຸູັົຳຽ])','ɔF'),('(C)','a')]
    fin={'ກ':'k','ງ':'ŋ','ຍ':'j','ດ':'t','ນ':'n','ບ':'p','ມ':'m','ວ':'w','ລ':'n','ຣ':'n','ສ':'t','ຕ':'t','ປ':'p','ທ':'t'}
    P=[(re.compile(p.replace('C',C[0:]).replace('F',F)),v) for p,v in pats]; o=[]; i=0
    while i<len(w):
        for r,v in P:
            m=r.match(w,i)
            if m:
                c=LC.get(m[1],''); o+=[c] if c and c!='_' else []
                f=m[2] if r.groups>1 and m[2] else None
                o+=list(v.replace('F','')); 
                if f: o.append(fin[f])
                i=m.end(); break
        else: i+=1
    return o

# ---- Burmese: consonant, medials, vowel and final consonant of each syllable ----
MC=dict(zip('ကခဂဃငစဆဇဈဉညဋဌဍဎဏတထဒဓနပဖဗဘမယရလဝသဟဠအ','k kʰ ɡ ɡ ŋ s s z z ɲ ɲ t tʰ d d n t tʰ d d n p pʰ b b m j j l w θ h l _'.split()))
def my(w):
    w=unicodedata.normalize('NFC',w)
    for a,b in (('၏',' ဣ '),('၌',' နိုက် '),('၍',' ရွေ့ '),('၎င်း','လည်းကောင်း'),('ဣ','အိ'),('ဤ','အီ'),('ဥ်','ဉ်'),('ဥ','အု'),('ဦ','အူ'),('ဧ','အေ'),('ဩ','အော'),('ဪ','အော်'),('ဿ','သ်သ'),('င်္','င်')): w=w.replace(a,b)
    w=re.sub('([က-အ])္','\\1်',w).replace('့','').replace('း','').replace('ါ','ာ')
    o=[]
    for m in re.finditer('([က-အ])(?!်)([ျြွှ]*)([ာိီုူေဲံ]*်?)(?:([ကခဂဃငစဆဇဈဉညဋဌဍဎဏတထဒဓနပဖဗဘမယရလဝသဟဠ])်)?',w):
        c,md,v,f=m[1],m[2],m[3],m[4]; k=MC[c]; k='' if k=='_' else k
        if 'ျ' in md or 'ြ' in md:
            if k in('k','kʰ'): k='tʃ'
            elif k=='ɡ': k='dʒ'
            elif c in 'ယရ': pass
            else: o.append(k); k='j'
        if 'ှ' in md and c in 'ယရ': k='ʃ'
        if 'ှ' in md and c=='သ': k='ʃ'
        if k: o.append(k)
        W='ွ' in md; v=v.replace('်','')
        if 'ံ' in v and not f: f='မ'; v=v.replace('ံ','')
        if f:
            g='ŋ' if f=='င' else 'ɲ' if f=='ဉ' else 'n' if f in 'နမဏ' else 'k' if f in 'ကခဂဃ' else 's' if f in 'စဆဇဈ' else 'i' if f=='ည' else 'ɛ' if f=='ယ' else 't'
            if g=='i': r=['i']
            elif g=='ɛ': r=['ɛ']
            elif g in 'ŋɲ': r={'ို':['aɪ','n'],'ော':['aʊ','n']}.get(v,['ɪ','n'])
            elif g=='k': r={'ို':['aɪ','ʔ'],'ော':['aʊ','ʔ']}.get(v,['ɛ','ʔ'])
            elif g=='s': r=['ɪ','ʔ']
            elif g=='n': r={'ိ':['eɪ','n'],'ု':['oʊ','n']}.get(v,['ʊ','n'] if W else ['a','n'])
            else: r={'ိ':['eɪ','ʔ'],'ု':['oʊ','ʔ']}.get(v,['ʊ','ʔ'] if W else ['a','ʔ'])
            if W and r[0]!='ʊ': o.append('w')
        else:
            if W: o.append('w')
            r={'':['a'],'ာ':['a'],'ိ':['i'],'ီ':['i'],'ု':['u'],'ူ':['u'],'ေ':['e'],'ဲ':['ɛ'],'ော':['ɔ'],'ို':['o']}.get(v,['a'])
        o+=r
    return o
def km(t):
    import khmerphonemizer; r=khmerphonemizer.phonemize(PUN.sub(' ',t)); return [(a,b if isinstance(b,list) else []) for a,b in zip(*r) if a.strip()]
TH=[('tɕʰ','tʃʰ'),('cʰ','tʃʰ'),('c','tʃ')]
def th(t):
    import tltk
    out=[]
    for part in [p for p in PUN.sub(' ',t).split() if p]:
        ws=[w for w in tltk.nlp.word_segment(part).replace('<s/>','').split('|') if w.strip()]
        for w in ws:
            x=thw(w)
            if x: out.append((w,x))
    return out
@functools.lru_cache(None)
def thw(w):
    import tltk
    x=tltk.nlp.th2ipa(w).replace('<s/>','').replace('ᴐ','ɔ'); x=re.sub('[0-9. ]','',x)
    return re.findall('tʃʰ|cʰ|c|[ptk]ʰ|[a-zɛɔɤɯŋʔəɲ]',x)
# endings written together with the word (particles); they are split off so that the word alone can be found
MSUF=['သည်','၏','သော','သို့','ကို','၌','တို့','များ','နှင့်','မှ','တွင်','ဖြင့်','ဟု','လျှင်','ကြ','လည်း','ကြောင့်','အား','၍','ပါ','မည်','ရာ']
def msyl(w):
    out=[]
    while True:
        for x in MSUF:
            if w.endswith(x) and len(w)>len(x)+1: out.insert(0,x); w=w[:-len(x)]; break
        else: break
    return [w]+out
PLAIN=str.maketrans('āīūēōṅṃṁṭḍṇḷĀĪŪṬḌṆṄ','aiueonmmtdnlAIUTDNN')
def words(l,t):
    """[(surface, [phones])]"""
    t=t0=unicodedata.normalize('NFC',t)
    if l=='ja': return ja(t)
    if l=='km': return km(t)
    if l=='my':
        return [(x,my(x)) for w in PUN.sub(' ',t).split() for x in msyl(w)]
    if l=='lo':
        from laonlp.tokenize import word_tokenize as wt; return [(w,lo(w)) for w in wt(PUN.sub(' ',t)) if w.strip()]
    if l=='th': return th(t)
    if l=='sv': t=t.replace('ñ','nj').replace('Ñ','Nj')   # y is a vowel in Swedish
    if l in ('en','es','fr','sw','vi','sv'):              # Pāli letters: without this espeak-ng names the letter instead of reading it
        t=t.translate(PLAIN); t=t if l=='es' else t.replace('ñ','ny').replace('Ñ','Ny')
    W0,W=PUN.sub(' ',t0).split(),PUN.sub(' ',t).split()
    if l=='vi':                                          # Pāli names are read syllable by syllable; espeak-ng would read them as English
        S=[re.findall(r'[^aeiou]*[aeiou]+(?:[mnptc](?![aeiouyh]))?',w.lower()) if re.fullmatch(r'[A-Za-z]+',w) and re.search(r'[aeiou][^aeiou]+[aeiou]',w) else [w] for w in W]
        E=iter(esp(l,[x for x in S for x in x])); return [(o,[p for _ in x for p in next(E)]) for o,x in zip(W0 if len(W0)==len(W) else W,S)]
    return list(zip(W0 if len(W0)==len(W) else W,esp(l,W)))

# ---- Vietnamese: the southern way to say a syllable ----
# espeak-ng gives the northern reading. Reference: Wikipedia, "Help:IPA/Vietnamese". Not yet checked by a speaker of Vietnamese.
VI_V={'a','e','i','o','u','y','ə','ɔ','ɛ','iə','iɛ','uə','yə','əɪ'}
def vi_other(w,q):
    """[southern reading] for the simplified sounds q, or [] if it is the same"""
    v=[i for i,p in enumerate(q) if p in VI_V]; t=''.join(c for c in unicodedata.normalize('NFD',w.lower()) if not unicodedata.combining(c)).replace('đ','D')
    if not v or v[-1]-v[0]>1: return []
    s,e,front=list(q),len(q)-1,q[v[-1]] in ('i','e')
    if e>v[-1]:
        if t.endswith('nh'): s[e]='n'
        elif t.endswith('ch'): s[e]='t'
        elif t.endswith('n') and not front: s[e]='ŋ'
        elif t.endswith('t') and not front: s[e]='k'
        if t.endswith(('anh','ach')): s[v[-1]]='a'
    if t[0] in 'vd' or t.startswith('gi'): s[0]='j'
    elif t[0]=='r': s[0]='ɹ'
    if t.startswith('qu') and s[0]=='k': s=s[1:]
    return [s] if s!=list(q) else []
