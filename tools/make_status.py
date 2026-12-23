#!/usr/bin/env python3
"""Write the progress tables in docs/texts.md and the source table in docs/sources.md from the data.

  python3 tools/make_status.py

Only the parts between the <!-- status:... --> marks are replaced. Run it after changing translations
or after updating the VRI files.
"""
import glob, json, os, re
TOP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
load = lambda p: json.load(open(os.path.join(TOP, p), encoding='utf-8'))
LANGS = load('languages.json')['languages']
STEPS = ['draft', 'checked', 'reviewed', 'verified']

dhp = [v for f in sorted(glob.glob(os.path.join(TOP, 'dhammapada/data/chapters/*.json'))) for v in load(os.path.relpath(f, TOP))['verses']]
dc = load('dhammacakka/data/dhammacakka.json')['sections']

def cell(items, code):
    done = [i['tr_status'].get(code) for i in items if i['tr'].get(code)]
    n = {s: done.count(s) for s in STEPS}
    parts = [f'{n[s]} {s}' for s in reversed(STEPS) if n[s]]
    return f'{len(done)} / {len(items)}' + (f' ({", ".join(parts)})' if parts else '')

progress = ['| Language | Dhammapada (verses) | Dhammacakkappavattana Sutta (sections) |', '|---|---|---|']
progress += [f'| {l["name"]} ({l["native"]}) | {cell(dhp, l["code"])} | {cell(dc, l["code"])} |' for l in LANGS]

src = ['| Text | VRI file | VRI version (commit) | Date of that version |', '|---|---|---|---|']
for name, folder, only in [('Dhammapada', 'dhammapada', 's0502m.mul.xml'), ('Dhammapada commentary (story titles only)', 'dhammapada', 's0502a.att.xml'),
                           ('Dhammacakkappavattana Sutta', 'dhammacakka', 's0305m.mul.xml')]:
    s = load(f'{folder}/data/raw/vri/SOURCE.json')[only]
    url = f'{s["repo"]}/blob/{s["commit"]}/{s["path"].replace(" ", "%20")}'
    src.append(f'| {name} | [`{only}`]({url}) | `{s["commit"][:7]}` | {s["commit_date"][:10]} |')

for path, key, rows in [('docs/texts.md', 'progress', progress), ('docs/sources.md', 'sources', src)]:
    p = os.path.join(TOP, path); old = open(p, encoding='utf-8').read()
    a, b = f'<!-- status:{key}:start -->', f'<!-- status:{key}:end -->'
    new, n = re.subn(re.escape(a) + '.*?' + re.escape(b), lambda m: a + '\n' + '\n'.join(rows) + '\n' + b, old, flags=re.S)
    if n != 1: raise SystemExit(f'{path}: marks for "{key}" not found')
    open(p, 'w', encoding='utf-8').write(new)
    print('updated', path)
