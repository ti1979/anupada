#!/usr/bin/env python3
"""Set the album and genre in the tags of the verse and word MP3 files. The sound is not touched.

  python3 scripts/fix_audio_tags.py            # all files under r2/ and ../dhammacakka/r2/; finished ones are skipped
  python3 scripts/fix_audio_tags.py --check    # change nothing, only count
  python3 scripts/fix_audio_tags.py --budget 60   # stop after 60 seconds; run again to continue

Album: "Anupada — Dhammapada (Japanese)", "Anupada — Dhammacakkappavattana Sutta (Pāli)", ...  Genre: Speech.
Title, track, voice and comment stay as they are. The download files (r2/dhammapada/dl) are tagged by make_downloads.py.
"""
import argparse, collections, json, os, struct, sys, time
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
NAMES = {'en': 'English', 'ja': 'Japanese', 'es': 'Spanish', 'th': 'Thai', 'my': 'Burmese', 'km': 'Khmer', 'lo': 'Lao', 'si': 'Sinhala', 'vi': 'Vietnamese', 'sw': 'Swahili', 'fr': 'French', 'sv': 'Swedish', 'pi': 'Pāli'}
SETS = [(os.path.join(ROOT, 'r2', 'dhammapada'), 'Dhammapada'), (os.path.join(ROOT, '..', 'dhammacakka', 'r2', 'dhammacakka'), 'Dhammacakkappavattana Sutta')]

def album(path, text):
    if os.sep + 'words' + os.sep in path: return 'Anupada — Pāli words'
    return f'Anupada — {text} ({NAMES[os.path.basename(path).split("_")[0].split("-")[0]]})'

def size7(b): return (b[0] << 21) | (b[1] << 14) | (b[2] << 7) | b[3]
def to7(n): return bytes([(n >> 21) & 127, (n >> 14) & 127, (n >> 7) & 127, n & 127])

def read(data):
    """(version, [(frame id, flags, content)], start of the sound)"""
    if data[:3] != b'ID3': return 3, [], 0
    v, end = data[3], 10 + size7(data[6:10])
    if v not in (3, 4) or data[5]: raise ValueError(f'unexpected tag: version {v}, flags {data[5]}')
    out, i = [], 10
    while i + 10 <= end and data[i]:
        n = struct.unpack('>I', data[i + 4:i + 8])[0] if v == 3 else size7(data[i + 4:i + 8])
        out.append((data[i:i + 4], data[i + 8:i + 10], data[i + 10:i + 10 + n])); i += 10 + n
    return v, out, end

def frame(v, k, flags, x): return k + (struct.pack('>I', len(x)) if v == 3 else to7(len(x))) + flags + x

def new_file(data, name):
    v, frames, start = read(data)
    while data[start:start + 3] == b'ID3': start += 10 + size7(data[start + 6:start + 10])      # a few files carry a second, older tag
    want = {b'TALB': b'\x01' + name.encode('utf-16'), b'TCON': b'\x01' + 'Speech'.encode('utf-16')}
    keep = [f for f in frames if f[0] not in want]
    body = b''.join(frame(v, *f) for f in keep) + b''.join(frame(v, k, b'\0\0', x) for k, x in want.items())
    out = b'ID3' + bytes([v, 0, 0]) + to7(len(body)) + body + data[start:]
    v2, f2, s2 = read(out)
    if [f for f in f2 if f[0] not in want] != keep or out[s2:] != data[start:]: raise ValueError('the result does not match')
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--check', action='store_true'); ap.add_argument('--budget', type=float, default=1e9)
    a = ap.parse_args(); t0 = time.time(); C = collections.Counter()
    for top, text in SETS:
        for d, sub, files in os.walk(top):
            if d == top and 'dl' in sub: sub.remove('dl')
            for f in sorted(files):
                if not f.endswith('.mp3'): continue
                p = os.path.join(d, f)
                with open(p, 'rb') as h: data = h.read()
                try: out = new_file(data, album(p, text))
                except (ValueError, KeyError) as e: print(f'left as it is: {p}: {e}'); C['problem'] += 1; continue
                if out == data: C['done'] += 1; continue
                if a.check or time.time() - t0 > a.budget: C['to do'] += 1; continue
                with open(p + '.part', 'wb') as h: h.write(out)
                os.replace(p + '.part', p); C['changed'] += 1
    print(', '.join(f'{k}: {n}' for k, n in sorted(C.items())), f'({time.time() - t0:.0f} s)')
    return 1 if C['problem'] else 0

if __name__ == '__main__': sys.exit(main())
