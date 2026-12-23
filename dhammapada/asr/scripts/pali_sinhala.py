#!/usr/bin/env python3
"""Pāli (Roman letters) → Sinhala letters, as in Sri Lankan chanting books.

For making test voices only; not shown on the site.
Consonant clusters are joined with ් (with ZWJ before y and r). ṃ, and ṅ before a consonant, are ං.
Long e and o are ේ and ෝ (නමෝ තස්ස).
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pali_phon import clean, units

CONS = {'k': 'ක', 'kh': 'ඛ', 'g': 'ග', 'gh': 'ඝ', 'ṅ': 'ඞ', 'c': 'ච', 'ch': 'ඡ', 'j': 'ජ', 'jh': 'ඣ', 'ñ': 'ඤ',
        'ṭ': 'ට', 'ṭh': 'ඨ', 'ḍ': 'ඩ', 'ḍh': 'ඪ', 'ṇ': 'ණ', 't': 'ත', 'th': 'ථ', 'd': 'ද', 'dh': 'ධ', 'n': 'න',
        'p': 'ප', 'ph': 'ඵ', 'b': 'බ', 'bh': 'භ', 'm': 'ම', 'y': 'ය', 'r': 'ර', 'l': 'ල', 'ḷ': 'ළ', 'v': 'ව',
        's': 'ස', 'h': 'හ'}
IND = {'a': 'අ', 'ā': 'ආ', 'i': 'ඉ', 'ī': 'ඊ', 'u': 'උ', 'ū': 'ඌ', 'e': 'එ', 'o': 'ඔ'}
SIGN = {'a': '', 'ā': 'ා', 'i': 'ි', 'ī': 'ී', 'u': 'ු', 'ū': 'ූ', 'e': 'ේ', 'o': 'ෝ'}   # e and o are long in Pāli
IND['e'], IND['o'] = 'ඒ', 'ඕ'
ZWJ = '\u200d'
VIR = '්'

def to_sinhala(text):
    words = []
    for w in clean(text):
        s, prev = '', None
        for kind, x in units(w):
            if kind == 'C':
                if prev == 'C':
                    if s.endswith('ඞ'): s = s[:-1] + 'ං'          # ṅ + consonant is ං
                    else: s += VIR + (ZWJ if x in ('y', 'r') else '')   # ්‍ය and ්‍ර
                s += CONS[x]
            elif kind == 'V':
                s += SIGN[x] if prev == 'C' else IND[x]
            else:                                   # ṃ
                if prev == 'C': s += VIR
                s += 'ං'
            prev = kind
        if prev == 'C': s += VIR
        words.append(s)
    return ' '.join(words)

if __name__ == '__main__':
    for t in ['buddhaṃ saraṇaṃ gacchāmi', 'Namo tassa bhagavato arahato sammāsambuddhassa', 'Manopubbaṅgamā dhammā',
              'nibbānaṃ paramaṃ sukhaṃ', 'citta', 'dukkha', 'paññā', 'Sabbapāpassa akaraṇaṃ', 'ārogyā paramā lābhā']:
        print(t, '→', to_sinhala(t))
