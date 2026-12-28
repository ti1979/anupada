#!/usr/bin/env python3
"""Join the audio of the verses and words into longer mp3 files for download. No new speech is made.

  python3 scripts/make_downloads.py --list                 # possible sets, and missing audio
  python3 scripts/make_downloads.py --sets pi,pi-en         # only these sets
  python3 scripts/make_downloads.py                         # all; existing files are kept (--force makes them again)

Sets
- pi          Pāli only
- <lang>      translation only
- pi-<lang>   Pāli and translation, verse by verse
- pi-words    Pāli word by word (verse, each word, verse again)
Each set has 26 chapter files and one file of the whole text. A set with missing verses is not made.
Pauses: 1.5 s between verses, 0.8 s before a translation, 0.4 s between words, 1.0 s between verse and words.
Format: mp3, 24 kHz, mono, 64 kbps, with title and chapter tags.
Output: r2/dhammapada/dl/audio/<set>/ and the list r2/dhammapada/dl/downloads.json (needs ffmpeg)
"""
import argparse, glob, json, os, subprocess, sys, tempfile, time
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
R2 = os.path.join(ROOT, 'r2', 'dhammapada')
OUT = os.path.join(R2, 'dl')
LANGS = [l['code'] for l in json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']]
NAMES = {l['code']: l['name'] for l in json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']}
GAP = {'verse': 1.5, 'pair': 0.8, 'word': 0.4, 'words': 1.0}
COMMENT = ('Synthesized voices (text-to-speech), not human recordings. Pāli text: Chaṭṭha Saṅgāyana Tipiṭaka (VRI), free for non-commercial use. '
           'Translations: drafts, not yet checked by native speakers, CC BY-NC-SA 4.0 (this licence does not cover the Pāli). Anupada (anupada.org) — free, nothing is sold.')

def chapters():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/chapters/dhp_ch*.json'))):
        c = json.load(open(f, encoding='utf-8')); out.append(c)
    return out

# Pāli: the newer male voice once all verses (or all words) have been made, so that one file never mixes two voices
PI = 'pi-m' if len(glob.glob(os.path.join(R2, 'pi-m_dhp_*.mp3'))) == 423 else 'pi'
def vfile(lang, num): return os.path.join(R2, f'{PI if lang == "pi" else lang}_dhp_{num:03d}.mp3')
_WM = None
def wfile(key):
    global _WM
    if _WM is None:
        ks = {g['audio'] for c in chapters() for v in c['verses'] for g in v['gloss'] if g.get('audio')}
        _WM = all(os.path.exists(os.path.join(ROOT, 'r2', k.replace('words/', 'words/m/'))) for k in ks)
    return os.path.join(ROOT, 'r2', key.replace('words/', 'words/m/') if _WM else key)

def all_sets():
    return ['pi'] + [l for l in LANGS] + [f'pi-{l}' for l in LANGS] + ['pi-words']

def missing(set_, chs):
    """Number of missing audio files in a set."""
    n = 0
    for c in chs:
        for v in c['verses']:
            langs = ['pi'] if set_ in ('pi', 'pi-words') else ([set_] if '-' not in set_ else ['pi', set_.split('-')[1]])
            n += sum(not os.path.exists(vfile(l, v['num'])) for l in langs)
            if set_ == 'pi-words':
                n += sum(not (g.get('audio') and os.path.exists(wfile(g['audio']))) for g in v['gloss'])
    return n

def silence(sec, tmp):
    p = os.path.join(tmp, f'sil_{sec:.1f}.mp3')
    if not os.path.exists(p):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', str(sec), '-c:a', 'libmp3lame', '-b:a', '64k', p], check=True)
    return p

def pieces(set_, c, tmp):
    """Files of a chapter, in the order in which they are joined."""
    seq = []
    for k, v in enumerate(c['verses']):
        n = v['num']
        if set_ == 'pi': seq += [vfile('pi', n)]
        elif set_ == 'pi-words':
            seq += [vfile('pi', n), silence(GAP['words'], tmp)]
            for g in v['gloss']: seq += [wfile(g['audio']), silence(GAP['word'], tmp)]
            seq += [silence(GAP['words'] - GAP['word'], tmp), vfile('pi', n)]
        elif set_.startswith('pi-'): seq += [vfile('pi', n), silence(GAP['pair'], tmp), vfile(set_[3:], n)]
        else: seq += [vfile(set_, n)]
        if k < len(c['verses']) - 1: seq.append(silence(GAP['verse'], tmp))
    return seq

def label(set_):
    if set_ == 'pi': return 'Pāli'
    if set_ == 'pi-words': return 'Pāli word by word'
    if set_.startswith('pi-'): return f'Pāli + {NAMES[set_[3:]]}'
    return NAMES[set_]

def concat(files, out, meta, reencode, tmp):
    lst = os.path.join(tmp, 'list.txt')
    with open(lst, 'w', encoding='utf-8') as f:
        for p in files: f.write("file '" + p.replace("'", "'\\''") + "'\n")
    codec = ['-c:a', 'libmp3lame', '-b:a', '64k', '-ar', '24000', '-ac', '1'] if reencode else ['-c', 'copy']
    md = sum((['-metadata', f'{k}={v}'] for k, v in meta.items()), [])
    part = out + '.part.mp3'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-map_metadata', '-1', *codec, '-id3v2_version', '3', *md, part], check=True)
    os.replace(part, out)

def duration(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p], capture_output=True, text=True)
    return round(float(r.stdout.strip() or 0), 1)

def tag(f, key):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', f'format_tags={key}', '-of', 'default=nk=1:nw=1', f], capture_output=True, text=True)
    return r.stdout.strip()

def sound(f):
    """Checksum of the sound alone, without the tags."""
    return subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-map', '0:a', '-c', 'copy', '-f', 'md5', '-'], capture_output=True, text=True, check=True).stdout.strip()

def retag(sets, budget):
    """Rewrite only the ID3 tags of finished files; the sound stays the same (checked). Files already done are skipped.
    Stops after "budget" seconds; run again to continue."""
    t0 = time.time(); n = 0; left = 0
    man_p = os.path.join(OUT, 'downloads.json'); man = json.load(open(man_p, encoding='utf-8'))
    ents = {c['file']: c for e in man['audio'].values() for c in list(e['chapters'].values()) + [e.get('all')] if c}
    for s in sets:
        for f in sorted(glob.glob(os.path.join(OUT, 'audio', s, '*.mp3'))):
            if f.endswith('.part.mp3'): continue
            if tag(f, 'comment') != COMMENT:
                if time.time() - t0 > budget: left += 1; continue
                tmp_ = f + '.part.mp3'
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-map', '0', '-c', 'copy', '-id3v2_version', '3',
                                '-metadata', 'artist=Anupada', '-metadata', f'comment={COMMENT}', tmp_], check=True)
                if sound(tmp_) != sound(f): sys.exit(f'the sound changed: {f} (nothing replaced)')
                os.replace(tmp_, f); n += 1
            c = ents.get(os.path.relpath(f, R2))
            if c: c['bytes'] = os.path.getsize(f)
    json.dump(man, open(man_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{n} files updated ({time.time() - t0:.0f} s), {left} left')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--sets'); ap.add_argument('--chapters', default='1-26')
    ap.add_argument('--list', action='store_true'); ap.add_argument('--retag', action='store_true', help='only rewrite the ID3 tags of finished files'); ap.add_argument('--budget', type=float, default=1e9); ap.add_argument('--force', action='store_true'); ap.add_argument('--no-all', action='store_true')
    a = ap.parse_args()
    chs = chapters(); lo, _, hi = a.chapters.partition('-'); want = set(range(int(lo), int(hi or lo) + 1))
    sets = a.sets.split(',') if a.sets else all_sets()
    if a.retag: return retag(sets, a.budget)
    ok = {s: missing(s, chs) for s in sets}
    if a.list:
        for s, m in ok.items(): print(f'{s:9s} {label(s):24s} ' + ('OK' if not m else f'missing {m}'))
        return
    man_p = os.path.join(OUT, 'downloads.json')
    man = json.load(open(man_p, encoding='utf-8')) if os.path.exists(man_p) else {'audio': {}}
    with tempfile.TemporaryDirectory() as tmp:
        for s in sets:
            if ok[s]: print(f'{s}: not made, {ok[s]} audio files are missing'); continue
            d = os.path.join(OUT, 'audio', s); os.makedirs(d, exist_ok=True)
            ent = man['audio'].setdefault(s, {'label': label(s), 'chapters': {}, 'all': None})
            t0 = time.time(); made = 0
            for c in chs:
                n = c['chapter']
                if n not in want: continue
                out = os.path.join(d, f'dhp_{s}_ch{n:02d}.mp3')
                if a.force or not os.path.exists(out):
                    meta = {'title': f'Dhammapada {n}. {c["title_pi"]} — {label(s)}', 'album': f'The Dhammapada — {label(s)}', 'artist': 'Anupada',
                            'track': f'{n}/26', 'genre': 'Speech', 'comment': COMMENT}
                    concat(pieces(s, c, tmp), out, meta, True, tmp); made += 1
                ent['chapters'][str(n)] = {'file': f'dl/audio/{s}/dhp_{s}_ch{n:02d}.mp3', 'bytes': os.path.getsize(out), 'seconds': duration(out)}
            if not a.no_all and len(ent['chapters']) == 26:
                out = os.path.join(d, f'dhp_{s}_all.mp3')
                if a.force or made or not os.path.exists(out):
                    files = [os.path.join(d, f'dhp_{s}_ch{n:02d}.mp3') for n in range(1, 27)]
                    meta = {'title': f'The Dhammapada — {label(s)} (all 26 chapters)', 'album': f'The Dhammapada — {label(s)}', 'artist': 'Anupada', 'genre': 'Speech', 'comment': COMMENT}
                    concat(files, out, meta, False, tmp)
                ent['all'] = {'file': f'dl/audio/{s}/dhp_{s}_all.mp3', 'bytes': os.path.getsize(out), 'seconds': duration(out)}
            print(f'{s}: {made} chapters made ({time.time() - t0:.0f} s)' + (f', whole text {ent["all"]["seconds"] / 60:.0f} min, {ent["all"]["bytes"] / 1e6:.0f} MB' if ent.get('all') else ''))
            os.makedirs(OUT, exist_ok=True); json.dump(man, open(man_p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
