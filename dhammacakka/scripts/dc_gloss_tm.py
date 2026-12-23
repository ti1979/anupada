#!/usr/bin/env python3
"""Fill in the word-by-word gloss of the Dhammacakkappavattana Sutta in one language.

  python3 scripts/dc_gloss_tm.py todo  --lang th                                    # English meanings that still need a translation
  python3 scripts/dc_gloss_tm.py merge --lang th drafts/dc_gloss_th.json [--write]  # add new ones to the shared word list
  python3 scripts/dc_gloss_tm.py apply --lang th [--write]                          # fill the gloss from the list

The word list ../dhammapada/data/gloss_tm/<lang>.json is shared with the Dhammapada (see dhammapada/scripts/gloss_tm.py).
Existing entries are not changed.
"""
import argparse, json, os, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
DATA = os.path.join(ROOT, 'data', 'dhammacakka.json')
TMDIR = os.path.join(ROOT, '..', 'dhammapada', 'data', 'gloss_tm')
SCHEMA = os.path.join(ROOT, '..', 'schema', 'sutta.schema.json')

def load(p): return json.load(open(p, encoding='utf-8'))
def dump(o, p): json.dump(o, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
def pick(tm, g): return tm['overrides'].get(f"{g['pi']}|{g['en']}") or tm['entries'].get(g['en'])

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['todo', 'merge', 'apply']); ap.add_argument('file', nargs='?')
    ap.add_argument('--lang', required=True); ap.add_argument('--write', action='store_true'); a = ap.parse_intermixed_args()
    tmp = os.path.join(TMDIR, f'{a.lang}.json'); tm = load(tmp); d = load(DATA)
    if a.cmd == 'todo':
        seen = {}
        for s in d['sections']:
            for g in s['gloss']:
                if not pick(tm, g) and g['en'] not in seen: seen[g['en']] = (s['id'], g['pi'], g.get('ja', ''))
        for en, (sid, pi, ja) in seen.items(): print(f'{sid}\t{pi}\t{en}\t{ja}')
        print(f'{len(seen)} meanings', file=sys.stderr); return
    if a.cmd == 'merge':
        new = load(a.file)['entries']; added = kept = 0
        for en, t in new.items():
            if en in tm['entries']:
                if tm['entries'][en] != t: print(f'already in the list (kept): {en} = {tm["entries"][en]} (new proposal: {t})')
                kept += 1; continue
            tm['entries'][en] = t; added += 1
        print(f'{a.lang}: {added} added, {kept} already there ({len(tm["entries"])} in the list)')
        if a.write: dump(tm, tmp); print('written', os.path.relpath(tmp, ROOT))
        return
    n = miss = 0
    for s in d['sections']:
        for g in s['gloss']:
            t = pick(tm, g)
            if t: g[a.lang] = t; n += 1
            else: g.pop(a.lang, None); miss += 1
    import jsonschema; jsonschema.validate(d, load(SCHEMA))
    print(f'{a.lang}: {n} words filled, {miss} words without a translation. schema OK')
    if a.write: dump(d, DATA); print('written', os.path.relpath(DATA, ROOT))

if __name__ == '__main__':
    main()
