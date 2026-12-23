#!/usr/bin/env python3
"""Pāli in Roman letters → Devanagari, so that a Hindi voice can read it.
"""
import re, unicodedata

V = {'a': ('अ', ''), 'ā': ('आ', 'ा'), 'i': ('इ', 'ि'), 'ī': ('ई', 'ी'), 'u': ('उ', 'ु'),
     'ū': ('ऊ', 'ू'), 'e': ('ए', 'े'), 'o': ('ओ', 'ो')}
C = {'kh': 'ख', 'gh': 'घ', 'ch': 'छ', 'jh': 'झ', 'ṭh': 'ठ', 'ḍh': 'ढ', 'th': 'थ', 'dh': 'ध',
     'ph': 'फ', 'bh': 'भ', 'k': 'क', 'g': 'ग', 'ṅ': 'ङ', 'c': 'च', 'j': 'ज', 'ñ': 'ञ',
     'ṭ': 'ट', 'ḍ': 'ड', 'ṇ': 'ण', 't': 'त', 'd': 'द', 'n': 'न', 'p': 'प', 'b': 'ब',
     'm': 'म', 'y': 'य', 'r': 'र', 'l': 'ल', 'v': 'व', 's': 'स', 'h': 'ह', 'ḷ': 'ळ'}
VIRAMA, ANUSVARA = '्', 'ं'
TOKEN = re.compile('|'.join(sorted(map(re.escape, list(C) + list(V) + ['ṁ', 'ṃ']), key=len, reverse=True)))

def to_deva(text):
    s = unicodedata.normalize('NFC', text).lower()
    out, i, prev_cons = [], 0, False
    while i < len(s):
        m = TOKEN.match(s, i)
        if not m:
            if prev_cons:
                out.append(VIRAMA)
            ch = s[i]
            out.append('।' if ch in ';.' else ch)
            prev_cons = False; i += 1; continue
        t = m.group(0); i = m.end()
        if t in ('ṁ', 'ṃ'):
            if prev_cons:
                out.append('')  # ṁ after a consonant carries an a (naṁ → नं)
            out.append(ANUSVARA); prev_cons = False
        elif t in V:
            out.append(V[t][1] if prev_cons else V[t][0]); prev_cons = False
        else:
            if prev_cons:
                out.append(VIRAMA)
            out.append(C[t]); prev_cons = True
    if prev_cons:
        out.append(VIRAMA)
    return ''.join(out)

if __name__ == '__main__':
    for w in ['Manopubbaṅgamā dhammā,', 'Tato naṁ dukkhamanveti,', 'cakkaṁva vahato padaṁ.',
              'Akkocchi maṁ avadhi maṁ,', 'Brāhmaṇavaggo', 'paṭhamajjhānaṁ']:
        print(w, '→', to_deva(w))
