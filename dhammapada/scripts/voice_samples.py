#!/usr/bin/env python3
"""Make short samples of several Google voices for one language, to choose the voice for languages.json.

  python3 scripts/voice_samples.py sv sv-SE-Wavenet-F sv-SE-Wavenet-E sv-SE-Chirp3-HD-Kore sv-SE-Chirp3-HD-Charon

The mp3 files and a page to listen to them (index.html) are written to ~/tmp/voice_samples/<lang>/. Nothing is uploaded.
"""
import html, json, os, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
load = lambda p: json.load(open(os.path.join(ROOT, p), encoding='utf-8'))

def texts(lang):
    """Two verses with ordinary words and one passage with Pāli names."""
    out = []
    for ch, vid in ((1, 'dhp5'), (24, 'dhp348')):
        out += [(vid, v['tr'][lang]) for v in load(f'data/chapters/dhp_ch{ch:02d}.json')['verses'] if v['id'] == vid]
    out += [(s['id'], s['tr'][lang]) for s in load('../dhammacakka/data/dhammacakka.json')['sections'] if s['id'] in ('dc1', 'dc21')]
    return out

def main():
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    lang, voices = sys.argv[1], sys.argv[2:]
    from google.cloud import texttospeech as tts
    client = tts.TextToSpeechClient()
    out = os.path.expanduser(f'~/tmp/voice_samples/{lang}'); os.makedirs(out, exist_ok=True)
    items = texts(lang); rows = []
    for voice in voices:
        cells = ''
        for vid, text in items:
            name = f'{voice}_{vid}.mp3'
            r = client.synthesize_speech(input=tts.SynthesisInput(text=text),
                                         voice=tts.VoiceSelectionParams(language_code='-'.join(voice.split('-')[:2]), name=voice),
                                         audio_config=tts.AudioConfig(audio_encoding=tts.AudioEncoding.MP3))
            open(os.path.join(out, name), 'wb').write(r.audio_content)
            cells += f'<p>{vid} <audio controls preload="none" src="{name}"></audio></p>'
        rows.append(f'<h2>{html.escape(voice)}</h2>{cells}'); print('made', voice)
    body = ''.join(f'<p><b>{i}</b> {html.escape(t)}</p>' for i, t in items) + ''.join(rows)
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(f'<!DOCTYPE html><html lang="{lang}"><meta charset="utf-8"><title>Voice samples</title>{body}</html>')
    print('open', os.path.join(out, 'index.html'))

if __name__ == '__main__':
    main()
