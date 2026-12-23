#!/usr/bin/env python3
"""Version numbers for the audio files.

Browsers may keep an old recording after it has been made again. The pages therefore add ?v=<short hash>
to every audio address. The hash comes from the last entry of the file in audio_log.csv, so it changes only
when the audio is really made again. Rebuild the pages after making audio.
"""
import csv, hashlib, os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

def versions():
    """{r2_key: 'abc123'}"""
    p = os.path.join(ROOT, 'audio_log.csv'); last = {}
    if os.path.exists(p):
        for row in csv.reader(open(p, encoding='utf-8')):
            if len(row) >= 3:
                last[row[1]] = row[0] + '|' + row[2]
    return {k: hashlib.sha1(v.encode('utf-8')).hexdigest()[:6] for k, v in last.items()}
