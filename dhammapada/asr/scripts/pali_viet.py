#!/usr/bin/env python3
"""Pāli (Roman letters) → Vietnamese reading notation (phiên âm), close to that of Theravāda chanting books in Vietnam.

For making test voices only; not shown on the site.
Syllables as in pali_thai. a in a closed syllable is ă; ṃ is ng. Final consonants are limited to c, t, p, n, m, ng.
d→đ, s→x, ñ→nh, y→d, j→gi, bh→ph, dh→th. Syllables ending in p, t, c take the sắc tone.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pali_thai import syllables
from pali_phon import clean

ON = {'k': 'c', 'kh': 'kh', 'g': 'g', 'gh': 'g', 'ṅ': 'ng', 'c': 'ch', 'ch': 'ch', 'j': 'gi', 'jh': 'gi', 'ñ': 'nh',
      'ṭ': 't', 'ṭh': 'th', 'ḍ': 'đ', 'ḍh': 'th', 'ṇ': 'n', 't': 't', 'th': 'th', 'd': 'đ', 'dh': 'th', 'n': 'n',
      'p': 'p', 'ph': 'ph', 'b': 'b', 'bh': 'ph', 'm': 'm', 'y': 'd', 'r': 'r', 'l': 'l', 'ḷ': 'l', 'v': 'v',
      's': 'x', 'h': 'h'}
CODA = {'k': 'c', 'kh': 'c', 'g': 'c', 'gh': 'c', 'c': 't', 'ch': 't', 'j': 't', 'jh': 't', 'ṭ': 't', 'ṭh': 't',
        'ḍ': 't', 'ḍh': 't', 't': 't', 'th': 't', 'd': 't', 'dh': 't', 'p': 'p', 'ph': 'p', 'b': 'p', 'bh': 'p',
        'ṅ': 'ng', 'ñ': 'n', 'ṇ': 'n', 'n': 'n', 'm': 'm', 'ṃ': 'ng', 'y': 'i', 'v': 'u', 'l': 'n', 'ḷ': 'n',
        'r': 't', 's': 't', 'h': ''}
FRONT = 'ieêy'

def onset(cons, vowel):
    if not cons:
        return ''
    s = ''.join(ON[c] for c in cons)
    first = cons[0]
    if first == 'k' and vowel[0] in FRONT: s = 'k' + s[1:]          # Vietnamese spelling: k before i and e
    if first in ('g', 'gh') and vowel[0] in FRONT: s = 'gh' + s[1:]
    if first == 'ṅ' and vowel[0] in FRONT: s = 'ngh' + s[1:]
    return s

def to_viet(text):
    words = []
    for w in clean(text):
        parts = []
        for cons, v, coda in syllables(w):
            vv = {'a': 'a', 'ā': 'a', 'i': 'i', 'ī': 'i', 'u': 'u', 'ū': 'u', 'e': 'ê', 'o': 'ô'}[v]
            fin = CODA.get(coda, 't') if coda else ''
            if v == 'a' and fin and fin not in ('i', 'u'): vv = 'ă'   # short a in a closed syllable is ă
            if fin in ('p', 't', 'c'):
                vv = {'a': 'á', 'ă': 'ắ', 'i': 'í', 'u': 'ú', 'ê': 'ế', 'ô': 'ố'}[vv]
            parts.append(onset(cons, vv) + vv + fin)
        words.append('-'.join(parts))
    return ' '.join(words)

if __name__ == '__main__':
    for t in ['buddhaṃ saraṇaṃ gacchāmi', 'Namo tassa bhagavato arahato sammāsambuddhassa', 'Manopubbaṅgamā dhammā',
              'nibbānaṃ paramaṃ sukhaṃ', 'citta', 'dukkha', 'paññā', 'Sabbapāpassa akaraṇaṃ']:
        print(t, '→', to_viet(t))
