#!/usr/bin/env python3
"""List the audio files for the pronunciation of every glossed word, and store the file names in the glosses.

  python3 scripts/make_word_manifest.py           # check only
  python3 scripts/make_word_manifest.py --write

- Words with the same spelling share one file, in both texts.
- File name: dhammapada/words/pi_dhpw_<spelling without diacritics>-<hash>.mp3
  The hash comes from the full spelling, so manasa and mānasā stay apart.
- Pāli is written in Devanagari for a Hindi voice and read a little slowly.
"""
import csv, glob, hashlib, json, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pali_deva import to_deva
from pali_ipa import word_ssml, word_ipa, to_ipa, AZURE_VOICES
from build_chapters import fold

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from site_config import FILES_BASE
R2_PUBLIC = FILES_BASE
VOICE = 'hi-IN-Neural2-A'

# words for which phonetic symbols were tested; the others use Devanagari
CHECK = os.path.join(ROOT, 'data', 'pali_ipa_check.json')
OK_IPA = {w for w, r in json.load(open(CHECK, encoding='utf-8')).items() if r.get('ok')} if os.path.exists(CHECK) else set()

def tts_for(word, deva):
    """(text for the voice, method). Phonetic symbols only for tested words."""
    if word in OK_IPA: return word_ssml(word), 'ipa'
    return f'<speak><prosody rate="85%">{deva}</prosody></speak>', 'deva'

def key_for(word):
    w = unicodedata.normalize('NFC', word.strip().lower())
    slug = re.sub(r'[^a-z]+', '-', fold(w)).strip('-') or 'w'
    h = hashlib.sha1(w.encode('utf-8')).hexdigest()[:6]
    return f'dhammapada/words/pi_dhpw_{slug}-{h}.mp3'

def main():
    write = '--write' in sys.argv
    items, seen, dc_keys = [], {}, set()
    files = sorted(glob.glob(os.path.join(ROOT, 'data/chapters/dhp_ch*.json')))
    for f in files:
        c = json.load(open(f, encoding='utf-8'))
        changed = False
        for v in c['verses']:
            for g in v['gloss']:
                k = key_for(g['pi'])
                if g.get('audio') != k:
                    g['audio'] = k; changed = True
                if k not in seen:
                    seen[k] = True
                    deva = to_deva(g['pi'])
                    items.append({'no': len(items) + 1, 'lang': 'hi', 'kind': 'words', 'id': k.split('/')[-1][:-4],
                                  'title': g['pi'], 'text': g['pi'], 'rom': g['pi'], 'deva': deva,
                                  'tts_text': tts_for(g['pi'], deva)[0], 'tts_method': tts_for(g['pi'], deva)[1],
                                  'voice': VOICE, 'en': g['en'], 'r2_key': k, 'url': f'{R2_PUBLIC}/{k}', 'verified': False})
        if write and changed:
            json.dump(c, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # the glosses of the Dhammacakkappavattana Sutta use the same files
    dc = os.path.join(ROOT, '..', 'dhammacakka', 'data', 'dhammacakka.json')
    if os.path.exists(dc):
        d = json.load(open(dc, encoding='utf-8')); changed = False
        for s in d['sections']:
            for g in s['gloss']:
                k = key_for(g['pi']); dc_keys.add(k)
                if g.get('audio') != k:
                    g['audio'] = k; changed = True
                if k not in seen:
                    seen[k] = True
                    deva = to_deva(g['pi'])
                    items.append({'no': len(items) + 1, 'lang': 'hi', 'kind': 'words', 'id': k.split('/')[-1][:-4],
                                  'title': g['pi'], 'text': g['pi'], 'rom': g['pi'], 'deva': deva,
                                  'tts_text': tts_for(g['pi'], deva)[0], 'tts_method': tts_for(g['pi'], deva)[1],
                                  'voice': VOICE, 'en': g['en'], 'r2_key': k, 'url': f'{R2_PUBLIC}/{k}', 'verified': False,
                                  'source': 'dhammacakka'})
        if write and changed:
            json.dump(d, open(dc, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(items), 'unique words')
    if write:
        p = os.path.join(ROOT, 'audio_manifest', 'pi_dhp_words.json')
        json.dump(items, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('written', p)
    # Words in the male (m) and female (f) Azure voice, in dhammapada/words/<m|f>/.
    # So far for the Dhammacakkappavattana Sutta (--voices-all: all words). Without them the page plays the file above.
    scope = items if '--voices-all' in sys.argv else [x for x in items if x['r2_key'] in dc_keys]
    for v, voice in AZURE_VOICES.items():
        vi = []
        for x in scope:
            k = x['r2_key'].replace('dhammapada/words/', f'dhammapada/words/{v}/')
            vi.append({**{a: x[a] for a in ('lang', 'kind', 'title', 'text', 'rom', 'en')}, 'no': len(vi) + 1, 'id': x['id'] + '_' + v,
                       'tts_text': f'<speak><phoneme alphabet="ipa" ph="{(word_ipa if v == "m" else to_ipa)(x["title"])}">{x["title"]}</phoneme></speak>',
                       'tts_method': 'ipa', 'voice': voice, 'engine': 'azure', 'r2_key': k, 'url': f'{R2_PUBLIC}/{k}', 'verified': False})
        print(f'words-{v}: {len(vi)} words ({voice})')
        if write:
            json.dump(vi, open(os.path.join(ROOT, 'audio_manifest', f'pi_dhp_words_{v}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            # words whose phonetic symbols changed since the audio was made; audio.sh makes them again
            log = os.path.join(ROOT, 'audio_log.csv'); last = {}
            for row in csv.reader(open(log, encoding='utf-8')) if os.path.exists(log) else []:
                if len(row) >= 3: last[row[1]] = row[2]
            regen = [x for x in vi if x['r2_key'] in last and last[x['r2_key']] != x['tts_text']]
            json.dump(regen, open(os.path.join(ROOT, 'audio_manifest', f'words-{v}_dhp_regen.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            print(f'  changed since made: {len(regen)}')

if __name__ == '__main__':
    main()
