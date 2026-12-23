#!/usr/bin/env python3
"""Swahili text → phonemes (symbols of the wav2vec2-xlsr-53-espeak model), word by word.

Swahili is read almost as it is written:
  ch→tʃ, sh→ʃ, ny→ɲ, ng'→ŋ, ng→ŋɡ, th→θ, dh→ð, gh→ɣ, kh→x, j→dʒ, y→j, r→r, vowels a e i o u
Pāli words in the text are converted with pali_phon, plus the way a Swahili reader would say them.
"""
import re, sys, os, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pali_phon import to_ipa as pali_ipa

PALI_MARK = set('āīūṃṅñṭḍṇḷ')
PALI = {'dhamma', 'buddha', 'mabuddha', 'kamma', 'bhikkhu', 'arahant', 'yama', 'tathāgata', 'saṅgha', 'samaṇa',
        'brāhmaṇa', 'muni', 'tagara', 'gotama', 'atula', 'gandhabba', 'sakka', 'kusa', 'dhammapada', 'kosambī',
        'cakkhupāla', 'upaka', 'sindh', 'sekha', 'anāgāmī', 'devā'}
DI = [("ng'", ['ŋ']), ('ng’', ['ŋ']), ('ch', ['tʃ']), ('sh', ['ʃ']), ('ny', ['ɲ']), ('ng', ['ŋ', 'ɡ']), ('th', ['θ']),
      ('dh', ['ð']), ('gh', ['ɣ']), ('kh', ['x'])]
ONE = {'a': 'a', 'e': 'e', 'i': 'i', 'o': 'o', 'u': 'u', 'b': 'b', 'd': 'd', 'f': 'f', 'g': 'ɡ', 'h': 'h', 'j': 'dʒ',
       'k': 'k', 'l': 'l', 'm': 'm', 'n': 'n', 'p': 'p', 'r': 'r', 's': 's', 't': 't', 'v': 'v', 'w': 'w', 'y': 'j',
       'z': 'z', 'c': 's', 'q': 'k', 'x': 'ks'}
SW_ACC = {'tʰ': 'θ', 'ʈʰ': 'θ', 'dʱ': 'ð', 'ɖʱ': 'ð', 'kʰ': 'k', 'ɡʱ': 'ɡ', 'pʰ': 'p', 'bʱ': 'b', 'tʃʰ': 'tʃ',
          'dʒʱ': 'dʒ', 'ʋ': 'v', 'ɲ': 'n'}

def words(text):
    """Words without punctuation. The ’ of ng’ belongs to the word."""
    t = unicodedata.normalize('NFC', text).replace('—', ' ').replace('–', ' ')
    out = []
    for w in t.split():
        w2 = re.sub(r"^[“”\"'‘(\[]+|[“”\"‘,.;:!?)\]]+$", '', w)
        w2 = re.sub(r"[“”\"(),.;:!?\[\]]", '', w2)
        if w2 and w2 not in ("'", '’'): out.append(w2)
    return out

def is_pali(w):
    lw = w.lower()
    return bool(PALI_MARK & set(lw)) or lw in PALI

def sw_word(w):
    s = w.lower().replace('-', ''); ph, i = [], 0
    while i < len(s):
        for k, v in DI:
            if s.startswith(k, i):
                ph += v; i += len(k); break
        else:
            if s[i] in ONE: ph += ['k', 's'] if s[i] == 'x' else [ONE[s[i]]]
            i += 1
    out = []                                   # a double vowel (tamaa, saa) is one long sound
    for x in ph:
        if out and x == out[-1] and x in 'aeiou': continue
        out.append(x)
    return out

def word_ipa(w):
    """[(name of the reading, phonemes)]. Pāli words get two: as in Pāli, and as a Swahili reader."""
    if is_pali(w):
        p = pali_ipa(w)
        return [('pali', p), ('sw', [SW_ACC.get(x, x) for x in p])]
    return [('sw', sw_word(w))]

if __name__ == '__main__':
    for t in ['Moyo hutangulia mambo yote tunayopitia; moyo ndio kiongozi wake.',
              'kama gurudumu linavyofuata kwato za ng’ombe anayevuta mkokoteni.',
              'Dhamma, Nibbāna, bhikkhu, Māra, brāhmaṇa, saṃsāra', 'huwastaajabia, mazigazi, kiu ya tamaa, thelathini, dhahabu, ghali']:
        print(t); print('  ', [(w, word_ipa(w)) for w in words(t)])
