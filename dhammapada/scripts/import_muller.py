#!/usr/bin/env python3
"""Split F. Max Müller's translation (1881, Project Gutenberg #2017) into verses and store it as "muller".

  python3 scripts/import_muller.py           # check only
  python3 scripts/import_muller.py --write

Source: data/raw/muller/pg2017.txt, unchanged. Project Gutenberg's header and footer are not taken over.
The wording is a historical document and is not corrected.
"""
import glob, json, os, re, sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SRC = os.path.join(ROOT, 'data/raw/muller/pg2017.txt')

def parse():
    t = open(SRC, encoding='utf-8').read().replace('\r\n', '\n')
    body = t.split('*** START OF THE PROJECT GUTENBERG EBOOK', 1)[1].split('***', 1)[1]
    body = body.split('*** END OF THE PROJECT GUTENBERG EBOOK', 1)[0]
    verses, cur, buf = {}, None, []
    def flush():
        if cur:
            text = re.sub(r'\s+', ' ', ' '.join(buf)).strip()
            for n in cur:
                verses[n] = {'text': text, 'shared_with': [m for m in cur if m != n]}
    for line in body.split('\n'):
        m = re.match(r'^(\d+)(?:\s*[,-]\s*(\d+))?\.\s+(.*)', line)
        if m:
            flush()
            a = int(m.group(1)); b = int(m.group(2)) if m.group(2) else a
            cur, buf = list(range(a, b + 1)), [m.group(3)]
        elif re.match(r'^Chapter [IVXL]+\.', line):
            flush(); cur, buf = None, []
        elif cur is not None:
            if line.strip() == '' and buf and buf[-1] == '':
                continue
            buf.append(line.strip())
    flush()
    return verses

def main():
    v = parse()
    missing = [n for n in range(1, 424) if n not in v]
    shared = sorted({n for n, x in v.items() if x['shared_with']})
    print(f'verses found={len(v)} missing={missing} shared(numbered together)={shared}')
    for n in (1, 183, 423):
        print(n, '→', v[n]['text'][:110])
    if '--write' not in sys.argv:
        return
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/chapters/dhp_ch*.json'))):
        c = json.load(open(f, encoding='utf-8'))
        for verse in c['verses']:
            x = v.get(verse['num'])
            if x:
                verse['muller'] = x['text']
                if x['shared_with']:
                    verse['muller_note'] = 'Müller translates verses ' + ', '.join(
                        str(n) for n in sorted([verse['num']] + x['shared_with'])) + ' together.'
        json.dump(c, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('written')

if __name__ == '__main__':
    main()
