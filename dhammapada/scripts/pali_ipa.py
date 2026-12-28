#!/usr/bin/env python3
"""Pāli in Roman letters → phonetic symbols (IPA) for Hindi text-to-speech voices (<phoneme alphabet="ipa">).

Only symbols accepted by Google's hi-IN voices are used:
  consonants p b bʰ t̪ t̪ʰ ʈ ʈʰ d̪ d̪ʰ ɖ ɖʰ k kʰ g gʰ f ʋ s z l ɹ ɽ ʧ ʧʰ ʤ ʤʰ ʃ j n m ɳ ŋ h
  vowels aː ə ɛ eː ɪ iː ɔː oː ʊ uː, syllable break .
There is no pʰ, ɲ or ɭ. So ph is written p + h, ñ as n + j (ññ as n.nj, ñc and ñj with n), and ḷ as l.

Rules of Pāli (the list of topics was compared with Dhamma.Gift's pali-tts; the code was written for this project):
- short a is always written (ə), so that the Hindi voice does not drop it at the end of a word
- e and o are long
- aspirates are stop + h (ph is not f)
- ṭ ṭh ḍ ḍh ṇ are retroflex
- ṃ (ṁ) follows the next sound; at the end and before s h y r l v it is ŋ
- double consonants are divided between two syllables (dham.maː)
- no stress marks
"""
import re, unicodedata

VOW = {'a': 'ə', 'ā': 'aː', 'i': 'ɪ', 'ī': 'iː', 'u': 'ʊ', 'ū': 'uː', 'e': 'eː', 'o': 'oː'}
CON = {'kh': 'kʰ', 'gh': 'gʰ', 'ch': 'ʧʰ', 'jh': 'ʤʰ', 'ṭh': 'ʈʰ', 'ḍh': 'ɖʰ', 'th': 't̪ʰ', 'dh': 'd̪ʰ',
       'ph': 'p.h', 'bh': 'bʰ', 'k': 'k', 'g': 'g', 'ṅ': 'ŋ', 'c': 'ʧ', 'j': 'ʤ', 'ñ': 'nj',
       'ṭ': 'ʈ', 'ḍ': 'ɖ', 'ṇ': 'ɳ', 't': 't̪', 'd': 'd̪', 'n': 'n', 'p': 'p', 'b': 'b',
       'm': 'm', 'y': 'j', 'r': 'r', 'l': 'l', 'v': 'ʋ', 's': 's', 'h': 'h', 'ḷ': 'l'}
NAS = {'k': 'ŋ', 'g': 'ŋ', 'c': 'n', 'j': 'n', 'ṭ': 'ɳ', 'ḍ': 'ɳ', 't': 'n', 'd': 'n', 'p': 'm', 'b': 'm', 'm': 'm', 'n': 'n'}
TOK = re.compile('|'.join(sorted(map(re.escape, list(CON) + list(VOW) + ['ṁ', 'ṃ']), key=len, reverse=True)))

def tokens(word):
    w = unicodedata.normalize('NFC', word.lower())
    out, i = [], 0
    while i < len(w):
        m = TOK.match(w, i)
        if not m: i += 1; continue
        out.append(m.group(0)); i = m.end()
    return out

def to_ipa(word):
    """One word in IPA, with syllable breaks inside consonant clusters."""
    t = tokens(word); out = []
    for j, x in enumerate(t):
        nxt = t[j + 1] if j + 1 < len(t) else None
        if x in ('ṃ', 'ṁ'):
            out.append(NAS.get((nxt or ' ')[0], 'ŋ') if nxt and nxt not in VOW else 'ŋ'); continue
        if x in VOW:
            out.append(VOW[x])
            # two or more consonants after a vowel: break after the first (dham.maː)
            continue
        if x == 'ñ' and nxt in ('ñ', 'c', 'ch', 'j', 'jh'):   # ññ is n.nj; ñc and ñj have n
            out.append('n.' if nxt == 'ñ' else 'n'); continue
        out.append(CON[x])
        if nxt and nxt in CON and (j > 0) and (t[j - 1] in VOW or t[j - 1] in ('ṃ', 'ṁ')):
            out.append('.')
    s = ''.join(out)
    return s.replace('..', '.').strip('.')

FINAL_A = re.compile(r'(?<=[aāiīuūeoṃṁ])(th|t|n)a$|^et(th)a$')

# other words in which the speech model did not hear the final a (all 2,692 words checked, 28 December 2026)
FINAL_A_WORDS = set("""idha ubhayattha ñāṇañca yāvadeva tāva saddhāya taṇhāya tatuṭṭhāya saṅkhāya tasiṇāya bhogataṇhāya jīvāma viharāma
bhavissāma purisa āha uppajja santacittassa brāhmaṇassa sacchikātabba nirodhadhamma atikkamma""".split())
SHORT_THA = {'atha', 'etha'}              # aː would be too long here

def word_ipa(word):
    """One word said alone, for the Azure male voice (hi-IN-AaravNeural).

    This voice drops the short a at the end of words such as tena, sacchikata and atha, whatever symbol is used
    for a short vowel. Two spellings bring it back (tested by ear and with the speech model, December 2026):
    əh after n and t (the h is not heard), and aː after th, which comes out at about the length of a short a in longer words
    (not in atha and etha, where it becomes too long; they are written with əh).
    In Pāli this a is short; the spelling here is only a way to make the voice say it.
    """
    w = unicodedata.normalize('NFC', word.strip().lower()); s = to_ipa(word); m = FINAL_A.search(w)
    if not s.endswith('ə') or not (m or w in FINAL_A_WORDS): return s
    return s[:-1] + 'aː' if m and 'th' in m.groups() and w not in SHORT_THA else s + 'h'

def word_ssml(word, rate='85%'):
    """SSML for a single word, at 85% speed."""
    return f'<speak><prosody rate="{rate}"><phoneme alphabet="ipa" ph="{to_ipa(word)}">{word}</phoneme></prosody></speak>'

# Azure voices; the male voice comes first on the page
AZURE_VOICES = {'m': 'hi-IN-AaravNeural', 'f': 'hi-IN-AnanyaNeural'}
AZURE_RATE = 0.85

def phoneme_body(text):
    """A sentence as <phoneme> elements, with short pauses at , ; : and long ones at . ? !"""
    parts = []
    for w in re.findall(r"[^\s,.;:!?‘’“”'\"–—-]+|[,.;:!?]", text):
        if w in ',.;:!?':
            parts.append('<break time="350ms"/>' if w in ',;:' else '<break time="550ms"/>'); continue
        ph = to_ipa(w)
        if ph: parts.append(f'<phoneme alphabet="ipa" ph="{ph}">{w}</phoneme>')
    while parts and parts[-1].startswith('<break'): parts.pop()
    return ' '.join(parts)

def ssml_phonemes(text):
    """Wrap every word of a sentence in <phoneme>."""
    parts = []
    for w in re.findall(r"[^\s,.;:!?‘’“”'\"–—-]+|[,.;:!?]", text):
        if w in ',.;:!?':
            parts.append('<break time="350ms"/>' if w in ',;:' else '<break time="550ms"/>'); continue
        parts.append(f'<phoneme alphabet="ipa" ph="{to_ipa(w)}">{w}</phoneme>')
    return '<speak>' + ' '.join(parts) + '</speak>'

if __name__ == '__main__':
    for w in ['dhammā', 'phalaṃ', 'ñāṇaṃ', 'bhikkhave', 'aṭṭhaṅgiko', 'saṃsāra', 'nibbānaṃ', 'Koṇḍañña', 'sammāsambuddho', 'vedanā']:
        print(w, '→', to_ipa(w))
