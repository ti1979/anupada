#!/usr/bin/env python3
"""French text → phonemes (symbols of the wav2vec2-xlsr-53-espeak model), word by word.

Uses espeak-ng (-v fr): the command if installed, otherwise the Python package espeakng-loader.
Words are converted one at a time, so liaison is not covered.
Pāli words in the text are converted with pali_phon, plus the way a French reader would say them.
"""
import ctypes, functools, os, re, shutil, subprocess, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pali_phon import to_ipa as pali_ipa

PALI_MARK = set('āīūṃṅñṭḍṇḷ')
PALI = {'dhamma', 'yama', 'tagara', 'muni', 'gotama', 'atula', 'kusa', 'sindh', 'arahant', 'arahants', 'kamma',
        'sakka', 'upaka', 'bhikkhu', 'sekha', 'nātha', 'thera', 'samatha', 'vipassanā', 'brahmā', 'dhammā'}
ALT = {'ɥ': 'y', 'ɐ': 'a', 'ɚ': 'ə'}       # replacements for symbols the model does not know

def words(text):
    t = unicodedata.normalize('NFC', text).replace(' ', ' ').replace(' ', ' ').replace('—', ' ').replace('–', ' ')
    out = []
    for w in t.split():
        w2 = re.sub(r"[«»“”\"(),.;:!?\[\]]", '', w)
        if w2 and w2 not in ("'", '’', '-'): out.append(w2)
    return out

def is_pali(w):
    lw = w.lower().strip('’\'')
    return bool(PALI_MARK & set(lw)) or lw in PALI

@functools.lru_cache(maxsize=None)
def _lib():
    import espeakng_loader as e
    lib = ctypes.cdll.LoadLibrary(e.get_library_path())
    lib.espeak_Initialize.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
    lib.espeak_Initialize(0x02, 0, e.get_data_path().encode(), 0)
    lib.espeak_SetVoiceByName.argtypes = [ctypes.c_char_p]; lib.espeak_SetVoiceByName(b'fr')
    lib.espeak_TextToPhonemes.restype = ctypes.c_char_p
    lib.espeak_TextToPhonemes.argtypes = [ctypes.POINTER(ctypes.c_void_p), ctypes.c_int, ctypes.c_int]
    return lib

@functools.lru_cache(maxsize=None)
def espeak(word, voice='fr'):
    if shutil.which('espeak-ng'):
        raw = subprocess.run(['espeak-ng', '-q', '-v', voice, '--ipa', '--sep=_', word],
                             capture_output=True, text=True).stdout
    else:
        lib = _lib(); b = ctypes.create_string_buffer(word.encode()); p = ctypes.c_void_p(ctypes.addressof(b)); parts = []
        while p.value:
            r = lib.espeak_TextToPhonemes(ctypes.byref(p), 1, 0x02 | (ord('_') << 8))
            if r: parts.append(r.decode())
        raw = ' '.join(parts)
    ph = [ALT.get(x, x) for x in re.sub(r'[ˈˌ\-]', '', raw).replace(' ', '_').replace('\n', '_').split('_') if x.strip()]
    return ph

def word_ipa(w):
    """[(name of the reading, phonemes)]. Pāli words get two: as in Pāli, and as a French reader."""
    if is_pali(w):
        from score_rec import accent_variant
        p = pali_ipa(w.strip('’\''))
        return [('pali', p), ('fr', [x for x in accent_variant(p, 'fr') if x])]
    return [('fr', espeak(w))]

if __name__ == '__main__':
    for t in ['Tout ce que nous vivons a l’esprit pour guide ; l’esprit en est le maître.',
              '« Il m’a insulté » : chez ceux qui entretiennent de telles pensées, la haine ne s’apaise pas.',
              'le Nibbāna, le Dhamma, Māra, les arahants, huit, bœuf']:
        print(t); print('  ', [(w, ' '.join(word_ipa(w)[0][1])) for w in words(t)])
