#!/usr/bin/env python3
"""Collect the files of the website in dhammapada/public/, ready for a static web host.
  python3 scripts/make_public.py


Included: html/*.html, html/v/*.json, the voice search (voice_search.html, vs_score.js, vendor/, data/), _headers, _redirects.
Not included: the voice search model and the mp3 files (too large; they are on files.anupada.org), scripts, recordings.
Files left over from an earlier run are moved to _to_delete/, not deleted. Rebuild the pages first.
"""
import glob, os, shutil, sys, time
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
OUT = os.path.join(ROOT, 'public')
MAX = 25 * 1024 * 1024          # largest file allowed by Cloudflare Pages
MAX_FILES = 20000                # largest number of files on its free plan

HEADERS = """# These headers let the voice search page use several threads.
# They are not used for other pages, where they would block the audio.
/asr/web/*
  Cross-Origin-Opener-Policy: same-origin
  Cross-Origin-Embedder-Policy: require-corp

/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
"""
REDIRECTS = """# The top address leads to the home page.
/            /html/   302
/index.html  /html/   302
"""

def wanted():
    files = {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'html', '*.html'))):
        files['html/' + os.path.basename(f)] = f
    for f in sorted(glob.glob(os.path.join(ROOT, 'html', 'v', '*.json'))):      # one file per verse, for the verse of the day
        files['html/v/' + os.path.basename(f)] = f
    web = os.path.join(ROOT, 'asr', 'web')
    for rel in ['voice_search.html', 'vs_score.js']:
        files['asr/web/' + rel] = os.path.join(web, rel)
    for sub in ['vendor', 'data']:
        for f in sorted(glob.glob(os.path.join(web, sub, '**', '*'), recursive=True)):
            if os.path.isfile(f):
                files['asr/web/' + os.path.relpath(f, web).replace(os.sep, '/')] = f
    return files

def main():
    files = wanted()
    # stop if something does not belong here
    for rel in files:
        low = rel.lower()
        if low.endswith(('.wav', '.onnx', '.mp3', '.py')) or '/model/' in low or 'rec_test' in low or 'read_test' in low:
            sys.exit(f'this file must not be published: {rel}')
    big = [(rel, os.path.getsize(src)) for rel, src in files.items() if os.path.getsize(src) > MAX]
    if big:
        for rel, n in big: print(f'larger than 25 MiB: {rel} ({n / 1048576:.1f} MiB)')
        sys.exit('some files are too large for the web host')
    if len(files) + 2 > MAX_FILES:
        sys.exit(f'too many files ({len(files)})')

    os.makedirs(OUT, exist_ok=True)
    keep = set(files) | {'_headers', '_redirects'}
    stale = []
    for f in glob.glob(os.path.join(OUT, '**', '*'), recursive=True):
        rel = os.path.relpath(f, OUT).replace(os.sep, '/')
        if os.path.isfile(f) and rel not in keep: stale.append(rel)
    if stale:
        to = os.path.join(ROOT, '_to_delete', 'public_stale_' + time.strftime('%Y-%m-%d_%H%M%S'))
        for rel in stale:
            os.makedirs(os.path.dirname(os.path.join(to, rel)), exist_ok=True)
            shutil.move(os.path.join(OUT, rel), os.path.join(to, rel))
        print(f'{len(stale)} old files moved to {os.path.relpath(to, ROOT)}/')

    for rel, src in files.items():
        dst = os.path.join(OUT, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    open(os.path.join(OUT, '_headers'), 'w', encoding='utf-8').write(HEADERS)
    open(os.path.join(OUT, '_redirects'), 'w', encoding='utf-8').write(REDIRECTS)

    total = sum(os.path.getsize(s) for s in files.values())
    r2dev = sum(1 for rel in files if rel.endswith('.html') and 'r2.dev' in open(os.path.join(OUT, rel), encoding='utf-8').read())
    print(f'public/: {len(files) + 2} files ({total / 1048576:.1f} MiB). Largest: '
          + max(((os.path.getsize(s), r) for r, s in files.items()))[1])
    if r2dev:
        print(f'warning: {r2dev} pages still use an r2.dev address')

if __name__ == '__main__':
    main()
