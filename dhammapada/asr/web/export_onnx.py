#!/usr/bin/env python3
"""Convert the phoneme model to ONNX so that it runs in the browser. Needed only once.

  pip install torch transformers onnx onnxruntime
  python3 asr/web/export_onnx.py                # convert, compress, check
  python3 asr/web/export_onnx.py --check-only   # only check again

A finished model can be downloaded instead; see docs/voice-search.md and docs/run-locally.md.

Output in asr/web/model/ (not in the repository)
- phoneme_fp32.onnx   converted model, about 1.2 GB, for checking
- phoneme_int8.onnx   weights reduced to 8 bits, about 355 MB, used in the browser
Input "audio": 16 kHz mono sound, float32 [1, length]. The volume is normalized inside the model.
Output "logp": log probabilities of 392 phonemes for every 20 ms [time, 392].
The check reads saved recordings (seg*.wav) and compares the places with the original model's output (emissions.npz).
The conversion needs a lot of memory. If it stops, run it again: finished steps are skipped.
"""
import argparse, glob, json, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'asr', 'scripts'))
from score_rec import MODEL, Classes, variants, ctc_scores, group, textkey, read_wav

OUT = os.path.join(HERE, 'model')
FP32, INT8 = os.path.join(OUT, 'phoneme_fp32.onnx'), os.path.join(OUT, 'phoneme_int8.onnx')

def export():
    """Convert and compress in separate steps. Finished files are skipped, so it can be run again after a stop."""
    import gc, subprocess
    os.makedirs(OUT, exist_ok=True)
    if not os.path.exists(FP32):
        import torch
        from transformers import AutoModelForCTC, Wav2Vec2FeatureExtractor
        torch.set_grad_enabled(False)
        norm = bool(Wav2Vec2FeatureExtractor.from_pretrained(MODEL).do_normalize)   # same preprocessing as score_rec.py
        print('normalization (mean 0, variance 1):', norm)
        try:     # needs less memory if accelerate is installed
            model = AutoModelForCTC.from_pretrained(MODEL, low_cpu_mem_usage=True).eval()
        except ImportError:
            model = AutoModelForCTC.from_pretrained(MODEL).eval()
        for p_ in model.parameters(): p_.requires_grad_(False)

        class Wrap(torch.nn.Module):
            def __init__(self, m): super().__init__(); self.m = m
            def forward(self, audio):
                x = (audio - audio.mean(-1, keepdim=True)) / torch.sqrt(audio.var(-1, unbiased=False, keepdim=True) + 1e-7) if norm else audio
                return self.m(x).logits[0].log_softmax(-1)

        dummy = torch.randn(1, 16000)
        kw = dict(input_names=['audio'], output_names=['logp'], dynamic_axes={'audio': {1: 'n'}, 'logp': {0: 't'}},
                  opset_version=17, do_constant_folding=True)   # with False the weights are not constants and cannot be compressed
        t = time.time(); tmp = FP32 + '.part'
        try:
            torch.onnx.export(Wrap(model), (dummy,), tmp, dynamo=False, **kw)
        except TypeError:                     # older versions of torch have no "dynamo" argument
            torch.onnx.export(Wrap(model), (dummy,), tmp, **kw)
        os.replace(tmp, FP32)
        print(f'fp32: {os.path.getsize(FP32) / 1e6:.0f} MB ({time.time() - t:.0f} s)')
        del model; gc.collect()
    else:
        print('fp32 exists, skipped:', FP32)
    if not os.path.exists(INT8):
        # a separate process, so that the memory of the conversion is free again
        code = ('from onnxruntime.quantization import quantize_dynamic, QuantType;'
                f'quantize_dynamic({FP32!r}, {INT8 + ".part"!r}, weight_type=QuantType.QUInt8, op_types_to_quantize=["MatMul", "Gemm"])')
        t = time.time(); subprocess.run([sys.executable, '-c', code], check=True); os.replace(INT8 + '.part', INT8)
        print(f'int8: {os.path.getsize(INT8) / 1e6:.0f} MB ({time.time() - t:.0f} s)')
    else:
        print('int8 exists, skipped:', INT8)

def check(limit_takes=None, models=('int8', 'fp32')):
    """Loads one model at a time to save memory; int8, the one used in the browser, comes first."""
    import gc
    import onnxruntime as ort
    takes = sorted(os.path.dirname(p) for p in glob.glob(os.path.join(ROOT, 'asr/rec_test/**/emissions.npz'), recursive=True)
                   if glob.glob(os.path.join(os.path.dirname(p), 'seg*.wav')))
    if limit_takes: takes = takes[:limit_takes]
    print('test sets:', len(takes))
    cand_cache, info = {}, {}
    def setup(take):
        ip = os.path.join(take, 'items.json')               # in the folder itself for the accent sets
        if not os.path.exists(ip): ip = os.path.join(os.path.dirname(take), 'items.json')   # one folder up for your own recordings
        items = json.load(open(ip, encoding='utf-8'))
        segs = json.load(open(os.path.join(take, 'segments.json')))['segments']
        z = np.load(os.path.join(take, 'emissions.npz')); vocab = json.loads(str(z['vocab']))
        summ = json.load(open(os.path.join(take, 'summary.json'))) if os.path.exists(os.path.join(take, 'summary.json')) else {}
        cpath = os.path.join(ROOT, 'asr/rec_test', 'candidates_partial.json' if summ.get('candidates') == 9856 else 'candidates.json')
        if cpath not in cand_cache:
            cands = json.load(open(cpath, encoding='utf-8')); cls = Classes(vocab, 2); tg, own = [], []
            for ci, c in enumerate(cands):
                for v in variants(c['ipa'], 2, accents=('ja',)): tg.append(cls.target(v)); own.append(ci)
            cand_cache[cpath] = (cands, cls, tg, np.array(own))
        return items, segs, z, cand_cache[cpath]
    def rank(e, it, cc):
        cands, cls, tg, own = cc
        sc = np.full(len(cands), -1e9); np.maximum.at(sc, own, ctc_scores(cls.merge(e), tg, bonus=2.0)); order = np.argsort(-sc)
        g, tk = group(it['id']), textkey(it['pali'])
        return next((k + 1 for k, i in enumerate(order) if group(cands[i]['id']) == g or textkey(cands[i]['pali']) == tk), 9999)
    for take in takes:   # places with the original model
        items, segs, z, cc = setup(take)
        info[take] = {'n': len(items), 'ref': [rank(z[f'e{k}'].astype(np.float32), it, cc) for k, it in enumerate(items)]}
    for name in models:
        path = {'fp32': FP32, 'int8': INT8}[name]
        if not os.path.exists(path): print(name, 'not found:', path); continue
        se = ort.InferenceSession(path, providers=['CPUExecutionProvider'])
        print(f'== {name} ({os.path.getsize(path) / 1e6:.0f} MB)')
        for take in takes:
            items, segs, z, cc = setup(take); ref = info[take]['ref']; diff, top1, same, sec = [], 0, 0, 0.0
            for k, (sg, it) in enumerate(zip(segs, items)):
                x = read_wav(os.path.join(take, sg['file']))[None, :].astype(np.float32)
                t = time.time(); e = se.run(None, {'audio': x})[0]; sec += time.time() - t
                r0 = z[f'e{k}'].astype(np.float32); n = min(len(e), len(r0)); diff.append(float(np.abs(e[:n] - r0[:n]).max()))
                r = rank(e, it, cc); top1 += r == 1; same += r == ref[k]
            rel = os.path.relpath(take, os.path.join(ROOT, 'asr/rec_test')); n = len(items)
            print(f"{rel:18s} original first {sum(r == 1 for r in ref)}/{n} | {name} first {top1}/{n}, same place {same}/{n}, largest difference {max(diff):.3f}, {sec / n:.2f} s per item")
        del se; gc.collect()
    print('(reading style ja, level 2, bonus 2.0; differences of about 0.01 come from rounding)')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--check-only', action='store_true'); ap.add_argument('--takes', type=int)
    ap.add_argument('--models', default='int8,fp32', help='models to check (int8,fp32)')
    a = ap.parse_args()
    if not a.check_only:
        export()
        # in a new process, so that the memory of the conversion is free again
        import subprocess
        sys.exit(subprocess.run([sys.executable, os.path.abspath(__file__), '--check-only'] + (['--takes', str(a.takes)] if a.takes else [])).returncode)
    check(a.takes, tuple(a.models.split(',')))
