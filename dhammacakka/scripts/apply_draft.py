#!/usr/bin/env python3
"""Put a draft (drafts/*.json) into data/dhammacakka.json.

  python3 scripts/apply_draft.py drafts/NAME.json            # check only
  python3 scripts/apply_draft.py drafts/NAME.json --write

Format: {"dc1": {"en_literal": "...", "tr_en": "...", "gloss": [{pi, en, ja, grammar, term?}], "notes": [...]}, ...}
The glossed words must match the words of the Pāli text one by one. Translations are marked "draft".
"""
import json, os, re, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
DATA = os.path.join(ROOT, 'data', 'dhammacakka.json')
SCHEMA = os.path.join(ROOT, '..', 'schema', 'sutta.schema.json')
AUTO = ('source_issue', 'expansion')

def tokens(pali):
    return [w.lower() for w in re.findall(r'[^\s‘’“”–,.?!;()]+', pali)]

def main():
    draft = json.load(open(sys.argv[1], encoding='utf-8'))
    d = json.load(open(DATA, encoding='utf-8')); secs = {s['id']: s for s in d['sections']}; bad = 0
    for sid, x in draft.items():
        s = secs[sid]; want = tokens(s['pali']); got = [g['pi'] for g in x['gloss']]
        if want != got:
            bad += 1
            for i, (a, b) in enumerate(zip(want + [''] * 99, got + [''] * 99)):
                if a != b: print(f'{sid}: {i + 1} : word does not match. text "{a}", gloss "{b}"'); break
            continue
        s['gloss'] = x['gloss']; s['en_literal'] = x['en_literal']; s['tr']['en'] = x['tr_en']; s['tr_status']['en'] = 'draft'
        s['notes'] = [n for n in s['notes'] if n.get('type') in AUTO] + x.get('notes', [])
        print(f'{sid}: {len(got)}  words OK')
    if bad: sys.exit(f'{bad}  sections do not match; nothing written')
    import jsonschema
    jsonschema.validate(d, json.load(open(SCHEMA, encoding='utf-8'))); print('schema OK')
    if '--write' in sys.argv:
        json.dump(d, open(DATA, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('written', os.path.relpath(DATA, ROOT))

if __name__ == '__main__':
    main()
