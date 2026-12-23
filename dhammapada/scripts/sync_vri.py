#!/usr/bin/env python3
"""Compare our copies of VRI's Dhammapada files with the current version.

  python3 scripts/sync_vri.py                      # compare only
  python3 scripts/sync_vri.py --update             # take over VRI's version and note the change
  python3 scripts/sync_vri.py --update --rebuild   # also rebuild the chapters and list the verses concerned

VRI's terms: free for non-commercial use, credit VRI, keep in sync (README of github.com/VipassanaTech/tipitaka-xml).
Meant to be run twice a month. Changes are written to data/raw/vri/CHANGES.md. The text is never edited here;
translations and glosses of changed verses have to be checked by a person.
"""
import datetime, hashlib, json, os, re, subprocess, sys, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vri_deva import deva2latn

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
RAW = os.path.join(ROOT, 'data', 'raw', 'vri')
REPO = 'VipassanaTech/tipitaka-xml'
# VRI makes its corrections in the Devanagari files (deva master); the other scripts are generated from them.
# So we take those files and convert them with VRI's rules (vri_deva.py).
FILES = ['deva master/s0502m.mul.xml', 'deva master/s0502a.att.xml']   # text, and commentary (story titles)

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'anupada-sync'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()

def latest_commit(path):
    d = json.loads(get(f'https://api.github.com/repos/{REPO}/commits?path={urllib.parse.quote(path)}&per_page=1'))
    return d[0]['sha'], d[0]['commit']['committer']['date'], d[0]['commit']['message'].splitlines()[0]

def verses(xml_bytes):
    """Verse number → lines without notes and page marks, for the comparison."""
    x = xml_bytes.decode('utf-16')
    x = re.sub(r'<pb[^>]*/>', '', x); x = re.sub(r'<note>.*?</note>', '', x, flags=re.S)
    out, cur = {}, None
    for m in re.finditer(r'<p rend="(hangnum|gatha1|gatha2|gatha3|gathalast)"(?: n="(\d+)")?>(.*?)</p>', x, re.S):
        if m.group(1) == 'hangnum':
            cur = int(m.group(2)); out[cur] = []
        elif cur:
            out[cur].append(re.sub(r'\s+', ' ', deva2latn(re.sub(r'<[^>]+>', '', m.group(3)), gatha=True)).strip())
    return out

def main():
    update = '--update' in sys.argv
    os.makedirs(RAW, exist_ok=True)
    report, changed_any = [], False
    src = {}
    p = os.path.join(RAW, 'SOURCE.json')
    if os.path.exists(p):
        src = json.load(open(p, encoding='utf-8'))
    for path in FILES:
        sha, date, msg = latest_commit(path)
        name = os.path.basename(path)
        local = os.path.join(RAW, name)
        old = open(local, 'rb').read() if os.path.exists(local) else b''
        new = get(f'https://raw.githubusercontent.com/{REPO}/{sha}/{urllib.parse.quote(path)}')
        if old == new:
            report.append(f'{name}: no change (VRI {sha[:7]} {date[:10]})'); continue
        changed_any = True
        diff = []
        if old and name.startswith('s0502m'):
            a, b = verses(old), verses(new)
            diff = [n for n in sorted(set(a) | set(b)) if a.get(n) != b.get(n)]
        report.append(f'{name}: changed (VRI {sha[:7]} {date[:10]} "{msg}")' +
                      (f' verses with changed text: {", ".join(map(str, diff)) or "none (only notes or format)"}' if old else ' first download'))
        if update:
            open(local, 'wb').write(new)
            src[name] = {'repo': f'https://github.com/{REPO}', 'path': path, 'commit': sha, 'commit_date': date,
                         'commit_message': msg, 'sha256': hashlib.sha256(new).hexdigest(),
                         'downloaded': datetime.date.today().isoformat()}
            with open(os.path.join(RAW, 'CHANGES.md'), 'a', encoding='utf-8') as f:
                f.write(f'- {datetime.date.today()} {name}: VRI {sha[:7]} ({date[:10]}) {msg}'
                        + (f' — verses changed: {diff}' if diff else '') + '\n')
    if update and changed_any:
        src['_terms'] = ('VRI: these files are made freely available for non-commercial use; attribute the '
                         'Vipassana Research Institute; keep in sync with the repository. Do not edit these files.')
        json.dump(src, open(os.path.join(RAW, 'SOURCE.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\n'.join(report))
    if update and changed_any and '--rebuild' in sys.argv:
        subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'build_chapters.py'), '--write'], check=True)
        for n in range(1, 27):
            subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'apply_draft.py'), str(n)])

if __name__ == '__main__':
    main()
