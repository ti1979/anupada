#!/usr/bin/env python3
"""Pāli (Roman letters) → katakana, close to the spelling in Japanese books on Buddhism.
  nibbāna → ニッバーナ, dhamma → ダンマ, appamāda → アッパマーダ, brāhmaṇa → ブラーフマナ
Used only by the search, so that Japanese readers can type these forms.
"""
import re, unicodedata

ROW = {  # consonant → (a, i, u, e, o)
 '': 'アイウエオ', 'k': 'カキクケコ', 'g': 'ガギグゲゴ', 's': ['サ','シ','ス','セ','ソ'], 'h': 'ハヒフヘホ',
 't': ['タ','ティ','トゥ','テ','ト'], 'd': ['ダ','ディ','ドゥ','デ','ド'], 'n': 'ナニヌネノ',
 'p': 'パピプペポ', 'b': 'バビブベボ', 'm': 'マミムメモ', 'y': ['ヤ','イ','ユ','イェ','ヨ'], 'r': 'ラリルレロ',
 'v': ['ヴァ','ヴィ','ヴ','ヴェ','ヴォ'], 'c': ['チャ','チ','チュ','チェ','チョ'], 'j': ['ジャ','ジ','ジュ','ジェ','ジョ'],
 'ñ': ['ニャ','ニ','ニュ','ニェ','ニョ'],
}
ALONE = {'k': 'ク', 'g': 'グ', 's': 'ス', 'h': 'フ', 't': 'ト', 'd': 'ド', 'n': 'ン', 'p': 'プ', 'b': 'ブ', 'm': 'ム',
         'y': 'イ', 'r': 'ル', 'v': 'ヴ', 'c': 'チ', 'j': 'ジ', 'ñ': 'ン'}
BASE = {'ṭ': 't', 'ḍ': 'd', 'ṇ': 'n', 'ḷ': 'r', 'l': 'r', 'ṅ': 'n', 'ṃ': 'ṁ'}
VOW = {'a': (0, ''), 'ā': (0, 'ー'), 'i': (1, ''), 'ī': (1, 'ー'), 'u': (2, ''), 'ū': (2, 'ー'), 'e': (3, ''), 'o': (4, '')}
NASAL = set('mnñṇṅṁ')

def units(w):
    """Split into sounds: (consonant, original consonant) / (vowel) / ṁ"""
    w = unicodedata.normalize('NFC', w.lower())
    w = re.sub(r'[^a-zāīūṁṃṅñṭḍṇḷ]', '', w)
    out, i = [], 0
    while i < len(w):
        ch = w[i]
        if ch in VOW:
            out.append(('V', ch)); i += 1; continue
        if ch in 'ṁṃ':
            out.append(('N', 'ṁ')); i += 1; continue
        raw = ch
        if i + 1 < len(w) and w[i + 1] == 'h' and ch in 'kgcjṭḍtdpb':  # aspirates are written like plain consonants
            i += 1
        out.append(('C', BASE.get(raw, raw), raw)); i += 1
    return out

def to_kana(word):
    u = units(word); s = []
    for k, x in enumerate(u):
        nxt = u[k + 1] if k + 1 < len(u) else None
        if x[0] == 'V':
            col, ext = VOW[x[1]]
            prev = u[k - 1] if k else None
            if not prev or prev[0] != 'C':
                s.append(ROW[''][col] + ext)
            continue
        if x[0] == 'N':
            s.append('ン'); continue
        c, raw = x[1], x[2]
        if nxt and nxt[0] == 'V':
            col, ext = VOW[nxt[1]]
            s.append(ROW[c][col] + ext); continue
        if raw in NASAL and nxt and nxt[0] == 'C':          # nasal + consonant
            s.append('ン'); continue
        if nxt and nxt[0] == 'C' and nxt[1] == c and c not in 'yrv':  # double consonant
            s.append('ッ'); continue
        s.append(ALONE.get(c, ''))                         # in other clusters a vowel is added
    return ''.join(s)

if __name__ == '__main__':
    for w in ['nibbāna', 'dhamma', 'appamāda', 'brāhmaṇa', 'saṁsāra', 'arahant', 'bhikkhu', 'kamma', 'citta', 'paññā', 'māra', 'sati', 'Yamakavagga', 'jhāna', 'saṅgha', 'mettā']:
        print(w, to_kana(w))
