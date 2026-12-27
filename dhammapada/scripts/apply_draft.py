#!/usr/bin/env python3
"""Put translations from drafts/chNN_*.py into the chapter files.

  python3 scripts/apply_draft.py 1           # chapter 1, check only
  python3 scripts/apply_draft.py 1 --write
  python3 scripts/apply_draft.py 1 --lang sv --write   # only this language

Use --lang when adding a language: without it every draft file of the chapter is applied again, and the
glosses are rebuilt from the drafts, which removes gloss translations and audio keys added later.

A draft file holds TR = {verse: dict(<lang>='translation', notes_<lang>=[(type, text, basis)])};
see docs/templates/ch01_xx.py. It may also hold D with a gloss, a literal version and notes; then the
glossed words are compared with the Pāli text. Everything is marked "draft".
Entries already checked by a person ("checked" or higher) are not overwritten.
"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_chapters import fold

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
ORDER = ['todo', 'draft', 'checked', 'reviewed', 'verified']

def load_drafts(ch, only=None):
    """Collect D (gloss, literal version, notes) and TR (translations) from all draft files of a chapter."""
    D, TR = {}, {}
    for f in sorted(glob.glob(os.path.join(ROOT, f'drafts/ch{ch:02d}_{only or "*"}.py'))):
        g = {}
        exec(open(f, encoding='utf-8').read(), g)
        for vid, d in g.get('D', {}).items():
            D.setdefault(vid, {}).update(d)
        for vid, t in g.get('TR', {}).items():   # one file per language is possible
            TR.setdefault(vid, {}).update(t)
        if 'META' in g:
            D['_meta'] = g['META']
    for vid, t in TR.items():
        D.setdefault(vid, {}).update(t)
    return D

def load_glossary():
    g = json.load(open(os.path.join(ROOT, '..', 'glossary.json'), encoding='utf-8'))
    idx = {}
    for t in g['terms']:
        for f in t['forms']:
            idx[f] = t['id']
    return idx

def parse_gloss(s):
    out = []
    for line in s.strip().split('\n'):
        parts = [x.strip() for x in line.split('|')]
        pi, en, ja, gr = parts[:4]
        item = {'pi': pi, 'en': en, 'ja': ja, 'grammar': gr}
        for extra in parts[4:]:
            if extra.startswith('term:'):
                item['_term'] = extra[5:]   # term:- removes the link to the glossary, term:<id> sets it
            elif extra.startswith('sandhi:'):
                item['sandhi'] = extra[7:]  # a consonant inserted between words (the m of jeyya-m-attānaṁ); used only for the comparison
        out.append(item)
    return out

def check(v, gloss):
    """Do the glossed words, joined, match the verse?"""
    src = re.sub(r'[^a-z]', '', fold(' '.join(v['pali'])))
    g = re.sub(r'[^a-z]', '', fold(' '.join(x.get('sandhi', '') + x['pi'] for x in gloss)))
    # vowels disappear where words join, so only consonants are compared
    # ṁ may become ñ, n or m, so all nasals count as the same
    cons = lambda s: re.sub(r'[nm]+', 'N', re.sub(r'[aeiou]', '', s))
    return cons(src) == cons(g), cons(src), cons(g)

def main():
    ch = int(sys.argv[1]); write = '--write' in sys.argv
    only = sys.argv[sys.argv.index('--lang') + 1] if '--lang' in sys.argv else None
    D = load_drafts(ch, only)
    if only:   # keep nothing but this language's translation and notes
        D = {k: {x: d[x] for x in (only, 'notes_' + only) if x in d} for k, d in D.items() if not k.startswith('_')}
    GIDX = load_glossary()
    langs = [l['code'] for l in json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']]
    p = os.path.join(ROOT, f'data/chapters/dhp_ch{ch:02d}.json')
    c = json.load(open(p, encoding='utf-8'))
    bad = 0
    if write and '_meta' in D:
        c['intro'] = D['_meta']['intro']
        c['groups'] = D['_meta']['groups']
    for v in c['verses']:
        d = D.get(v['id'])
        if not d:
            print('no draft:', v['id']); continue
        if 'gloss' not in d:  # translation only
            if write:
                for lang in langs:
                    if lang in d and ORDER.index(v['tr_status'].get(lang, 'todo')) <= 1:
                        v['tr'][lang] = d[lang]
                        v['tr_status'][lang] = 'draft'
                for key in sorted(k for k in d if k.startswith('notes_')):   # notes for readers of that language
                    v['notes'] = [n for n in v['notes'] if not (n.get('by') == 'draft' and n['lang'] == key[6:])]
                    v['notes'] += [{'lang': key[6:], 'type': t, 'text': x, 'basis': b, 'by': 'draft'} for t, x, b in d[key]]
            continue
        gloss = parse_gloss(d['gloss'])
        for gw in gloss:  # link to the glossary, unless term: says otherwise
            forced = gw.pop('_term', None)
            key = gw['pi'][3:] if gw['pi'].startswith('na ') else gw['pi']
            if forced is not None:
                if forced != '-':
                    gw['term'] = forced
            elif key in GIDX:
                gw['term'] = GIDX[key]
        ok, a, b = check(v, gloss)
        if not ok:
            bad += 1
            print(f"gloss mismatch {v['id']}:\n  text  {a}\n  gloss {b}")
        if write:
            v['gloss'] = gloss
            if d.get('literal'):
                v['en_literal'] = d['literal']
            for lang in langs:
                if lang in d and ORDER.index(v['tr_status'].get(lang, 'todo')) <= 1:
                    v['tr'][lang] = d[lang]
                    v['tr_status'][lang] = 'draft'
            v['notes'] = [n for n in v['notes'] if n.get('by') != 'draft'] + [
                {'lang': l, 'type': t, 'text': x, 'basis': b, 'by': 'draft'} for l, t, x, b in d.get('notes', [])]
            # notes for readers of one language, e.g. notes_si=[(type, text, basis), ...]
            for key in sorted(k for k in d if k.startswith('notes_')):
                v['notes'] += [{'lang': key[6:], 'type': t, 'text': x, 'basis': b, 'by': 'draft'} for t, x, b in d[key]]
    print(f'{len([k for k in D if not k.startswith("_")])} drafts, gloss mismatches: {bad}')
    if write:
        json.dump(c, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('written', p)

if __name__ == '__main__':
    main()
