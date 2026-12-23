#!/usr/bin/env python3
"""Put the translation of one language (drafts/dc_<lang>.json) into data/dhammacakka.json.

  python3 scripts/apply_tr.py drafts/dc_fr.json            # check only
  python3 scripts/apply_tr.py drafts/dc_fr.json --write

Format: {"_lang": "fr", "tr": {"dc1": "..."}, "titles": {"dc1": "..."}, "plain": {"dc1": "..."}}
  titles: section titles (optional).
  plain: a version in everyday language, stored as a note (optional; for languages whose main text follows the chanting style).
Translations already checked by a person (status "checked" or higher) are never overwritten.
"""
import json, os, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
DATA = os.path.join(ROOT, 'data', 'dhammacakka.json')
SCHEMA = os.path.join(ROOT, '..', 'schema', 'sutta.schema.json')
LOCKED = ('checked', 'reviewed', 'verified')

def main():
    dr = json.load(open(sys.argv[1], encoding='utf-8')); lang = dr['_lang']
    d = json.load(open(DATA, encoding='utf-8')); secs = {s['id']: s for s in d['sections']}
    missing = [s for s in secs if s not in dr['tr']]
    unknown = [s for s in dr['tr'] if s not in secs]
    if unknown: sys.exit(f'unknown section id: {unknown}')
    n = 0
    for sid, text in dr['tr'].items():
        s = secs[sid]
        if s['tr_status'].get(lang) in LOCKED:
            print(f'{sid}: {lang}  is already {s["tr_status"][lang]}; not overwritten'); continue
        if not text.strip(): sys.exit(f'{sid}:  empty translation')
        s['tr'][lang] = text; s['tr_status'][lang] = 'draft'; n += 1
    # section titles, and the plain version as a note of that language
    for sid, title in (dr.get('titles') or {}).items():
        secs[sid][f'title_{lang}'] = title
    for sid, text in (dr.get('plain') or {}).items():
        s = secs[sid]
        s['notes'] = [x for x in s.get('notes', []) if not (x.get('lang') == lang and x.get('type') == 'plain')] + [{'lang': lang, 'type': 'plain', 'text': text}]
    import jsonschema
    jsonschema.validate(d, json.load(open(SCHEMA, encoding='utf-8')))
    print(f'{lang}: {n}  sections' + (f' (still missing: {", ".join(missing)})' if missing else '') + '. schema OK')
    if '--write' in sys.argv:
        json.dump(d, open(DATA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('written', os.path.relpath(DATA, ROOT))

if __name__ == '__main__':
    main()
