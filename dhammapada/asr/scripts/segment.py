#!/usr/bin/env python3
"""Cut one long recording into items at the silences.

  python3 asr/scripts/segment.py asr/rec_test/set01/set01_take1.wav --n 20
  → asr/rec_test/set01/take1/seg01.wav … seg20.wav, segments.json

How it works
- Low sounds (fan, table) are reduced and the loudness is measured every 20 ms.
- The noise level comes from the quietest 10% of the recording.
- Sounds shorter than 0.3 s (clicks) are ignored.
- The (n-1) longest silences become the cuts, so there are always n items.
- If the shortest cut and the longest uncut silence are close, check the result.

Needs: numpy, ffmpeg
"""
import argparse, json, os, subprocess, wave
import numpy as np
SR = 16000; HOP = 0.02

def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768

def highpass(x, win=0.01):
    k = max(1, int(SR * win))
    return x - np.convolve(x, np.ones(k) / k, mode='same')   # simple filter against sounds below about 100 Hz

def frames_db(x):
    h = int(SR * HOP); n = len(x) // h
    e = (x[:n * h].reshape(n, h) ** 2).mean(1)
    db = 10 * np.log10(e + 1e-10)
    pad = np.pad(db, 2, mode='edge')                          # median of 5 frames
    return np.median(np.stack([pad[i:i + n] for i in range(5)]), 0)

def runs(mask):
    """List of the runs of True as [start, end)."""
    d = np.diff(np.concatenate([[0], mask.astype(int), [0]]))
    return list(zip(np.where(d == 1)[0], np.where(d == -1)[0]))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('wav'); ap.add_argument('--n', type=int, required=True)
    ap.add_argument('--out'); ap.add_argument('--frac', type=float, default=0.3,
                    help='threshold between noise and voice (0 to 1; lower it for a quiet voice)')
    ap.add_argument('--min-voice', type=float, default=0.3, help='ignore sounds shorter than this (seconds)')
    ap.add_argument('--pad', type=float, default=0.15)
    a = ap.parse_args()
    x = load(a.wav); db = frames_db(highpass(x))
    noise, speech = np.percentile(db, 10), np.percentile(db, 97)
    thr = noise + (speech - noise) * a.frac
    voiced = [(s, e) for s, e in runs(db > thr) if (e - s) * HOP >= a.min_voice]
    if len(voiced) < a.n:
        print(f'only {len(voiced)} voiced parts found ({a.n} needed). Try a lower --frac, such as 0.2')
    gaps = [(voiced[i + 1][0] - voiced[i][1], i) for i in range(len(voiced) - 1)]
    chosen = sorted(i for _, i in sorted(gaps, reverse=True)[:a.n - 1])
    groups, start = [], 0
    for i in chosen + [len(voiced) - 1]:
        groups.append((voiced[start][0], voiced[i][1])); start = i + 1
    used = sorted(g for g, i in gaps if i in chosen); unused = sorted(g for g, i in gaps if i not in chosen)
    out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.wav)), os.path.splitext(os.path.basename(a.wav))[0].split('_')[-1])
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.startswith('seg') and f.endswith('.wav'):
            try: os.remove(os.path.join(out, f))      # remove the files of the last run
            except OSError: pass
    info = []
    for k, (s, e) in enumerate(groups, 1):
        s_t, e_t = max(0, s * HOP - a.pad), min(len(x) / SR, e * HOP + a.pad)
        p = os.path.join(out, f'seg{k:02d}.wav')
        y = (np.clip(x[int(s_t * SR):int(e_t * SR)], -1, 1) * 32767).astype(np.int16)
        with wave.open(p, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y.tobytes())
        info.append({'no': k, 'start': round(s_t, 2), 'end': round(e_t, 2), 'file': os.path.basename(p)})
    shortest = used[0] * HOP if used else 0; longest_un = unused[-1] * HOP if unused else 0
    clip = float(np.mean(np.abs(x) > 0.99))
    json.dump({'source': os.path.basename(a.wav), 'expected': a.n, 'found': len(groups), 'threshold_db': round(float(thr), 1),
               'noise_db': round(float(noise), 1), 'speech_db': round(float(speech), 1), 'shortest_cut_gap_s': round(shortest, 2),
               'longest_uncut_gap_s': round(longest_un, 2), 'clipped_fraction': round(clip, 4), 'segments': info},
              open(os.path.join(out, 'segments.json'), 'w'), indent=1)
    ok = len(groups) == a.n and shortest > longest_un
    print(f'{len(groups)} segments (expected {a.n})  shortest cut: {shortest:.2f}s / longest uncut silence: {longest_un:.2f}s'
          f'  noise {noise:.0f}dB speech {speech:.0f}dB -> {out}  {"OK" if ok else "please check"}')
    if clip > 0.001:
        print(f'  warning: distorted ({clip:.1%}); lower the microphone volume next time')
    if shortest - longest_un < 0.3:
        print('  warning: cuts and pauses are of similar length; check the table below')
    for i in info:
        print(f"  {i['no']:2d} {i['start']:6.2f}-{i['end']:6.2f}s ({i['end'] - i['start']:4.1f}s)")

if __name__ == '__main__':
    main()
