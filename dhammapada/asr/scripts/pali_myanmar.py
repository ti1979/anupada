#!/usr/bin/env python3
"""Pāli (Roman letters) → Burmese letters, as in Burmese chanting books and the Sixth Council edition.

For making test voices only; not shown on the site.
  buddhaṃ saraṇaṃ gacchāmi → ဗုဒ္ဓံ သရဏံ ဂစ္ဆာမိ
  Namo tassa bhagavato … sammāsambuddhassa → နမော တဿ ဘဂဝတော … သမ္မာသမ္ဗုဒ္ဓဿ
Rules:
- consonant clusters are stacked (္); ṅ + consonant is kinzi (င်္ဂ), ss is ဿ, ññ is ည
- consonant + y, r, v uses the lower signs ျ ြ ွ: brāhmaṇa → ဗြာဟ္မဏ, katvā → ကတွာ
- nasal or semivowel + h uses ှ: taṇhā → တဏှာ
- ā and o after ခ ဂ င ဒ ပ ဝ use the tall ါ
- ṃ is ံ; a vowel at the start or after a vowel is an independent letter (အ ဣ ဤ ဥ ဦ ဧ ဩ)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pali_phon import clean, units

CONS = {'k': 'က', 'kh': 'ခ', 'g': 'ဂ', 'gh': 'ဃ', 'ṅ': 'င', 'c': 'စ', 'ch': 'ဆ', 'j': 'ဇ', 'jh': 'ဈ', 'ñ': 'ဉ',
        'ṭ': 'ဋ', 'ṭh': 'ဌ', 'ḍ': 'ဍ', 'ḍh': 'ဎ', 'ṇ': 'ဏ', 't': 'တ', 'th': 'ထ', 'd': 'ဒ', 'dh': 'ဓ', 'n': 'န',
        'p': 'ပ', 'ph': 'ဖ', 'b': 'ဗ', 'bh': 'ဘ', 'm': 'မ', 'y': 'ယ', 'r': 'ရ', 'l': 'လ', 'ḷ': 'ဠ', 'v': 'ဝ',
        's': 'သ', 'h': 'ဟ'}
IND = {'a': 'အ', 'ā': 'အာ', 'i': 'ဣ', 'ī': 'ဤ', 'u': 'ဥ', 'ū': 'ဦ', 'e': 'ဧ', 'o': 'ဩ'}
SIGN = {'a': '', 'ā': 'ာ', 'i': 'ိ', 'ī': 'ီ', 'u': 'ု', 'ū': 'ူ', 'e': 'ေ', 'o': 'ော'}
MEDIAL = {'y': 'ျ', 'r': 'ြ', 'v': 'ွ'}
HA_AFTER = {'n', 'ṇ', 'ñ', 'm', 'y', 'l', 'ḷ', 'v', 'r'}
TALL = set('ခဂငဒပဝ')
VIR, ASAT = '္', '်'

def tall(s):
    base = s[-2] if s.endswith('ွ') and len(s) > 1 else s[-1]
    return base in TALL and not s.endswith(('ျ', 'ြ'))

def to_myanmar(text):
    words = []
    for w in clean(text):
        s, prev, prevc = '', None, None
        for kind, x in units(w):
            if kind == 'C':
                if prev == 'C':
                    if prevc == 'ṅ':
                        s = s[:-1] + 'င်္' + CONS[x]
                    elif prevc == x == 's':
                        s = s[:-1] + 'ဿ'
                    elif prevc == x == 'ñ':
                        s = s[:-1] + 'ည'
                    elif x in MEDIAL and prevc != x:
                        s += MEDIAL[x]
                    elif x == 'h' and prevc in HA_AFTER:
                        s += 'ှ'
                    else:
                        s += VIR + CONS[x]
                else:
                    s += CONS[x]
                prevc = x
            elif kind == 'V':
                if prev == 'C':
                    sign = SIGN[x]
                    if x in ('ā', 'o') and tall(s): sign = sign.replace('ာ', 'ါ')
                    s += sign
                else:
                    s += IND[x]
            else:                                    # ṃ
                if prev == 'C': s += ASAT
                s += 'ံ'
            prev = kind
        if prev == 'C': s += ASAT
        words.append(s)
    return ' '.join(words)

if __name__ == '__main__':
    for t in ['buddhaṃ saraṇaṃ gacchāmi', 'Namo tassa bhagavato arahato sammāsambuddhassa', 'Manopubbaṅgamā dhammā',
              'nibbānaṃ paramaṃ sukhaṃ', 'paññā', 'Sabbapāpassa akaraṇaṃ', 'ārogyā paramā lābhā', 'taṇhā', 'brāhmaṇa',
              'katvā', 'jivhā', 'dvāra', 'amhākaṃ', 'Ovāda', 'gocare', 'Yato yato sammasati, khandhānaṃ udayabbayaṃ']:
        print(t, '→', to_myanmar(t))
