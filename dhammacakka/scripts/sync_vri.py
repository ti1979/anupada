#!/usr/bin/env python3
"""Compare our copy of VRI's file with the current version (Saṃyutta Nikāya, Mahāvagga, which contains SN 56.11).

  python3 scripts/sync_vri.py            # compare only
  python3 scripts/sync_vri.py --update   # take over VRI's version; then run build_sutta.py

Meant to be run twice a month. The text itself is never edited here.
"""
import datetime, hashlib, json, os, re, sys, urllib.parse
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import importlib.util
DHP_SCRIPTS = os.path.join(ROOT, '..', 'dhammapada', 'scripts')
sys.path.insert(1, DHP_SCRIPTS)
_spec = importlib.util.spec_from_file_location('dhp_sync_vri', os.path.join(DHP_SCRIPTS, 'sync_vri.py'))
_dhp = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_dhp)
get, latest_commit, REPO = _dhp.get, _dhp.latest_commit, _dhp.REPO   # reuse the download functions of the Dhammapada script
from vri_deva import deva2latn
RAW = os.path.join(ROOT, 'data', 'raw', 'vri')
FILES = ['deva master/s0305m.mul.xml']                    # Saṃyuttanikāya, Mahāvaggapāḷi
SUTTA_HEAD = 'dhammacakkappavattanasuttaṃ'

def sutta_text(xml_bytes):
    """Only the part with this discourse, to see whether its text changed."""
    x = deva2latn(xml_bytes.decode('utf-16'))
    m = re.search(r'<p rend="subhead"[^>]*>[^<]*' + SUTTA_HEAD + r'</p>', x)
    if not m: return None
    end = x.rfind('<p', 0, x.find('rend="subhead"', m.end()))
    return re.sub(r'\s+', ' ', re.sub(r'<pb[^>]*/>', '', x[m.start():end]))

def main():
    update = '--update' in sys.argv
    os.makedirs(RAW, exist_ok=True)
    p = os.path.join(RAW, 'SOURCE.json')
    src = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    report, changed = [], False
    for path in FILES:
        sha, date, msg = latest_commit(path)
        name = os.path.basename(path); local = os.path.join(RAW, name)
        old = open(local, 'rb').read() if os.path.exists(local) else b''
        new = get(f'https://raw.githubusercontent.com/{REPO}/{sha}/{urllib.parse.quote(path)}')
        if old == new:
            report.append(f'{name}: no change (VRI {sha[:7]} {date[:10]})'); continue
        changed = True
        if old:
            same = sutta_text(old) == sutta_text(new)
            report.append(f'{name}: changed (VRI {sha[:7]} {date[:10]} "{msg}"). This discourse: {"unchanged" if same else "changed; run build_sutta.py and check the translations"}')
        else:
            report.append(f'{name}: first download (VRI {sha[:7]} {date[:10]})')
        if update:
            open(local, 'wb').write(new)
            src[name] = {'repo': f'https://github.com/{REPO}', 'path': path, 'commit': sha, 'commit_date': date,
                         'commit_message': msg, 'sha256': hashlib.sha256(new).hexdigest(),
                         'downloaded': datetime.date.today().isoformat()}
            with open(os.path.join(RAW, 'CHANGES.md'), 'a', encoding='utf-8') as f:
                f.write(f'- {datetime.date.today()} {name}: VRI {sha[:7]} ({date[:10]}) {msg}\n')
    if update and changed:
        src['_terms'] = ('VRI: these files are made freely available for non-commercial use; attribute the '
                         'Vipassana Research Institute; keep in sync with the repository. Do not edit these files.')
        json.dump(src, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\n'.join(report))

if __name__ == '__main__':
    main()
