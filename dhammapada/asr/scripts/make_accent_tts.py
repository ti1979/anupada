#!/usr/bin/env python3
"""Make test sets with synthesized voices that read Pāli the way speakers of each language do.

1) List the audio to make:
   python3 asr/scripts/make_accent_tts.py manifest --langs en th --sets 01 02
   → asr/rec_test/accent/<lang>_manifest.json
     en, sw, fr: Roman letters without diacritics, read by a voice of that language
     th: Thai reading notation (pali_thai.py, e.g. พุทธัง สะระณัง)
     vi: Vietnamese reading notation (pali_viet.py, e.g. bút-thăng xa-ra-năng)
     my: Pāli in Burmese letters (pali_myanmar.py, e.g. ဗုဒ္ဓံ သရဏံ)
     lo: Lao reading notation (pali_lao.py, e.g. ພຸດທັງ ສະລະນັງ)
     si: Pāli in Sinhala letters (pali_sinhala.py, e.g. බුද්ධං සරණං)
2) Make the audio with your own text-to-speech tool: for each item of asr/rec_test/accent/<lang>_manifest.json,
   read `tts_text` with the voice `voice` and save it under asr/rec_test/accent/mp3/. si, my, lo and sw use Azure voices.
3) Put it into the form used for scoring:
   python3 asr/scripts/make_accent_tts.py build --langs en th --sets 01 02
   → asr/rec_test/accent/<lang>_set01/seg01.wav  …, with items.json, segments.json
4) Score:
   python3 asr/scripts/score_rec.py asr/rec_test/accent/en_set01 --items asr/rec_test/accent/en_set01/items.json
"""
import argparse, json, os, subprocess, sys, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from pali_thai import to_thai
from pali_viet import to_viet
from pali_sinhala import to_sinhala
from pali_myanmar import to_myanmar
from pali_lao import to_lao
VOICE = {'en': 'en-US-Neural2-F', 'th': 'th-TH-Neural2-C', 'vi': 'vi-VN-Neural2-A', 'si': 'si-LK-ThiliniNeural', 'my': 'my-MM-NilarNeural',
         'lo': 'lo-LA-KeomanyNeural', 'sw': 'sw-TZ-RehemaNeural', 'fr': 'fr-FR-Neural2-A'}
ENGINE = {'si': 'azure', 'my': 'azure', 'lo': 'azure', 'sw': 'azure'}   # the others use Google
ACC = os.path.join(ROOT, 'asr/rec_test/accent')

def plain(t):
    t = unicodedata.normalize('NFD', t.replace('ṃ', 'm').replace('ṁ', 'm'))
    return ''.join(c for c in t if not unicodedata.combining(c))

def text_for(lang, pali):
    return {'en': plain, 'th': to_thai, 'vi': to_viet, 'si': to_sinhala, 'my': to_myanmar,
            'lo': to_lao, 'sw': plain, 'fr': plain}[lang](pali)

def manifest(a):
    os.makedirs(ACC, exist_ok=True)
    for lang in a.langs:
        m = []
        for st in a.sets:
            for it in json.load(open(os.path.join(ROOT, f'asr/rec_test/set{st}/items.json'), encoding='utf-8')):
                t = text_for(lang, it['pali'])
                key = f'{lang}/set{st}_{it["no"]:02d}.mp3'
                m.append({'no': it['no'], 'lang': lang, 'kind': 'examples', 'id': it['id'], 'title': f'{lang} set{st} {it["no"]}',
                          'text': t, 'rom': it['pali'], 'tts_text': t, 'voice': VOICE[lang], 'en': '', 'r2_key': key,
                          'url': '', 'verified': False, 'engine': ENGINE.get(lang, 'google')})
        p = os.path.join(ACC, f'{lang}_manifest.json')
        json.dump(m, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'{lang}: {len(m)} -> {p}')
        for x in m[:3]: print('   ', x['rom'], '→', x['tts_text'])

def build(a):
    for lang in a.langs:
        for st in a.sets:
            items = json.load(open(os.path.join(ROOT, f'asr/rec_test/set{st}/items.json'), encoding='utf-8'))
            out = os.path.join(ACC, f'{lang}_set{st}'); os.makedirs(out, exist_ok=True); segs = []
            for it in items:
                src = os.path.join(ACC, 'mp3', lang, f'set{st}_{it["no"]:02d}.mp3')
                if not os.path.exists(src):
                    sys.exit(f'audio not found: {src} (do step 2 first)')
                dst = os.path.join(out, f'seg{it["no"]:02d}.wav')
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-ac', '1', '-ar', '16000', dst], check=True)
                segs.append({'no': it['no'], 'file': os.path.basename(dst)})
            json.dump(items, open(os.path.join(out, 'items.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            json.dump({'source': f'TTS {VOICE[lang]}', 'segments': segs}, open(os.path.join(out, 'segments.json'), 'w'), indent=1)
            print(f'{lang} set{st}: {len(segs)} -> {out}')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['manifest', 'build'])
    ap.add_argument('--langs', nargs='+', default=['en', 'th']); ap.add_argument('--sets', nargs='+', default=['01', '02'])
    a = ap.parse_args(); manifest(a) if a.cmd == 'manifest' else build(a)
