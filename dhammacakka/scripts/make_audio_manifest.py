#!/usr/bin/env python3
"""List the audio files to make for the Dhammacakkappavattana Sutta (same format as for the Dhammapada).

- Pāli: the reading text, including the written-out parts, in Devanagari for a Hindi voice, with pauses between sentences.
- Other languages: the translation, read by the voice in languages.json ("tts_by_text" if this text has its own voice, else "tts"). Reading corrections come from
  dhammapada/scripts/tts_readings.json and, for this text only, scripts/tts_readings_dc.json.
- A section too long for one request is split at a sentence end (pi_dc_19_1.mp3, pi_dc_19_2.mp3 …).
- Sections without a translation are left out.
- The short phrases on the home page (data/phrases.json) are added to the Pāli list.

  python3 scripts/make_audio_manifest.py --lang pi en ja     # → audio_manifest/<lang>_dc_manifest.json
"""
import argparse, csv, importlib.util, json, os, re, sys
from xml.sax.saxutils import escape
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
DHP = os.path.join(ROOT, '..', 'dhammapada', 'scripts')
sys.path.insert(1, DHP)
from pali_deva import to_deva
from pali_ipa import phoneme_body, AZURE_VOICES
from site_config import FILES_BASE
_spec = importlib.util.spec_from_file_location('dhp_audio_manifest', os.path.join(DHP, 'make_audio_manifest.py'))
_dhp = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_dhp)
with_readings = _dhp.with_readings                       # reading corrections shared with the Dhammapada
_local = json.load(open(os.path.join(ROOT, 'scripts', 'tts_readings_dc.json'), encoding='utf-8'))
for _l, _rules in _local.items():                        # corrections for this text only
    if not _l.startswith('_') and _rules: _dhp.READ[_l] = _rules + _dhp.READ.get(_l, [])
LANGS = _dhp.LANGS
DATA = os.path.join(ROOT, 'data', 'dhammacakka.json')
OUTDIR = os.path.join(ROOT, 'audio_manifest')
LIMIT = 4500                                             # bytes; a little below Google's limit of 5,000
PI_VOICE = 'hi-IN-Neural2-A'
BREAK = '<break time="550ms"/>'
PI_AZ = {'pi-' + k: v for k, v in AZURE_VOICES.items()}   # pi-m (male) and pi-f (female): Azure voices with phonetic symbols

def key(lang, num, part=None):
    return f'dhammacakka/{lang}_dc_{num:02d}' + (f'_{part}' if part else '') + '.mp3'

def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.?!।])\s+', text) if s.strip()]

def pack(sents, render):
    """Group sentences so that render(group) stays below LIMIT bytes."""
    groups, cur = [], []
    for s in sents:
        if cur and len(render(cur + [s]).encode('utf-8')) > LIMIT:
            groups.append(cur); cur = []
        cur.append(s)
    if cur: groups.append(cur)
    for g in groups:
        if len(render(g).encode('utf-8')) > LIMIT: sys.exit('a single sentence is over the limit: ' + g[0][:60])
    return groups

def pi_ssml(sents):
    out = []
    for s in sents:
        s = re.sub(r'[‘’“”]', '', s); s = re.sub(r'\s*–\s*', ', ', s).strip(' ,')
        out.append(escape(to_deva(s).strip()))
    return '<speak>' + BREAK.join(out) + '</speak>'

def clean(s):
    s = re.sub(r'[‘’“”]', '', s); return re.sub(r'\s*–\s*', ', ', s).strip(' ,')

def pi_ipa_ssml(sents):
    return '<speak>' + BREAK.join(phoneme_body(clean(s)) for s in sents) + '</speak>'

def items_for(s, lang):
    num = s['num']; title = f"Dhammacakkappavattana Sutta {num}"
    if lang in PI_AZ:   # same grouping as pi
        groups = pack(sentences(s['pali']), pi_ssml)
        mk = lambda g, part: {'no': num, 'lang': 'hi', 'kind': 'verses', 'id': s['id'], 'title': title + (f' ({part})' if part else ''),
                              'text': ' '.join(g), 'rom': ' '.join(g), 'tts_text': pi_ipa_ssml(g), 'voice': PI_AZ[lang], 'engine': 'azure', 'en': '',
                              'r2_key': key(lang, num, part), 'url': f'{FILES_BASE}/{key(lang, num, part)}', 'verified': False}
    elif lang == 'pi':
        groups = pack(sentences(s['pali']), pi_ssml)
        mk = lambda g, part: {'no': num, 'lang': 'hi', 'kind': 'verses', 'id': s['id'], 'title': title + (f' ({part})' if part else ''),
                              'text': ' '.join(g), 'rom': ' '.join(g), 'tts_text': pi_ssml(g), 'voice': PI_VOICE, 'en': '',
                              'r2_key': key('pi', num, part), 'url': f'{FILES_BASE}/{key("pi", num, part)}', 'verified': False}
    else:
        t = (s['tr'].get(lang) or '').strip()
        if not t: return []
        sp = r'(?<=[。」』])' if lang == 'ja' else r'(?<=[.?!”’។៕။])\s+'   # ។ ៕ (Khmer) and ။ (Burmese) also end a sentence
        sents = [x for x in re.split(sp, t) if x.strip()]
        groups = pack(sents, lambda g: with_readings(''.join(g) if lang == 'ja' else ' '.join(g), lang))
        join = (lambda g: ''.join(g)) if lang == 'ja' else (lambda g: ' '.join(g))
        mk = lambda g, part: {'no': num, 'lang': lang, 'kind': 'examples', 'id': s['id'],
                              'title': f'{title} ({LANGS[lang]["name"]})' + (f' ({part})' if part else ''), 'text': join(g), 'rom': '',
                              'tts_text': with_readings(join(g), lang), 'voice': (LANGS[lang].get('tts_by_text') or {}).get('dhammacakka') or LANGS[lang]['tts'], 'engine': LANGS[lang].get('engine', 'google'),
                              'en': s['tr'].get('en') or '', 'r2_key': key(lang, num, part), 'url': f'{FILES_BASE}/{key(lang, num, part)}',
                              'tr_status': s['tr_status'].get(lang), 'verified': False}
    if len(groups) == 1: return [mk(groups[0], None)]
    return [mk(g, i + 1) for i, g in enumerate(groups)]

def phrase_items(lang='pi'):
    """The short phrases of the home page (data/phrases.json), read like the sections."""
    ps = json.load(open(os.path.join(ROOT, 'data', 'phrases.json'), encoding='utf-8'))['phrases']
    out = []
    for p in ps:
        k = f'dhammacakka/{lang}_dc_phrase_{p["n"]}.mp3'
        out.append({'no': f'phrase{p["n"]}', 'lang': 'hi', 'kind': 'verses', 'id': f'phrase{p["n"]}', 'title': f'Dhammacakkappavattana Sutta, phrase {p["n"]}',
                    'text': p['pi'], 'rom': p['pi'], 'tts_text': pi_ipa_ssml([p['pi']]) if lang in PI_AZ else pi_ssml([p['pi']]),
                    'voice': PI_AZ.get(lang, PI_VOICE), **({'engine': 'azure'} if lang in PI_AZ else {}), 'en': '',
                    'r2_key': k, 'url': f'{FILES_BASE}/{k}', 'verified': False})
    return out

def logged():
    p = os.path.join(ROOT, 'audio_log.csv'); last = {}
    if os.path.exists(p):
        for row in csv.reader(open(p, encoding='utf-8')):
            if len(row) >= 3: last[row[1]] = row[2]
    return last

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--lang', nargs='*', default=['pi']); a = ap.parse_args()
    d = json.load(open(DATA, encoding='utf-8')); os.makedirs(OUTDIR, exist_ok=True); last = logged()
    for lang in a.lang:
        if lang != 'pi' and lang not in PI_AZ and not (LANGS.get(lang) or {}).get('tts'): sys.exit(f'{lang}: no voice in languages.json')
        items = [x for s in d['sections'] for x in items_for(s, lang)] + (phrase_items(lang) if lang == 'pi' or lang in PI_AZ else [])
        out = os.path.join(OUTDIR, f'{lang}_dc_manifest.json')
        json.dump(items, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        regen = [x for x in items if x['r2_key'] in last and last[x['r2_key']] != x['tts_text']]
        json.dump(regen, open(os.path.join(OUTDIR, f'{lang}_dc_regen.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        big = max(len(x['tts_text'].encode('utf-8')) for x in items) if items else 0
        split = sorted({x['no'] for x in items if x['id'].startswith('dc') and x['r2_key'].count('_') > 2})
        print(f'{lang}: {len(items)}  files → {os.path.relpath(out, ROOT)} (characters: {sum(len(x["text"]) for x in items)}, '
              f'largest request {big} bytes, split sections {split or "none"}, changed {len(regen)})')

if __name__ == '__main__':
    main()
