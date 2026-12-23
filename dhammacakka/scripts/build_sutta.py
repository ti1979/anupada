#!/usr/bin/env python3
"""Build data/dhammacakka.json (SN 56.11) from VRI's file data/raw/vri/s0305m.mul.xml.

  python3 scripts/build_sutta.py            # check against the schema and print a summary
  python3 scripts/build_sutta.py --write    # write; translations, glosses and notes are kept

Fields of a section:
  source_pi    VRI's text as printed, only converted to Roman letters
  reading      text for reading: [{t: text}, {t: text, added: true}]. "added" parts write out what the print
               shortens with "…pe…", taken from the full wording elsewhere in the same discourse
  pali         the reading text joined, with a capital at the start of each sentence
  variants     VRI's notes on other editions. thai: true if the Thai edition (syā) is one of them
The sections are defined in data/sections.json. The Pāli text is never edited here; errors are reported to VRI.
"""
import datetime, json, os, re, sys, unicodedata
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(1, os.path.join(ROOT, '..', 'dhammapada', 'scripts'))
from vri_deva import deva2latn
RAW = os.path.join(ROOT, 'data', 'raw', 'vri', 's0305m.mul.xml')
OUT = os.path.join(ROOT, 'data', 'dhammacakka.json')
SCHEMA = os.path.join(ROOT, '..', 'schema', 'sutta.schema.json')
SEC = json.load(open(os.path.join(ROOT, 'data', 'sections.json'), encoding='utf-8'))['sections']
LANGS = [l['code'] for l in json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']]
KEEP = ['gloss', 'tr', 'tr_status', 'en_literal', 'notes', 'qa', 'corrections', 'audio', 'verified'] + [f'title_{c}' for c in LANGS if c not in ('en', 'ja')]   # fields made by hand, kept when rebuilding

EDITIONS = {'sī': 'Sinhalese (Sri Lanka)', 'syā': 'Thai (Syāmaraṭṭha)', 'kaṃ': 'Cambodian', 'pī': 'PTS (Pali Text Society)', 'ka': 'older manuscripts (ka)'}
PROC = ('etaṃ bhagavatā bārāṇasiyaṃ isipatane migadāye anuttaraṃ dhammacakkaṃ pavattitaṃ appaṭivattiyaṃ samaṇena vā '
        'brāhmaṇena vā devena vā mārena vā brahmunā vā kenaci vā lokasmi')   # copied from the proclamation of the earth deities (dc17)
GEN = {'tāvatiṃsā': 'tāvatiṃsānaṃ', 'yāmā': 'yāmānaṃ', 'tusitā': 'tusitānaṃ', 'nimmānaratī': 'nimmānaratīnaṃ',
       'paranimmitavasavattī': 'paranimmitavasavattīnaṃ'}
PATH8 = 'sammāsaṅkappo sammāvācā sammākammanto sammāājīvo sammāvāyāmo sammāsati '
INSIGHT = 'ananussutesu dhammesu cakkhuṃ udapādi, ñāṇaṃ udapādi, paññā udapādi, vijjā udapādi, āloko '

def fold(s):
    return re.sub(r'[^a-z ]', '', re.sub(r'\s+', ' ', ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')).strip())

def extract():
    x = deva2latn(open(RAW, 'rb').read().decode('utf-16'))
    m = re.search(r'<p rend="subhead"[^>]*>[^<]*dhammacakkappavattanasuttaṃ</p>', x)
    if not m: sys.exit('the discourse was not found in the VRI file')
    nxt = x.find('rend="subhead"', m.end()); body = x[m.end():x.rfind('<p', 0, nxt)]
    para = re.search(r'<p rend="bodytext" n="(\d+)">', body).group(1)
    body = re.sub(r'<pb[^>]*/>', '', body); body = re.sub(r'<hi rend="paranum">\d+</hi>\s*\.?\s*', '', body)
    body = re.sub(r'<hi rend="dot">\.</hi>', '', body)
    body = re.sub(r'</p>\s*<p[^>]*>', ' ', body); body = re.sub(r'<(?!/?note)[^>]+>', '', body)
    body = re.sub(r'\s+', ' ', body).strip()
    body = re.sub(r'^\.\s*', '', body)
    return para, body

def notes_out(s):
    """Separate the notes: returns (text without notes, [(position, note)])."""
    out, notes = '', []
    for part in re.split(r'(<note>.*?</note>)', s):
        if part.startswith('<note>'):
            out = out.rstrip(); notes.append((len(out), part[6:-7].strip()))
        else:
            if out and part.startswith(' ') is False and not out.endswith(' ') and part[:1].isalnum(): out += ' '
            out += part
    lead = len(out) - len(out.lstrip())
    return out.strip(), [(p - lead, n) for p, n in notes]

def variant(prev_text, raw):
    m = re.match(r'(.*?)\s*\(([^)]*)\)\s*$', raw)
    reading, eds = (m.group(1).strip(), [e.strip(' .') for e in m.group(2).split('.') if e.strip(' .')]) if m else (raw, [])
    words = re.findall(r'[^\s–‘’“”,.;?!()]+', prev_text)
    return {'after_word': words[-1] if words else '', 'reading': reading, 'editions': eds,
            'editions_en': [EDITIONS.get(e, e) for e in eds], 'thai': 'syā' in eds, 'raw': raw}

def cap_sentences(s):
    s = re.sub(r'^([^\w]*)(\w)', lambda m: m.group(1) + m.group(2).upper(), s)
    return re.sub(r'([.?!]\s+[‘’“”]*)(\w)', lambda m: m.group(1) + m.group(2).upper(), s)

def expand(src):
    """Text for reading with "…pe…" written out: [(text, added)]."""
    parts = [(src, False)]
    def apply(pattern, fn):
        nonlocal parts
        new = []
        for t, add in parts:
            if add: new.append((t, add)); continue
            pos = 0
            for m in re.finditer(pattern, t):
                new.append((t[pos:m.start()], False)); new.extend(fn(m)); pos = m.end()
            new.append((t[pos:], False))
        parts = [(t, a) for t, a in new if t]
    apply(r'sammādiṭṭhi…pe…\s*sammāsamādhi', lambda m: [('sammādiṭṭhi ', False), (PATH8, True), ('sammāsamādhi', False)])
    apply(r'pubbe…pe…\s*udapādi', lambda m: [('pubbe ', False), (INSIGHT, True), ('udapādi', False)])
    apply(r'(\w+)(\s+)devā…pe…\s*', lambda m: [(m.group(1) + ' devā', False),
          (' saddamanussāvesuṃ – ‘‘' + PROC + '’’nti. ' + GEN[m.group(1)] + ' devānaṃ saddaṃ sutvā ', True)])
    if any('…pe…' in t for t, a in parts if not a):
        sys.exit('no rule for this "…pe…": ' + ' / '.join(t for t, a in parts if '…pe…' in t))
    # capital letter at the start of each sentence
    joined = ''.join(t for t, a in parts); capped = cap_sentences(joined); out, i = [], 0
    for t, a in parts:
        out.append((capped[i:i + len(t)], a)); i += len(t)
    return out

def build():
    para, body = extract()
    text, notes = notes_out(body)
    if text.endswith('paṭhamaṃ.'): text = text[:-len('paṭhamaṃ.')].strip()
    starts = []
    for s in SEC:
        i = text.find(s['start'])
        if i < 0 or text.find(s['start'], i + 1) >= 0:
            sys.exit(f'{s["id"]}: opening words not found, or found more than once: {s["start"]}')
        while i > 0 and text[i - 1] in '‘’“” ': i -= 1
        starts.append(i)
    if starts != sorted(starts) or starts[0] != 0: sys.exit('sections out of order, or the first one does not start the text')
    bounds = starts + [len(text)]
    src_meta = json.load(open(os.path.join(ROOT, 'data', 'raw', 'vri', 'SOURCE.json'), encoding='utf-8')).get('s0305m.mul.xml', {})
    secs = []
    for n, s in enumerate(SEC):
        a, b = bounds[n], bounds[n + 1]
        src = text[a:b].strip()
        vs = [variant(text[:p], raw) for p, raw in notes if a <= p < b or (n == len(SEC) - 1 and p >= a)]
        reading = expand(src)
        pali = ''.join(t for t, _ in reading)
        nts = []
        if re.search(r'[.?!] taṃ kho panidaṃ', src):
            nts.append({'lang': 'en', 'type': 'source_issue',
                        'text': 'In the VRI text the opening quotation mark before “taṃ kho panidaṃ …” is missing here (the other truths have it). Left as in the source; to be reported to VRI.'})
        if any(add for _, add in reading):
            nts.append({'lang': 'en', 'type': 'expansion',
                        'text': 'The VRI text abbreviates a repeated passage with “…pe…”. The faded words are supplied from the full form earlier in this discourse, as it is chanted. They are not part of the printed text.'})
        secs.append({'id': s['id'], 'num': n + 1, 'title_en': s['en'], 'title_ja': s['ja'],
                     'source_pi': src, 'reading': [dict(t=t, **({'added': True} if a_ else {})) for t, a_ in reading],
                     'pali': pali, 'pali_folded': fold(pali), 'variants': vs,
                     'gloss': [], 'tr': {l: None for l in LANGS}, 'tr_status': {l: 'todo' for l in LANGS},
                     'en_literal': None, 'notes': nts, 'qa': [], 'corrections': [], 'audio': {}, 'verified': False})
    return {'meta': {'schema_version': '1.0', 'text': 'Dhammacakkappavattanasutta',
                     'source': 'Chaṭṭha Saṅgāyana Tipiṭaka (VRI), Saṃyuttanikāya, Mahāvaggapāḷi, deva master, converted with dhammapada/scripts/vri_deva.py',
                     'source_file': 'deva master/s0305m.mul.xml', 'source_commit': src_meta.get('commit', ''),
                     'license': 'Pāli text: VRI, free for non-commercial use, attribute VRI, keep in sync. Translations and notes: CC BY-NC-SA 4.0',
                     'built': datetime.date.today().isoformat(),
                     'case_note': 'Devanāgarī has no capital letters; only the first letter of each sentence is capitalised in “pali”. “source_pi” is as converted.'},
            'id': 'sn56.11', 'ref': 'SN 56.11', 'vri_para': int(para), 'title_pi': 'Dhammacakkappavattanasutta',
            'title_en': 'Setting in Motion the Wheel of the Dhamma', 'title_ja': '初転法輪経（法の輪を転じる経）',
            'section_count': len(secs), 'sections': secs, 'verified': False}

def main():
    d = build()
    if os.path.exists(OUT):                      # keep the fields made by hand
        old = {s['id']: s for s in json.load(open(OUT, encoding='utf-8'))['sections']}
        for s in d['sections']:
            o = old.get(s['id'])
            if not o: continue
            auto = [x for x in s['notes'] if x.get('type') in ('source_issue', 'expansion')]
            for k in KEEP:
                if k in o: s[k] = o[k]
            s['notes'] = auto + [x for x in s['notes'] if x.get('type') not in ('source_issue', 'expansion')]
            if o.get('source_pi') != s['source_pi']:
                s['verified'] = False; print(f'{s["id"]}: VRI changed this text. Please check the translations and the gloss')
    import jsonschema
    jsonschema.validate(d, json.load(open(SCHEMA, encoding='utf-8')))
    for s in d['sections']:
        add = sum(len(x['t']) for x in s['reading'] if x.get('added'))
        print(f'{s["id"]:>5} {len(s["source_pi"]):5d} chars' + (f' +{add} added' if add else '') +
              (f'  {len(s["variants"])} notes' + (' (Thai edition)' if any(v['thai'] for v in s['variants']) else '') if s['variants'] else '') +
              f'  {s["title_en"]}')
    print(f'schema OK. {len(d["sections"])}  sections, printed text {sum(len(s["source_pi"]) for s in d["sections"])}  chars, reading text {sum(len(s["pali"]) for s in d["sections"])}  chars')
    if '--write' in sys.argv:
        json.dump(d, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('written', os.path.relpath(OUT, ROOT))

if __name__ == '__main__':
    main()
