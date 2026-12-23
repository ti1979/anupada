#!/usr/bin/env python3
"""Measure the voice search exactly as the website runs it.

  python3 asr/web/evaluate.py                         # all test sets with accented synthetic voices
  python3 asr/web/evaluate.py asr/rec_test/set01/take1 --accent ja      # your own recordings

It uses the saved model output (emissions.npz) of each test, so the speech model is not needed.
For your own recordings, asr/scripts/score_rec.py writes that file.
Every item is searched among all lines, words and phrases of the site (data/vs_data.json).

Needs: Python 3 with numpy, and Node.js.
"""
import argparse, collections, glob, json, os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
JS = r"""
const fs=require('fs'),path=require('path');
const [,,vs,data,dir,part,parts]=process.argv;
const VS=require(vs),D=JSON.parse(fs.readFileSync(data));VS.prepare(D,2);
const key=p=>p.normalize('NFD').toLowerCase().replace(/[\u0300-\u036f]/g,'').replace(/[^a-z]/g,'');
const group=id=>id.startsWith('term.')?id.split('.').slice(0,2).join('.'):id.startsWith('dhp')?id.split('.')[0]:id;
const out=[];
JSON.parse(fs.readFileSync(path.join(dir,'meta.json'))).forEach((m,i)=>{
  if(i%(+parts)!==+part)return;
  const b=fs.readFileSync(path.join(dir,m.file)),e=new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length));
  for(const [mode,acc] of [['chosen',[m.accent]],['all',D.accents.slice()]]){
    const r=VS.search(D,e,m.T,{level:2,accents:acc,top:5});
    const rank=r.findIndex(x=>group(x.cand.id)===group(m.id)||key(x.cand.pali)===key(m.pali))+1;
    out.push({accent:m.accent,take:m.take,id:m.id,mode,rank,pali:m.pali,top:r.slice(0,3).map(x=>x.cand.pali)});
  }
});
fs.writeFileSync(path.join(dir,'res_'+part+'.json'),JSON.stringify(out));
"""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('takes', nargs='*', help='folders with emissions.npz (default: asr/rec_test/accent/*)')
    ap.add_argument('--accent', help='reading style: ja en th vi si my lo sw fr (default: from the folder name)')
    ap.add_argument('--jobs', type=int, default=1, help='parallel processes')
    ap.add_argument('--misses', action='store_true', help='list the items that were not in first place')
    ap.add_argument('--json', help='also write every result to this file')
    a = ap.parse_args()
    takes = a.takes or sorted(os.path.dirname(p) for p in glob.glob(os.path.join(ROOT, 'asr/rec_test/accent/*/emissions.npz')))
    data = os.path.join(HERE, 'data', 'vs_data.json')
    print(len(json.load(open(data, encoding='utf-8'))['cands']), 'candidates')
    with tempfile.TemporaryDirectory() as tmp:
        meta = []
        for t in takes:
            z = np.load(os.path.join(t, 'emissions.npz'))
            p = os.path.join(t, 'items.json')
            items = json.load(open(p if os.path.exists(p) else os.path.join(os.path.dirname(os.path.abspath(t)), 'items.json'), encoding='utf-8'))
            for i, it in enumerate(items):
                e = z[f'e{i}'].astype('<f4'); fn = f'{len(meta)}.f32'
                e.tofile(os.path.join(tmp, fn))
                meta.append({'file': fn, 'T': int(e.shape[0]), 'id': it['id'], 'pali': it['pali'], 'take': os.path.basename(t),
                             'accent': a.accent or os.path.basename(t).split('_')[0]})
        json.dump(meta, open(os.path.join(tmp, 'meta.json'), 'w'))
        js = os.path.join(tmp, 'run.js'); open(js, 'w', encoding='utf-8').write(JS)
        ps = [subprocess.Popen(['node', js, os.path.join(HERE, 'vs_score.js'), data, tmp, str(k), str(a.jobs)]) for k in range(a.jobs)]
        if any([p.wait() for p in ps]): sys.exit('node failed')
        res = [r for k in range(a.jobs) for r in json.load(open(os.path.join(tmp, f'res_{k}.json'), encoding='utf-8'))]
    if a.json: json.dump(res, open(a.json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    names = {l['code']: l['name'] for l in json.load(open(os.path.join(ROOT, '..', 'languages.json'), encoding='utf-8'))['languages']}
    word = lambda r: r['id'].startswith(('term.', 'ng1.'))
    pct = lambda x: f'{100 * sum(x) / len(x):.0f}% ({sum(x)}/{len(x)})' if x else '-'
    print('\n| Reading style | Lines and phrases: right first | Single words: right first | Single words: in the top five |\n|---|---|---|---|')
    g = collections.defaultdict(list)
    for r in res:
        if r['mode'] == 'chosen': g[r['accent']].append(r)
    for acc in sorted(g, key=lambda c: names.get(c, c)):
        L = [r['rank'] for r in g[acc] if not word(r)]; W = [r['rank'] for r in g[acc] if word(r)]
        print(f'| {names.get(acc, acc)} | {pct([k == 1 for k in L])} | {pct([k == 1 for k in W])} | {pct([k > 0 for k in W])} |')
    every = [r['rank'] == 1 for r in res if r['mode'] == 'all']
    print(f'\nWith "Not sure" instead of a style: {pct(every)} right first, all items together')
    if a.misses:
        for r in res:
            if r['mode'] == 'chosen' and r['rank'] != 1:
                print(f"- {r['take']}: {r['pali']}  (place {r['rank'] or 'below 5'}; found: {' / '.join(r['top'][:2])})")

if __name__ == '__main__':
    main()
