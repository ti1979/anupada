#!/usr/bin/env python3
"""Make audio with Azure Speech, from a list written by make_audio_manifest.py.

Writes the mp3 files under --out (field "r2_key") and records them in audio_log.csv.

  export AZURE_SPEECH_KEY=…  AZURE_SPEECH_REGION=southeastasia   # from your Speech resource in the Azure Portal
  python3 scripts/make_audio_azure.py audio_manifest/my_dhp_manifest.json --out r2 --limit 3
  python3 scripts/make_audio_azure.py MANIFEST --list-voices        # voices of this language

- The free tier (F0) has a monthly limit and a limit per minute, so the script waits --wait seconds between requests.
- After errors 429 and 5xx it waits and tries again. The key is never printed; never put it in the repository.
- Reading corrections (<sub alias> in "tts_text") are passed on.
"""
import argparse, csv, json, os, sys, time
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
FMT = 'audio-24khz-96kbitrate-mono-mp3'


def ssml(m, voice, rate):
    t = m['tts_text']
    body = t[len('<speak>'):-len('</speak>')] if t.startswith('<speak>') else escape(t)
    loc = '-'.join(voice.split('-')[:2])
    pct = f'{round((rate - 1) * 100):+d}%'
    return (f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="{loc}">'
            f'<voice name="{voice}"><prosody rate="{pct}">{body}</prosody></voice></speak>')


def tag(path, m, voice):
    try:
        from mutagen.id3 import ID3, ID3NoHeaderError, TIT2, TALB, TPE1, COMM, TRCK, TCON
    except ImportError:
        return
    try:
        t = ID3(path)
    except ID3NoHeaderError:
        t = ID3()
    t.add(TIT2(encoding=3, text=m['title'])); t.add(TALB(encoding=3, text='Anupada — The Dhammapada'))
    t.add(TPE1(encoding=3, text=f'Azure TTS {voice}')); t.add(TCON(encoding=3, text='Spoken word'))
    t.add(TRCK(encoding=3, text=str(m['no']))); t.add(COMM(encoding=3, lang='eng', desc='', text=m.get('rom', '')))
    t.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('manifest')
    ap.add_argument('--out', default=str(ROOT / 'r2'))
    ap.add_argument('--rate', type=float, default=0.95, help='speaking rate (default 0.95)')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--wait', type=float, default=3.5, help='seconds to wait between requests')
    ap.add_argument('--list-voices', action='store_true')
    ap.add_argument('--no-log', action='store_true', help='do not write audio_log.csv (for trials)')
    a = ap.parse_args()
    items = json.load(open(a.manifest, encoding='utf-8'))
    out = Path(a.out)
    todo = [m for m in items if a.force or not (out / m['r2_key']).exists()]
    if a.limit:
        todo = todo[:a.limit]
    chars = sum(len(m['tts_text']) for m in todo)
    print(f'{len(items)} in manifest, {len(todo)} to make (about {chars} characters) -> {out}')
    if a.dry_run:
        for m in todo[:10]:
            print(' ', m['r2_key'], '|', m['voice'], '|', m['tts_text'][:80])
        return
    key, region = os.environ.get('AZURE_SPEECH_KEY'), os.environ.get('AZURE_SPEECH_REGION')
    if not key or not region:
        sys.exit('set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION (Azure Portal → Speech resource → Keys and Endpoint)')
    import requests
    base = f'https://{region}.tts.speech.microsoft.com/cognitiveservices'
    if a.list_voices:
        loc = '-'.join((items[0]['voice'] if items else 'th-TH').split('-')[:2])
        r = requests.get(f'{base}/voices/list', headers={'Ocp-Apim-Subscription-Key': key}, timeout=30); r.raise_for_status()
        for v in r.json():
            if v['Locale'] == loc:
                print(v['ShortName'], v['Gender'], v.get('VoiceType', ''))
        return
    hdr = {'Ocp-Apim-Subscription-Key': key, 'Content-Type': 'application/ssml+xml',
           'X-Microsoft-OutputFormat': FMT, 'User-Agent': 'gatha-dhammapada'}
    log = open(os.devnull if a.no_log else ROOT / 'audio_log.csv', 'a', newline='', encoding='utf-8'); w = csv.writer(log); made = failed = 0
    for i, m in enumerate(todo, 1):
        voice = m['voice']; path = out / m['r2_key']; path.parent.mkdir(parents=True, exist_ok=True)
        before = made
        for attempt in range(5):
            try:
                r = requests.post(f'{base}/v1', headers=hdr, data=ssml(m, voice, a.rate).encode('utf-8'), timeout=60)
                if r.status_code == 429 or r.status_code >= 500:
                    wait = float(r.headers.get('Retry-After', 10 * (attempt + 1)))
                    print(f'  {r.status_code}: trying again in {wait:.0f} s', file=sys.stderr); time.sleep(wait); continue
                if r.status_code != 200:
                    print(f'  failed {r.status_code} {m["r2_key"]}: {r.text[:200]}', file=sys.stderr); break
                path.write_bytes(r.content); tag(str(path), m, voice); made += 1
                w.writerow([time.strftime('%Y-%m-%d %H:%M'), m['r2_key'], m['tts_text'], voice, a.rate]); log.flush()
                print(f'[{i}/{len(todo)}] {m["r2_key"]}  {m["tts_text"][:60]}')
                break
            except requests.RequestException as e:
                print('  retry', attempt + 1, m['r2_key'], type(e).__name__, file=sys.stderr); time.sleep(5 * (attempt + 1))
        failed = 0 if made > before else failed + 1
        if failed == 3:
            print(f'stopped after 3 failures in a row ({len(todo) - i} left). The free characters of this month may be used up; run the same command again later.', file=sys.stderr); break
        time.sleep(a.wait)
    log.close()
    print(f'made {made} files')


if __name__ == '__main__':
    main()
