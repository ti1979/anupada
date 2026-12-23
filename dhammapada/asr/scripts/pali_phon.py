#!/usr/bin/env python3
"""Pāli (Roman letters) → phonemes (IPA), and a simple Roman spelling.

Pāli is read as it is written, so rules are enough.
- to_ipa(text)      → ['m','a','n','oː','p','u','b','a','ŋ','ɡ', ...]   for scoring
- easy_romaji(text) → 'manopubbangamaa dhammaa'   no diacritics, long vowels doubled; for the recording script
Double consonants become one, because speech does not separate them clearly.
ṃ follows the next consonant (m n ŋ ɲ ɳ); at the end of a word or before a vowel it is ŋ.
"""
import re, unicodedata

ASP = {'kh': 'kʰ', 'gh': 'ɡʱ', 'ch': 'tʃʰ', 'jh': 'dʒʱ', 'ṭh': 'ʈʰ', 'ḍh': 'ɖʱ', 'th': 'tʰ', 'dh': 'dʱ', 'ph': 'pʰ', 'bh': 'bʱ'}
CONS = {'k': 'k', 'g': 'ɡ', 'ṅ': 'ŋ', 'c': 'tʃ', 'j': 'dʒ', 'ñ': 'ɲ', 'ṭ': 'ʈ', 'ḍ': 'ɖ', 'ṇ': 'ɳ', 't': 't', 'd': 'd',
        'n': 'n', 'p': 'p', 'b': 'b', 'm': 'm', 'y': 'j', 'r': 'r', 'l': 'l', 'ḷ': 'ɭ', 'v': 'ʋ', 's': 's', 'h': 'h'}
VOW = {'a': 'a', 'ā': 'aː', 'i': 'i', 'ī': 'iː', 'u': 'u', 'ū': 'uː', 'e': 'eː', 'o': 'oː'}
NASAL_BY = {'k': 'ŋ', 'g': 'ŋ', 'c': 'ɲ', 'j': 'ɲ', 'ṭ': 'ɳ', 'ḍ': 'ɳ', 't': 'n', 'd': 'n', 'n': 'n',
            'p': 'm', 'b': 'm', 'm': 'm'}

def clean(text):
    t = unicodedata.normalize('NFC', text.lower()).replace('ṁ', 'ṃ')
    return re.sub(r'[^a-zāīūṃṅñṭḍṇḷ ]+', ' ', t).split()

def units(word):
    """Split a word into (kind, letters). Kinds: V, C, N (ṃ)."""
    out, i = [], 0
    while i < len(word):
        two = word[i:i + 2]
        if two in ASP:
            out.append(('C', two)); i += 2
        elif word[i] in VOW:
            out.append(('V', word[i])); i += 1
        elif word[i] == 'ṃ':
            out.append(('N', 'ṃ')); i += 1
        elif word[i] in CONS:
            out.append(('C', word[i])); i += 1
        else:
            i += 1
    return out

def to_ipa(text, words=False):
    """List of phonemes; with words=True one list per word."""
    res = []
    for w in clean(text):
        u, ph = units(w), []
        for k, (kind, s) in enumerate(u):
            nxt = u[k + 1] if k + 1 < len(u) else None
            if kind == 'V':
                ph.append(VOW[s])
            elif kind == 'N':
                ph.append(NASAL_BY.get(nxt[1][0], 'ŋ') if nxt and nxt[0] == 'C' else 'ŋ')
            else:
                # double consonant: skip this one if the next is the same, or its aspirated form
                if nxt and nxt[0] == 'C' and nxt[1][0] == s[0] and s not in ASP:
                    continue
                ph.append(ASP.get(s) or CONS[s])
        res.append(ph)
    return res if words else [p for w in res for p in w]

def easy_romaji(text):
    t = unicodedata.normalize('NFC', text.lower()).replace('ṁ', 'ṃ')
    t = re.sub(r'ṃ(?=[pbm])', 'm', t)
    t = t.replace('ññ', 'nny')                # paññā → pannyaa
    t = re.sub(r'ñ(?=[cj])', 'n', t)          # jhānañca → jhaanancha
    for a, b in [('ā', 'aa'), ('ī', 'ii'), ('ū', 'uu'), ('ṃ', 'n'), ('ṅ', 'n'), ('ñ', 'ny'), ('ṭ', 't'),
                 ('ḍ', 'd'), ('ṇ', 'n'), ('ḷ', 'l')]:
        t = t.replace(a, b)
    t = re.sub(r'c(?![ch])', 'ch', t)         # c is read "ch" (cc and ch stay: gacchāmi → gacchaami)
    return ' '.join(re.sub(r'[^a-z ]+', ' ', t).split())

if __name__ == '__main__':
    for s in ['Manopubbaṅgamā dhammā', 'nibbānaṃ paramaṃ sukhaṃ', 'Sabbapāpassa akaraṇaṃ', 'cakkaṃva vahato padaṃ',
              'Attā hi attano nātho', 'buddhaṃ saraṇaṃ gacchāmi', 'Na hi verena verāni']:
        print(s, '|', ' '.join(to_ipa(s)), '|', easy_romaji(s))
