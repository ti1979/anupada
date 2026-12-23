#!/usr/bin/env python3
"""Settings of the whole site, read from ../../site.json.
  from site_config import FILES_BASE   # address of the audio files, without a slash at the end
"""
import json, os
_P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'site.json'))
SITE = json.load(open(_P, encoding='utf-8'))
FILES_BASE = SITE['files_base'].rstrip('/')
VOICE_MODEL_URL = FILES_BASE + '/' + SITE['voice_model_path'].lstrip('/')

# address of the voice search model: the local folder on localhost, files.anupada.org on the website
def model_url_js(local_rel):
    return ('(/^(localhost|127\\.0\\.0\\.1)$/.test(location.hostname)||location.protocol==="file:")?' + json.dumps(local_rel) + '+"model/phoneme_int8.onnx":' + json.dumps(VOICE_MODEL_URL))
