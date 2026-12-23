#!/usr/bin/env python3
"""Show the items one at a time and record each of them (Linux, uses arecord).

  python3 asr/scripts/record_items.py --set 01 --take take2 --device plughw:2,0
  → asr/rec_test/set01/take2/seg01.wav … seg20.wav and segments.json, ready for score_rec.py

Press Enter, read the item, press Enter again. r + Enter records the item again, q + Enter stops
(finished items are kept; continue with --start 7). Very short, quiet or distorted recordings are reported.
--device is the microphone: "arecord -l" lists the cards; card 2 is plughw:2,0.
"""
import argparse, json, os, subprocess, sys, time, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))

def check(path):
    with wave.open(path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    dur = len(x) / 16000; peak = float(np.abs(x).max()) if len(x) else 0
    return dur, peak, float(np.mean(np.abs(x) > 0.99)) if len(x) else 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--set', default='01'); ap.add_argument('--take', default='take2')
    ap.add_argument('--device', default='default'); ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--dir', help='folder with an items.json')
    ap.add_argument('--style', default='ja', choices=['ja', 'en', 'th'], help='hint shown for reading: ja = simple Roman letters and kana, en = English style, th = Thai style')
    a = ap.parse_args()
    d = os.path.abspath(a.dir) if a.dir else os.path.join(ROOT, f'asr/rec_test/set{a.set}')
    items = json.load(open(os.path.join(d, 'items.json'), encoding='utf-8'))
    out = os.path.join(d, a.take); os.makedirs(out, exist_ok=True)
    print(f'{len(items)} items. For each: Enter, read, Enter (r = again, q = stop)\n')
    k = a.start
    while k <= len(items):
        it = items[k - 1]
        if 'text' in it:
            print(f'[{k}/{len(items)}]  {it["text"]}\n          ({it.get("ja", "")})')
        elif a.style == 'ja':
            print(f'[{k}/{len(items)}]  {it["pali"]}\n          {it["romaji"]}\n          {it["kana"]}')
        else:
            print(f'[{k}/{len(items)}]  {it["pali"]}\n          ▶ {it[a.style + "_style"]}   ({"English" if a.style == "en" else "Thai"} style)')
        if input('  Enter to record > ').strip().lower() == 'q': break
        path = os.path.join(out, f'seg{k:02d}.wav')
        p = subprocess.Popen(['arecord', '-q', '-D', a.device, '-f', 'S16_LE', '-r', '16000', '-c', '1', path])
        time.sleep(0.15)
        cmd = input('  recording… Enter when done > ').strip().lower()
        time.sleep(0.25); p.terminate(); p.wait()
        if cmd == 'q': break
        dur, peak, clip = check(path)
        note = []
        if dur < 0.3 or peak < 0.02: note.append('no voice was heard')
        elif dur < 0.07 * len(it.get('ipa', [])):   # below 0.07 s per sound: probably stopped too early
            note.append(f'too short ({dur:.1f} s; expected at least {0.07 * len(it["ipa"]):.0f} s)')
        elif peak < 0.15: note.append('a little quiet; move closer to the microphone')
        if clip > 0.001: note.append(f'distorted {clip:.1%}; lower the microphone volume')
        print(f'  {dur:.1f} s ' + ('; '.join(note) if note else 'OK'))
        if cmd == 'r' or (note and input('  record again? [y/N] > ').strip().lower() == 'y'):
            continue
        k += 1; print()
    segs = [{'no': i, 'start': 0, 'end': round(check(os.path.join(out, f'seg{i:02d}.wav'))[0], 2), 'file': f'seg{i:02d}.wav'}
            for i in range(1, len(items) + 1) if os.path.exists(os.path.join(out, f'seg{i:02d}.wav'))]
    json.dump({'source': 'record_items.py', 'expected': len(items), 'found': len(segs), 'segments': segs},
              open(os.path.join(out, 'segments.json'), 'w'), indent=1)
    print(f'\n{len(segs)}/{len(items)} items -> {out}')
    if len(segs) == len(items):
        if a.dir: print(f'Score: python3 asr/scripts/check_read.py score {os.path.relpath(out, os.getcwd())}')
        else: print(f'Score: python3 asr/scripts/score_rec.py asr/rec_test/set{a.set}/{a.take}')

if __name__ == '__main__':
    main()
