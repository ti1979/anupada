#!/usr/bin/env python3
"""Build the chapter files data/chapters/ from VRI's source files.

  python3 scripts/build_chapters.py           # check only
  python3 scripts/build_chapters.py --write

- Text: data/raw/vri/s0502m.mul.xml (Devanagari), converted to Roman letters with VRI's own rules (vri_deva.py).
  Only the script changes; words, spelling and punctuation are VRI's. Errors are reported to VRI, not corrected here.
- Also taken over: VRI's notes on other readings, and the pages of four printed editions
  (M Myanmar, V VRI, P PTS, T Thai).
- Story titles come from the headings of the commentary (s0502a.att.xml).
- Glosses, translations, notes and other fields made by hand are kept.
"""
import json, glob, os, re, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from vri_deva import deva2latn, capitalize_first
ROOT = os.path.normpath(os.path.join(HERE, '..'))
RAW = os.path.join(ROOT, 'data', 'raw', 'vri')
OUT = os.path.join(ROOT, 'data', 'chapters')
# languages are listed in languages.json
LANGS = [l['code'] for l in json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']]
LANG_TTS = {l['code']: l.get('tts') for l in json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']}

# chapter names in English and Japanese (not yet checked by a specialist)
CH = [
 ('Pairs','双品'),('Heedfulness','不放逸品'),('The Mind','心品'),('Flowers','華品'),
 ('The Fool','愚品'),('The Wise','賢品'),('The Arahant','阿羅漢品'),('Thousands','千品'),
 ('Wrongdoing','悪品'),('The Rod','刀杖品'),('Old Age','老品'),('The Self','自己品'),
 ('The World','世間品'),('The Buddha','仏陀品'),('Happiness','安楽品'),('The Dear','愛好品'),
 ('Anger','忿怒品'),('Stains','垢穢品'),('The Just','法住品'),('The Path','道品'),
 ('Miscellaneous','雑品'),('Hell','地獄品'),('The Elephant','象品'),('Craving','愛欲品'),
 ('The Monk','比丘品'),('The Brahmin','婆羅門品')]

def source_commit():
    try:
        return json.load(open(os.path.join(RAW, 'SOURCE.json'), encoding='utf-8'))['s0502m.mul.xml']['commit']
    except Exception:
        return ''

META = {
    'schema_version': '1.1',
    'text': 'Dhammapada',
    'source': 'Chaṭṭha Saṅgāyana Tipiṭaka, Vipassana Research Institute (tipitaka.org); Devanāgarī master file transliterated with VRI\'s own rules',
    'source_commit': source_commit(),
    'license': 'Pāli text: VRI, free for non-commercial use with attribution (not covered by this project\'s licence). Translations, glosses, notes: CC BY-NC-SA 4.0 (Anupada — Amblery and contributors). See LICENSE.',
    'built': __import__('datetime').date.today().isoformat(),
}

FOLD = str.maketrans({'ā':'a','ī':'i','ū':'u','ṁ':'m','ṃ':'m','ṅ':'n','ñ':'n','ṭ':'t',
                      'ḍ':'d','ṇ':'n','ḷ':'l','Ā':'A','Ī':'I','Ū':'U','Ṭ':'T','Ḍ':'D',
                      'Ṇ':'N','Ḷ':'L','Ñ':'N','Ṅ':'N'})

def fold(s):
    s = unicodedata.normalize('NFC', s).translate(FOLD)
    return re.sub(r'[^a-z ]', '', s.lower()).strip()

def read_xml(name):
    return open(os.path.join(RAW, name), encoding='utf-16').read()

def lat(t, gatha=False):
    """Remove the tags, convert to Roman letters and tidy the spaces."""
    t = re.sub(r'<[^>]+>', '', t)
    t = deva2latn(t, gatha=gatha)
    return re.sub(r'\s+([,;.?!])', r'\1', re.sub(r'\s+', ' ', t)).strip()

def stories(verse_first_lines):
    """Story titles of the commentary → numbers of their verses.
    Matched by the verse numbers in the commentary; verses without a number (such as verse 2) are matched by
    their position or by their first line."""
    x = read_xml('s0502a.att.xml')
    x = x[x.index('rend="chapter"'):]          # skip the introduction (ganthārambha)
    secs, out = [], {}                         # secs: [(title, folded text)]
    parts = re.split(r'<p rend="subhead">(.*?)</p>', x)
    for i in range(1, len(parts), 2):
        title = capitalize_first(re.sub(r'^\d+\.\s*', '', lat(parts[i])))
        body = parts[i + 1]
        secs.append((title, fold(lat(re.sub(r'<note>.*?</note>', '', body, flags=re.S)))))
        for n in re.findall(r'<p rend="hangnum" n="(\d+)">', body):
            out.setdefault(int(n), len(secs) - 1)
    for n in range(1, 424):
        if n in out:
            continue
        lo = max([out[k] for k in out if k < n] or [0]); hi = min([out[k] for k in out if k > n] or [len(secs) - 1])
        if hi - lo == 2:
            out[n] = lo + 1
        else:
            key = fold(verse_first_lines[n])
            hit = [i for i in range(lo, hi + 1) if key and key in secs[i][1]]
            out[n] = hit[0] if hit else lo
    return {n: secs[i][0] for n, i in out.items()}

def build():
    x = read_xml('s0502m.mul.xml')
    pages = {}                                   # current page in each printed edition
    chapters = []
    vaggas = re.findall(r'<div id="kn2_(\d+)"[^>]*type="vagga">(.*?)</div>', x, re.S)
    assert len(vaggas) == 26, len(vaggas)
    for n_str, body in vaggas:
        n = int(n_str)
        title_pi = capitalize_first(re.sub(r'^\d+\.\s*', '', lat(re.search(r'<head rend="chapter">(.*?)</head>', body).group(1))))
        end = re.search(r'<trailer rend="centre">(.*?)</trailer>', body)
        verses, cur = [], None
        closing = []
        for m in re.finditer(r'<pb ed="(\w)" n="([\d.]+)"\s*/>|<p rend="(\w+)"(?: n="(\d+)")?>(.*?)</p>', body, re.S):
            if m.group(1):
                pages[m.group(1)] = m.group(2); continue
            rend, num, inner = m.group(3), m.group(4), m.group(5)
            if rend == 'hangnum':
                cur = {'num': int(num), 'lines': [], 'variants': [], 'pages': dict(pages)}
                verses.append(cur); continue
            for pm in re.finditer(r'<pb ed="(\w)" n="([\d.]+)"\s*/>', inner):
                pages[pm.group(1)] = pm.group(2)
                if cur is not None:   # page break inside a verse: use this page if the verse has none yet
                    cur['pages'].setdefault(pm.group(1), pm.group(2))
            if cur is None or not rend.startswith('gatha'):
                continue
            notes = re.findall(r'<note>(.*?)</note>', inner, re.S)
            text = capitalize_first(lat(re.sub(r'<note>.*?</note>', '', inner, flags=re.S), gatha=True))
            cur['lines'].append(text)
            for note in notes:
                cur['variants'].append({'line': len(cur['lines']), 'note': lat(note)})
        if n == 26:   # the closing verses of the whole text follow the last chapter
            tail = x[x.index(body) + len(body):]
            tail = tail[:tail.index('</body>')]
            for cm in re.finditer(r'<p rend="(\w+)">(.*?)</p>', tail, re.S):
                rend, inner = cm.group(1), cm.group(2)
                if rend == 'centre':
                    closing.append({'class': 'centre', 'text': lat(inner)}); continue
                for note in re.findall(r'<note>(.*?)</note>', inner, re.S):
                    closing.append({'class': 'note', 'text': lat(note).replace('§', ' / ')})
                t = lat(re.sub(r'<note>.*?</note>', '', inner, flags=re.S), gatha=rend.startswith('gatha'))
                if t:
                    closing.append({'class': rend, 'text': capitalize_first(t)})
        items = []
        for v in verses:
            num = v['num']
            p_page = v['pages'].get('P')
            items.append({
                'id': f'dhp{num}', 'num': num, 'chapter': n,
                'story_pi': None,
                'pali': v['lines'],
                'pali_folded': fold(' '.join(v['lines'])),
                'variants': v['variants'],
                'pages': v['pages'],          # page in each printed edition (volume.page)
                'pts_page': int(p_page.split('.')[1]) if p_page else None,
                'gloss': [],
                'en_literal': None,
                'muller': None,
                'corrections': [],
                'tr': {l: None for l in LANGS},
                'tr_status': {l: 'todo' for l in LANGS},
                'notes': [], 'qa': [],
                'links': {
                    'vri': f'https://tipitaka.org/romn/cscd/s0502m.mul{n-1}.xml',
                },
                'audio': {'pi': f'dhammapada/pi_dhp_{num:03d}.mp3'},
                'verified': False,
            })
        a, b = items[0]['num'], items[-1]['num']
        chapters.append({
            'meta': META,
            'chapter': n, 'range': f'{a}-{b}', 'title_pi': title_pi,
            'title_en': CH[n-1][0], 'title_ja': CH[n-1][1], 'titles_verified': False,
            'verse_count': len(items), 'end_pi': capitalize_first(lat(end.group(1))) if end else None,
            'closing_pi': closing or None, 'markers_pi': None, 'verses': items,
        })
    first = {v['num']: v['pali'][0] for c in chapters for v in c['verses']}
    story_of = stories(first)
    for c in chapters:
        for v in c['verses']:
            v['story_pi'] = story_of.get(v['num'])
    return chapters

RANGES = ['1-20','21-32','33-43','44-59','60-75','76-89','90-99','100-115','116-128','129-145','146-156','157-166','167-178',
          '179-196','197-208','209-220','221-234','235-255','256-272','273-289','290-305','306-319','320-333','334-359','360-382','383-423']
def items_range(n):
    return RANGES[n-1]   # verses of each chapter

def merge(new, old):
    """Keep the fields made by hand."""
    keep = ['gloss', 'notes', 'qa', 'verified', 'en_literal', 'muller', 'muller_note', 'corrections']  # the audio keys of the gloss are kept here too
    oldv = {v['id']: v for v in old.get('verses', [])}
    for v in new['verses']:
        o = oldv.get(v['id'])
        if not o:
            continue
        for k in keep:
            if o.get(k):
                v[k] = o[k]
        for l in LANGS:
            if o.get('tr', {}).get(l):
                v['tr'][l] = o['tr'][l]
                v['tr_status'][l] = o.get('tr_status', {}).get(l, 'draft')
                if (LANG_TTS.get(l)):  # languages with a translation and a voice also get the audio file name
                    v['audio'][l] = f"dhammapada/{l}_dhp_{v['num']:03d}.mp3"
    for k in ['title_en', 'title_ja', 'titles_verified', 'intro', 'groups']:
        if k in old:
            new[k] = old[k]
    return new

def main():
    chs = build()
    total = sum(c['verse_count'] for c in chs)
    assert len(chs) == 26, len(chs)
    assert total == 423, total
    for c in chs:
        nums = [v['num'] for v in c['verses']]
        assert nums == list(range(nums[0], nums[-1] + 1))
        for v in c['verses']:
            assert v['pali'], v['id']
            assert 2 <= len(v['pali']) <= 12, (v['id'], len(v['pali']))
    print(f'chapters={len(chs)} verses={total}')
    if '--write' not in sys.argv:
        print('checked only (use --write to save)'); return
    os.makedirs(OUT, exist_ok=True)
    index = []
    for c in chs:
        p = os.path.join(OUT, f'dhp_ch{c["chapter"]:02d}.json')
        if os.path.exists(p):
            c = merge(c, json.load(open(p, encoding='utf-8')))
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(c, f, ensure_ascii=False, indent=1)
        index.append({k: c[k] for k in ['chapter','range','title_pi','title_en','title_ja','verse_count']})
    with open(os.path.join(ROOT, 'data', 'index.json'), 'w', encoding='utf-8') as f:
        json.dump({'text': 'Dhammapada', 'source': META['source'],
                   'chapters': index}, f, ensure_ascii=False, indent=1)
    print('written:', OUT)

if __name__ == '__main__':
    main()
