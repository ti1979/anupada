#!/usr/bin/env python3
"""Convert VRI's Devanagari files to Roman letters.

A Python version of VRI's own rules (conversion scripts/Deva2Latn.cs in github.com/VipassanaTech/tipitaka-xml).
Only letters are replaced; words and spelling stay as they are.
- a consonant without a vowel sign or virama gets an a
- ं → ṃ, ॰ → . ; ZWJ and ZWNJ are removed
- in verse । → ; and ॥ → . ; elsewhere both → .
- double spaces, and spaces before punctuation, are removed
- only the first letter of a paragraph becomes a capital (capitalize_first), as in VRI's version
"""
import re

D2L = {'ं': 'ṃ', 'अ': 'a', 'आ': 'ā', 'इ': 'i', 'ई': 'ī', 'उ': 'u', 'ऊ': 'ū',
       'ए': 'e', 'ओ': 'o',
       'क': 'k', 'ख': 'kh', 'ग': 'g', 'घ': 'gh', 'ङ': 'ṅ',
       'च': 'c', 'छ': 'ch', 'ज': 'j', 'झ': 'jh', 'ञ': 'ñ',
       'ट': 'ṭ', 'ठ': 'ṭh', 'ड': 'ḍ', 'ढ': 'ḍh', 'ण': 'ṇ',
       'त': 't', 'थ': 'th', 'द': 'd', 'ध': 'dh', 'न': 'n',
       'प': 'p', 'फ': 'ph', 'ब': 'b', 'भ': 'bh', 'म': 'm',
       'य': 'y', 'र': 'r', 'ल': 'l', 'व': 'v', 'स': 's', 'ह': 'h', 'ळ': 'ḷ',
       'ा': 'ā', 'ि': 'i', 'ी': 'ī', 'ु': 'u', 'ू': 'ū', 'े': 'e', 'ो': 'o',
       '्': '',
       'ः': 'ḥ', 'ऋ': 'ṛ', 'ऐ': 'ai', 'औ': 'au', 'श': 'ś', 'ष': 'ṣ',
       'ृ': 'ṛ', 'ै': 'ai', 'ौ': 'au',
       '॰': '.', '‌': '', '‍': ''}
D2L.update({chr(0x0966 + i): str(i) for i in range(10)})

def deva2latn(s, gatha=False):
    s = s.replace('॰…', '…')
    for _ in range(2):
        s = re.sub('([क-ह])([^ा-्a])', r'\1a\2', s)
    s = re.sub('([क-ह])$', r'\1a', s)
    s = ''.join(D2L.get(c, c) for c in s)
    s = s.replace('।', ';' if gatha else '.').replace('॥', '.')
    s = s.replace('  ', ' ')
    for p in ',?!;.':
        s = s.replace(' ' + p, p)
    return s

def capitalize_first(s):
    for i, c in enumerate(s):
        if c.isalpha():
            return s[:i] + c.upper() + s[i + 1:]
    return s
