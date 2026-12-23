#!/usr/bin/env python3
"""Pāli (Roman letters) → Lao reading notation, e.g. ພຸດທັງ ສະລະນັງ ຄັດສາມິ.

For making test voices only; not shown on the site. Built like pali_thai.py:
- short a in an open syllable is ະ, in a closed one ັ; ṃ is ງ
- first consonants as read in Laos: g gh→ຄ, d dh ḍ ḍh→ທ, b bh→ພ, j jh→ຊ, ch→ສ, r→ລ
- final consonants: k→ກ, c t s→ດ, n l r→ນ, p b→ບ, m→ມ, y→ຍ, v→ວ
- the additional Pāli letters of Unicode are avoided, because the voice may not read them
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pali_phon import clean
from pali_thai import syllables

ON = {'k': 'ກ', 'kh': 'ຂ', 'g': 'ຄ', 'gh': 'ຄ', 'ṅ': 'ງ', 'c': 'ຈ', 'ch': 'ສ', 'j': 'ຊ', 'jh': 'ຊ', 'ñ': 'ຍ',
      'ṭ': 'ຕ', 'ṭh': 'ຖ', 'ḍ': 'ທ', 'ḍh': 'ທ', 'ṇ': 'ນ', 't': 'ຕ', 'th': 'ຖ', 'd': 'ທ', 'dh': 'ທ', 'n': 'ນ',
      'p': 'ປ', 'ph': 'ຜ', 'b': 'ພ', 'bh': 'ພ', 'm': 'ມ', 'y': 'ຢ', 'r': 'ລ', 'l': 'ລ', 'ḷ': 'ລ', 'v': 'ວ',
      's': 'ສ', 'h': 'ຫ'}
FIN = {}
for cs, f in (('k kh g gh', 'ກ'), ('c ch j jh ṭ ṭh ḍ ḍh t th d dh s', 'ດ'), ('ñ ṇ n l ḷ r ṅ', 'ນ'),
              ('p ph b bh', 'ບ'), ('m', 'ມ'), ('y', 'ຍ'), ('v', 'ວ'), ('h', '')):
    for c in cs.split(): FIN[c] = f
FIN['ṅ'] = 'ງ'

def to_lao(text):
    out = []
    for w in clean(text):
        s = ''
        for onset, v, coda in syllables(w):
            c = ''.join(ON[x] for x in onset[-1:]) or 'ອ'      # of two first consonants (br, tv …) only the second; the first closes the syllable before
            if len(onset) > 1:
                pre = ON[onset[0]]
                c = pre + c if onset[-1] in ('y', 'r', 'v') else c
            fin = 'ງ' if coda == 'ṃ' else (FIN[coda] if coda else '')
            if v == 'a':   s += c + ('ັ' + fin if fin else 'ະ')
            elif v == 'ā': s += c + 'າ' + fin
            elif v == 'i': s += c + 'ິ' + fin
            elif v == 'ī': s += c + 'ີ' + fin
            elif v == 'u': s += c + 'ຸ' + fin
            elif v == 'ū': s += c + 'ູ' + fin
            elif v == 'e': s += 'ເ' + c + fin
            elif v == 'o': s += 'ໂ' + c + fin
        out.append(s)
    return ' '.join(out)

if __name__ == '__main__':
    for t in ['buddhaṃ saraṇaṃ gacchāmi', 'dhammaṃ saraṇaṃ gacchāmi', 'saṅghaṃ saraṇaṃ gacchāmi', 'Manopubbaṅgamā dhammā',
              'nibbānaṃ paramaṃ sukhaṃ', 'Sabbapāpassa akaraṇaṃ', 'Attā hi attano nātho', 'brāhmaṇaṃ', 'paññā', 'taṇhā']:
        print(t, '→', to_lao(t))
