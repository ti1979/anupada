#!/usr/bin/env python3
"""List the audio files to make for the Dhammapada (text, voice and file name).

  python3 scripts/make_audio_manifest.py                 # Pāli, all chapters → audio_manifest/pi_dhp_manifest.json
  python3 scripts/make_audio_manifest.py --ch 1          # Pāli, chapter 1
  python3 scripts/make_audio_manifest.py --lang en ja    # translations
  python3 scripts/make_audio_manifest.py --lang pi-m     # Pāli, Azure male voice with phonetic symbols (pi-f: female)

- Pāli is written in Devanagari for a Hindi voice, with short pauses.
- Translations use the voice in languages.json; reading corrections come from scripts/tts_readings.json.
- Verses without a translation are left out.
- Verses whose text or reading changed since the audio was made (audio_log.csv) are listed in <lang>_dhp_regen.json.
"""
import argparse, csv, glob, json, os, re, sys
from xml.sax.saxutils import escape
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pali_deva import to_deva
from pali_ipa import phoneme_body, AZURE_VOICES

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from site_config import FILES_BASE
R2_PUBLIC = FILES_BASE
LANGS = {l['code']: l for l in json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']}
READ = json.load(open(os.path.join(ROOT, 'scripts', 'tts_readings.json'), encoding='utf-8'))

def key(lang, num):
    return f'dhammapada/{lang}_dhp_{num:03d}.mp3'

def pali_entry(v):
    # VRI prints two pādas per line; split at the comma so that there is a pause between them
    padas = [p for l in v['pali'] for p in re.split(r'(?<=,)\s+', l) if p.strip()]
    lines = [to_deva(l).strip() for l in padas]
    ssml = '<speak>' + '<break time="450ms"/>'.join(escape(l) for l in lines) + '</speak>'
    k = key('pi', v['num'])
    return {'no': v['num'], 'lang': 'hi', 'kind': 'verses', 'id': v['id'], 'title': f"Dhammapada {v['num']}",
            'text': ' / '.join(v['pali']), 'rom': ' / '.join(v['pali']), 'deva': ' / '.join(lines),
            'tts_text': ssml, 'voice': 'hi-IN-Neural2-A', 'en': '', 'r2_key': k, 'url': f'{R2_PUBLIC}/{k}', 'verified': False}

def pali_ipa_entry(v, code):
    """Pāli read by an Azure voice from phonetic symbols: pi-m (male) or pi-f (female)."""
    padas = [p.strip(' ,;.') for l in v['pali'] for p in re.split(r'(?<=,)\s+', l) if p.strip()]
    k = key(code, v['num'])
    return {'no': v['num'], 'lang': 'hi', 'kind': 'verses', 'id': v['id'], 'title': f"Dhammapada {v['num']}",
            'text': ' / '.join(v['pali']), 'rom': ' / '.join(v['pali']),
            'tts_text': '<speak>' + '<break time="450ms"/>'.join(phoneme_body(p) for p in padas) + '</speak>',
            'voice': AZURE_VOICES[code[3:]], 'engine': 'azure', 'en': '', 'r2_key': k, 'url': f'{R2_PUBLIC}/{k}', 'verified': False}

def with_readings(text, lang):
    """SSML with <sub alias> for words that need a reading correction; plain text if there are none."""
    rules = sorted(READ.get(lang, []), key=lambda r: -len(r[0]))
    if not rules:
        return text
    pat = re.compile('|'.join(f'({p})' for p, _ in rules))
    hit = False
    def rep(m):
        nonlocal hit; hit = True
        return f'<sub alias="{rules[m.lastindex - 1][1]}">{m.group(0)}</sub>'
    parts, last = [], 0
    for m in pat.finditer(text):
        parts.append(escape(text[last:m.start()])); parts.append(rep(m)); last = m.end()
    parts.append(escape(text[last:]))
    return '<speak>' + ''.join(parts) + '</speak>' if hit else text

def tr_entry(v, lang):
    t = (v['tr'].get(lang) or '').strip()
    if not t:
        return None
    k = key(lang, v['num'])
    return {'no': v['num'], 'lang': lang, 'kind': 'examples', 'id': v['id'],
            'title': f"Dhammapada {v['num']} ({LANGS[lang]['name']})", 'text': t, 'rom': ' / '.join(v['pali']),
            'tts_text': with_readings(t, lang), 'voice': LANGS[lang]['tts'], 'engine': LANGS[lang].get('engine', 'google'), 'en': v['tr'].get('en') or '',
            'r2_key': k, 'url': f'{R2_PUBLIC}/{k}', 'tr_status': v['tr_status'].get(lang), 'verified': False}

def logged():
    """The text last used for each file, from audio_log.csv."""
    p = os.path.join(ROOT, 'audio_log.csv'); last = {}
    if os.path.exists(p):
        for row in csv.reader(open(p, encoding='utf-8')):
            if len(row) >= 3:
                last[row[1]] = row[2]
    return last

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--ch', type=int); ap.add_argument('--lang', nargs='*', default=['pi'])
    a = ap.parse_args()
    verses = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/chapters/dhp_ch*.json'))):
        c = json.load(open(f, encoding='utf-8'))
        if not a.ch or c['chapter'] == a.ch:
            verses += c['verses']
    last = logged()
    for lang in a.lang:
        if not lang.startswith('pi') and not (LANGS.get(lang) or {}).get('tts'):
            sys.exit(f'{lang}: no TTS voice in languages.json')
        items = [pali_entry(v) if lang == 'pi' else pali_ipa_entry(v, lang) if lang in ('pi-m', 'pi-f') else tr_entry(v, lang) for v in verses]
        items = [x for x in items if x]
        name = f'{lang}_dhp_ch{a.ch:02d}.json' if a.ch else f'{lang}_dhp_manifest.json'
        out = os.path.join(ROOT, 'audio_manifest', name)
        json.dump(items, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        regen = [x for x in items if x['r2_key'] in last and last[x['r2_key']] != x['tts_text']]
        json.dump(regen, open(os.path.join(ROOT, 'audio_manifest', f'{lang}_dhp_regen.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        subs = sum(x['tts_text'].count('<sub ') for x in items)
        print(f'{lang}: {len(items)} entries → {os.path.relpath(out, ROOT)}; readings fixed: {subs}; changed since last made: {len(regen)}')

if __name__ == '__main__':
    main()
