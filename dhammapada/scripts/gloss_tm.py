#!/usr/bin/env python3
"""Fill in the word-by-word glosses of a language from a word list.

The Dhammapada has 5,544 glossed words but only about 2,500 different English meanings. Each meaning is
translated once in data/gloss_tm/<lang>.json:
  {"verified": false, "entries": {"<English>": "<translation>"}, "overrides": {"<pi>|<English>": "<translation>"}}
"overrides" is for the same English word that needs different translations.

  python3 scripts/gloss_tm.py todo --lang my --chapters 1-3 [--json out.json]   # meanings still without a translation
  python3 scripts/gloss_tm.py apply --lang my [--write]                          # fill the glosses from the list
  python3 scripts/gloss_tm.py stats                                              # progress of every language
"""
import argparse, json, os, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
TM = os.path.join(ROOT, 'data/gloss_tm')

def chapters():
    for c in range(1, 27):
        p = os.path.join(ROOT, f'data/chapters/dhp_ch{c:02d}.json')
        yield c, p, json.load(open(p, encoding='utf-8'))

def load_tm(lang):
    p = os.path.join(TM, f'{lang}.json')
    if os.path.exists(p): return json.load(open(p, encoding='utf-8'))
    return {'_note': f'Word list for the glosses ({lang}). AI draft, not yet checked by a native reader.', 'verified': False,
            'entries': {}, 'overrides': {}}

def save_tm(lang, tm):
    tm['entries'] = dict(sorted(tm['entries'].items(), key=lambda kv: kv[0].lower()))
    json.dump(tm, open(os.path.join(TM, f'{lang}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

def add(lang, entries, overrides=None):
    """Add translations to the list (replaces existing ones)."""
    tm = load_tm(lang); tm['entries'].update(entries); tm['overrides'].update(overrides or {}); save_tm(lang, tm)
    return len(tm['entries'])

def rng(s):
    a, _, b = s.partition('-'); return range(int(a), int(b or a) + 1)

def todo(a):
    tm = load_tm(a.lang); seen = {}; chs = set(rng(a.chapters)) if a.chapters else None
    for c, _, d in chapters():
        for v in d['verses']:
            for g in v['gloss']:
                en = g['en']
                if en in tm['entries'] or en in seen: 
                    if en in seen and len(seen[en]['pi']) < 3 and g['pi'] not in seen[en]['pi']: seen[en]['pi'].append(g['pi'])
                    continue
                seen[en] = {'en': en, 'ja': g.get('ja', ''), 'pi': [g['pi']], 'first': v['id'], 'ch': c, 'term': g.get('term')}
    out = [x for x in seen.values() if chs is None or x['ch'] in chs]
    if a.json: json.dump(out, open(a.json, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    else:
        for x in out: print(f"{x['first']}\t{x['en']}\t{x['ja']}\t{', '.join(x['pi'])}")
    print(f'# {len(out)} meanings ({len(seen)} without a translation in total)', file=sys.stderr)

def apply(a):
    tm = load_tm(a.lang); n = miss = 0
    for c, p, d in chapters():
        for v in d['verses']:
            for g in v['gloss']:
                t = tm['overrides'].get(f"{g['pi']}|{g['en']}") or tm['entries'].get(g['en'])
                if t: g[a.lang] = t; n += 1
                else: g.pop(a.lang, None); miss += 1
        if a.write: json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{a.lang}: {n} words filled, {miss} without a translation' + (' (saved)' if a.write else ' (use --write to save)'))

def stats(a):
    langs = [l['code'] for l in json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages'] if l['code'] not in ('en', 'ja')]
    uniq = {g['en'] for _, _, d in chapters() for v in d['verses'] for g in v['gloss']}
    for l in langs:
        tm = load_tm(l); print(f'{l}: {sum(1 for u in uniq if u in tm["entries"])}/{len(uniq)}')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    t = sub.add_parser('todo'); t.add_argument('--lang', required=True); t.add_argument('--chapters'); t.add_argument('--json')
    ap_ = sub.add_parser('apply'); ap_.add_argument('--lang', required=True); ap_.add_argument('--write', action='store_true')
    sub.add_parser('stats')
    a = ap.parse_args(); {'todo': todo, 'apply': apply, 'stats': stats}[a.cmd](a)
