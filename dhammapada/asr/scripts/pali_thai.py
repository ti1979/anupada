#!/usr/bin/env python3
"""Pāli (Roman letters) → Thai reading notation (คำอ่าน), close to that of Thai chanting books.

For making test voices only; not shown on the site.
The text is split into syllables. Short a is ะ in an open syllable and ั in a closed one; ṃ is ง.
Consonants use the matching Thai letters (g→ค, b→พ, d→ท, j→ช), which Thai readers aspirate.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pali_phon import clean, units

TH = {'k': 'ก', 'kh': 'ข', 'g': 'ค', 'gh': 'ฆ', 'ṅ': 'ง', 'c': 'จ', 'ch': 'ฉ', 'j': 'ช', 'jh': 'ฌ', 'ñ': 'ญ',
      'ṭ': 'ฏ', 'ṭh': 'ฐ', 'ḍ': 'ฑ', 'ḍh': 'ฒ', 'ṇ': 'ณ', 't': 'ต', 'th': 'ถ', 'd': 'ท', 'dh': 'ธ', 'n': 'น',
      'p': 'ป', 'ph': 'ผ', 'b': 'พ', 'bh': 'ภ', 'm': 'ม', 'y': 'ย', 'r': 'ร', 'l': 'ล', 'ḷ': 'ฬ', 'v': 'ว',
      's': 'ส', 'h': 'ห'}

def syllables(word):
    """[(first consonants, vowel, final consonant or 'ṃ' or None)]"""
    u = units(word); syl, i = [], 0
    while i < len(u):
        onset = []
        while i < len(u) and u[i][0] == 'C':
            onset.append(u[i][1]); i += 1
        if i >= len(u):                       # consonant at the end of a word (rare in Pāli)
            if syl: syl[-1][2] = onset[0]
            break
        vow = u[i][1]; i += 1; coda = None
        if i < len(u) and u[i][0] == 'N':
            coda = 'ṃ'; i += 1
        elif i + 1 < len(u) and u[i][0] == 'C' and u[i + 1][0] == 'C':
            coda = u[i][1]; i += 1            # of two consonants the first closes the syllable before (buddhaṃ → พุท|ธัง)
        syl.append([onset, vow, coda])
    return syl

def to_thai(text):
    out = []
    for w in clean(text):
        s = ''
        for onset, v, coda in syllables(w):
            c = ''.join(TH[x] for x in onset) or 'อ'
            fin = 'ง' if coda == 'ṃ' else (TH[coda] if coda else '')
            if v == 'a':   s += c + ('ั' + fin if fin else 'ะ')
            elif v == 'ā': s += c + 'า' + fin
            elif v == 'i': s += c + 'ิ' + fin
            elif v == 'ī': s += c + 'ี' + fin
            elif v == 'u': s += c + 'ุ' + fin
            elif v == 'ū': s += c + 'ู' + fin
            elif v == 'e': s += 'เ' + c + fin
            elif v == 'o': s += 'โ' + c + fin
        out.append(s)
    return ' '.join(out)

if __name__ == '__main__':
    for t in ['buddhaṃ saraṇaṃ gacchāmi', 'Manopubbaṅgamā dhammā', 'nibbānaṃ paramaṃ sukhaṃ', 'Sabbapāpassa akaraṇaṃ',
              'Attā hi attano nātho', 'brāhmaṇaṃ', 'paññā', 'tasmā tasiṇaṃ vinodaye', 'Yo ca vassasataṃ jīve']:
        print(t, '→', to_thai(t))

def thai_style_romaji(text):
    """The Thai way of reading, in Roman letters, for someone who wants to imitate it.
    Voiced sounds become voiceless (g→k, d→t, b→p, j→ch), v→w, ṃ→ng, long vowels are doubled,
    and c or j before a consonant is t (gacchāmi → katchaami)."""
    out = []
    MAP = {'g': 'k', 'gh': 'k', 'k': 'k', 'kh': 'k', 'd': 't', 'dh': 't', 't': 't', 'th': 't', 'b': 'p', 'bh': 'p',
           'p': 'p', 'ph': 'p', 'j': 'ch', 'jh': 'ch', 'c': 'ch', 'ch': 'ch', 'v': 'w', 'ñ': 'ny', 'ṅ': 'ng',
           'ṭ': 't', 'ṭh': 't', 'ḍ': 't', 'ḍh': 't', 'ṇ': 'n', 'ḷ': 'l'}
    for w in clean(text):
        u = units(w); s = ''
        for k, (kind, x) in enumerate(u):
            nxt = u[k + 1] if k + 1 < len(u) else None
            if kind == 'V':
                s += {'ā': 'aa', 'ī': 'ii', 'ū': 'uu'}.get(x, x)
            elif kind == 'N':
                s += 'ng'
            elif x in ('c', 'j') and nxt and nxt[0] == 'C':
                s += 't'
            elif x == 'ñ':                                  # ñ is y at the start and n at the end of a syllable (paññā → panyaa)
                s += 'n' if nxt and nxt[0] == 'C' else 'y'
            else:
                s += MAP.get(x, x)
        out.append(s)
    return ' '.join(out)
