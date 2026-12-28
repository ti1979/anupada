#!/usr/bin/env python3
"""Read and listen in the terminal: Pāli, word-by-word glosses and a translation, one verse after another.

  python3 tools/listen.py --lang sv                # the Dhammapada with Swedish; continues where you stopped
  python3 tools/listen.py --lang sv --with ja      # a second language beside it (default: English; --with none for only one)
  python3 tools/listen.py --ch 24                  # one chapter
  python3 tools/listen.py --from 100               # from verse 100
  python3 tools/listen.py --text dc                # Dhammacakkappavattana Sutta
  python3 tools/listen.py --repeat                 # after each Pāli line, a pause as long as the line, to say it yourself
  python3 tools/listen.py --marks                  # the places you marked
  python3 tools/listen.py --only-marked            # listen to those again

Needs Linux or macOS, Python 3.8 or newer, and one of mpv, ffplay (part of ffmpeg) or mpg123. No Python packages.
Audio on your computer (dhammapada/r2/, dhammacakka/r2/) is used first; otherwise it is played from files.anupada.org.
Your marks and your place are kept in ~/anupada_notes (--notes to change). Nothing is sent anywhere, and the texts are not changed.
"""
import argparse, csv, datetime, glob, json, locale, os, re, select, shutil, signal, subprocess, sys, time, unicodedata
try: import termios, tty
except ImportError: sys.exit('This program needs a Linux or macOS terminal (on Windows, use WSL).')

TOP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
BASE = 'https://files.anupada.org/'
B, D, Y, C, G, R0 = '\033[1m', '\033[2m', '\033[33m', '\033[36m', '\033[32m', '\033[0m'
load = lambda p: json.load(open(p, encoding='utf-8'))

# ---- messages (--ui en / ja) ----
MSG = {
 'en': {'keys': 'space pause   n next   b back   r again   s skip this audio   g go to   m mark   w word audio   p repeat pause   a auto/manual   +/- speed   q quit',
        'pause': '■ paused (space to go on)', 'resume': '▶ playing', 'num': '  number: ', 'nohit': '{} not found', 'words': 'word audio: {}', 'on': 'on (from the next verse)', 'off': 'off',
        'auto': 'goes on by itself', 'manual': 'stops after each verse (n: next)', 'speed': 'speed {} (from the next audio)', 'rep': 'pause to repeat: {}', 'your': '… your turn',
        'noaudio': '{}: no audio', 'kind': '  kind: a audio / t translation / w word gloss / o other (empty: cancel): ', 'cancel': 'cancelled', 'memo': '  note (may be empty): ',
        'marked': '✔ {} marked ({})', 'notr': '(no translation)', 'after': 'n next   r again   m mark', 'end': 'The end.', 'stop': 'Stopped at {}. The same command continues from here.',
        'items': '{} items', 'from': ' (from {})', 'none': 'nothing found', 'tty': 'run this in a terminal', 'lang': '{} is not in languages.json',
        'player': 'No audio player found. Install one of them, for example: sudo apt install mpv   (macOS: brew install mpv)', 'pi': 'Pāli',
        'head': 'Chapter {}  {}   verse {}', 'dc': 'Dhammacakkappavattana Sutta   section {}  {}', 'title': 'title_en',
        'cols': ['date', 'place', 'kind', 'note', 'translation'], 'kinds': {'a': 'audio', 't': 'translation', 'w': 'gloss', 'o': 'other'}},
 'ja': {'keys': 'スペース 一時停止/再開   n 次   b 前   r もう一度   s 今の音声を飛ばす   g 番号へ   m 印   w 単語の音声   p まねる間   a 自動/手動   +/- 速さ   q 終了',
        'pause': '■ 一時停止（スペースで再開）', 'resume': '▶ 再開', 'num': '  番号: ', 'nohit': '{} は見つかりません', 'words': '単語の音声: {}', 'on': 'あり（次から）', 'off': 'なし',
        'auto': '自動で次へ進む', 'manual': '1つごとに止まる（n で次へ）', 'speed': '速さ {}（次の音声から）', 'rep': 'まねて言う間: {}', 'your': '… どうぞ',
        'noaudio': '{}: 音声なし', 'kind': '  印の種類 a 音声 / t 訳 / w 逐語訳 / o ほか（空なら取り消し）: ', 'cancel': '取り消しました', 'memo': '  メモ（なくてもよい）: ',
        'marked': '✔ {} に印をつけました（{}）', 'notr': '（訳なし）', 'after': 'n 次   r もう一度   m 印', 'end': '最後まで終わりました。', 'stop': '{} で終わりました。次は同じコマンドで、ここから続けられます。',
        'items': '{} 件', 'from': '（{} から）', 'none': '当てはまる所がありません', 'tty': 'ターミナルから実行してください', 'lang': '{} は languages.json にありません',
        'player': '音声を鳴らす道具がありません。どれか1つ入れてください: sudo apt install mpv', 'pi': 'パーリ語',
        'head': '第{}章  {}   {}偈', 'dc': '初転法輪経   第{}節  {}', 'title': 'title_ja',
        'cols': ['日時', '場所', '種類', 'メモ', '訳'], 'kinds': {'a': '音声', 't': '訳', 'w': '逐語訳', 'o': 'ほか'}}}
M = MSG['en']

# ---- layout ----
def width(s): return sum(0 if unicodedata.category(c) in ('Mn', 'Me', 'Cf') else 2 if unicodedata.east_asian_width(c) in 'WF' else 1 for c in s)
def cut(s, w):
    if width(s) <= w: return s + ' ' * (w - width(s))
    out = ''
    for c in s:
        if width(out + c) > w - 1: break
        out += c
    return out + '…' + ' ' * (w - 1 - width(out))
def wrap(s, w):
    """Lines of at most w columns, also for languages written without spaces."""
    lines, cur = [], ''
    for tok in re.findall(r'[^\s\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u3000-\u9fff\uff00-\uffef]+|\s+|[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u3000-\u9fff\uff00-\uffef]', s):
        if cur and width(cur + tok) > w and not tok.isspace() and tok not in '、。」』）' and not unicodedata.category(tok[0]).startswith('M'):
            lines.append(cur.rstrip()); cur = ''
        cur += tok if cur or not tok.isspace() else ''
    return lines + ([cur.rstrip()] if cur.strip() else [])

# ---- texts ----
def items_dhp(ch):
    out = []
    for f in sorted(glob.glob(os.path.join(TOP, 'dhammapada/data/chapters/dhp_ch*.json'))):
        c = load(f)
        if ch and c['chapter'] != ch: continue
        for v in c['verses']:
            def files(l, n=v['num']): return [[f'dhammapada/{x}_dhp_{n:03d}.mp3' for x in (('pi-m', 'pi') if l == 'pi' else (l,))]]
            out.append({'num': v['num'], 'id': v['id'], 'head': M['head'].format(c['chapter'], c['title_pi'], v['num']), 'pali': v['pali'], 'gloss': v['gloss'], 'tr': v['tr'], 'files': files})
    return out
def items_dc(voice):
    found = {}
    def files(l, i):
        if l not in found:
            p = os.path.join(TOP, f'dhammacakka/audio_manifest/{voice if l == "pi" else l}_dc_manifest.json'); found[l] = load(p) if os.path.exists(p) else []
        return [[x['r2_key']] for x in found[l] if x['id'] == i]
    return [{'num': s['num'], 'id': s['id'], 'head': M['dc'].format(s['num'], s[M['title']]), 'pali': [s['pali']], 'gloss': s['gloss'], 'tr': s['tr'],
             'files': (lambda l, i=s['id']: files(l, i))} for s in load(os.path.join(TOP, 'dhammacakka/data/dhammacakka.json'))['sections']]

# ---- audio ----
_made = None
def places(names):
    """Where to find a recording: files on this computer first, then the website. names: other names for the same recording, best first."""
    global _made
    here = [p for k in names for p in (os.path.join(TOP, d, 'r2', k) for d in ('dhammapada', 'dhammacakka')) if os.path.exists(p)]
    if here: return here[:1]
    if _made is None:                                          # recordings that have been made, from the logs in the repository
        _made = set()
        for d in ('dhammapada', 'dhammacakka'):
            p = os.path.join(TOP, d, 'audio_log.csv')
            if os.path.exists(p): _made |= {r[1] for r in csv.reader(open(p, encoding='utf-8', newline='')) if len(r) > 1}
    return [BASE + k for k in names if k in _made]
def player(name=None):
    for p in ([name] if name else ['mpv', 'ffplay', 'mpg123']):
        if shutil.which(p): return p
    sys.exit(M['player'])
def command(p, f, speed):
    n = os.path.basename(p)
    if n == 'mpv': return [p, '--no-video', '--really-quiet', '--no-input-terminal', '--no-config', f'--speed={speed}', f]
    if n == 'ffplay': return [p, '-nodisp', '-autoexit', '-loglevel', 'quiet', '-af', f'atempo={speed}', f]
    return [p, '-q', f]                                       # mpg123 keeps its own speed

class Keys:
    """Reads single keys."""
    def __init__(s): s.fd = sys.stdin.fileno(); s.old = termios.tcgetattr(s.fd)
    def __enter__(s): tty.setcbreak(s.fd); return s
    def __exit__(s, *a): termios.tcsetattr(s.fd, termios.TCSADRAIN, s.old)
    def get(s, t):
        if not select.select([s.fd], [], [], t)[0]: return None
        k = os.read(s.fd, 1)
        if not k: return 'q'                                  # input closed
        if k == b'\x1b':                                      # arrow keys
            rest = os.read(s.fd, 2) if select.select([s.fd], [], [], 0.05)[0] else b''
            return {b'[C': 'n', b'[D': 'b'}.get(rest, '')
        return k.decode('ascii', 'ignore').lower()
    def ask(s, prompt):
        termios.tcsetattr(s.fd, termios.TCSADRAIN, s.old)
        try: return input(prompt).strip()
        except EOFError: return ''
        finally: tty.setcbreak(s.fd)

class App:
    def __init__(s, a, items, keys):
        s.a, s.items, s.keys = a, items, keys
        s.speed, s.words, s.auto, s.rep = a.speed, a.words, not a.manual, a.repeat
        s.proc, s.i, s.jump, s.code = None, 0, None, 0
    def start(s, f): s.proc = subprocess.Popen(command(s.a.player, f, s.speed), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    def send(s, sig):
        if s.proc and s.proc.poll() is None:
            try: os.killpg(s.proc.pid, sig)
            except ProcessLookupError: pass
    def stop(s):
        s.send(signal.SIGTERM); s.send(signal.SIGCONT)
        if s.proc:
            try: s.proc.wait(1)
            except subprocess.TimeoutExpired: s.send(signal.SIGKILL); s.proc.wait()
        s.proc = None
    # keys
    def note(s, msg): print(f'  {D}{msg}{R0}', flush=True)
    def key(s, k):
        """None if handled here, else where to go"""
        if k in ('n', 'b', 'r', 's', 'q'): return {'n': 'next', 'b': 'prev', 'r': 'repeat', 's': 'skip', 'q': 'quit'}[k]
        if k == 'g':
            t = s.keys.ask(M['num']); hit = [i for i, x in enumerate(s.items) if str(x['num']) == t]
            if hit: s.jump = hit[0]; return 'goto'
            s.note(M['nohit'].format(t))
        elif k == 'm': s.mark()
        elif k == 'w': s.words = not s.words; s.note(M['words'].format(M['on'] if s.words else M['off']))
        elif k == 'p': s.rep = not s.rep; s.note(M['rep'].format(M['on'] if s.rep else M['off']))
        elif k == 'a': s.auto = not s.auto; s.note(M['auto'] if s.auto else M['manual'])
        elif k in ('+', '=', '-'): s.speed = round(min(2.0, max(0.5, s.speed + (-0.1 if k == '-' else 0.1))), 1); s.note(M['speed'].format(s.speed))
        elif k in ('?', 'h'): s.note(M['keys'])
        return None
    def pause(s):
        s.send(signal.SIGSTOP); print(f'  {Y}{M["pause"]}{R0}', flush=True)
        while True:
            k = s.keys.get(0.5)
            if k == ' ': s.send(signal.SIGCONT); s.note(M['resume']); return None
            r = s.key(k) if k else None
            if r: return r
    def wait(s, seconds=None):
        """Until the audio ends, or for some seconds (0: until a key is pressed)"""
        end = time.time() + seconds if seconds else None
        while True:
            if s.proc and s.proc.poll() is not None: s.code = s.proc.returncode; s.proc = None; return None
            if end and time.time() >= end: return None
            k = s.keys.get(0.05)
            if not k: continue
            t = time.time()
            if k == ' ' and seconds == 0: return 'next'
            if k in 'mg': s.send(signal.SIGSTOP)
            r = s.pause() if k == ' ' else s.key(k)
            if k in 'mg' and not r: s.send(signal.SIGCONT)
            if end: end += time.time() - t
            if r: return r
    def play(s, files, label, again=False):
        """files: list of recordings, each a list of possible names. None when finished."""
        if label: print(f'  {C}♪ {label}{R0}', flush=True)
        for names in files or [[]]:
            done = False
            for f in places(names):
                t = time.time(); s.start(f); r = s.wait(); s.stop(); t = time.time() - t
                if r == 'skip': return None
                if r: return r
                if s.code == 0 and t > 0.25: done = s.heard = True; break   # otherwise the file could not be opened: try the next name
            if not done: s.note(M['noaudio'].format(label or os.path.basename((names or ['—'])[0]))); continue
            if again and s.rep:
                s.note(M['your']); r = s.wait(t + 0.5)
                if r and r != 'skip': return r
        return None
    # marks
    def mark(s):
        x = s.items[s.i]; k = (s.keys.ask(M['kind']) or ' ')[0].lower()
        if k not in M['kinds']: s.note(M['cancel']); return
        memo = s.keys.ask(M['memo']); p = marks_path(s.a); new = not os.path.exists(p); os.makedirs(s.a.notes, exist_ok=True)
        with open(p, 'a', encoding='utf-8', newline='') as f:
            w = csv.writer(f)
            if new: w.writerow(M['cols'])
            w.writerow([datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), x['id'], M['kinds'][k], memo, x['tr'].get(s.a.lang) or ''])
        print(f'  {G}{M["marked"].format(x["id"], M["kinds"][k])}{R0}', flush=True)
    # one verse
    def show(s, x):
        cols = min(shutil.get_terminal_size((100, 30)).columns, 130); L = s.a.langs
        print(f'\n{D}{"─" * cols}{R0}\n{B}{x["head"]}{R0}  {D}[{s.i + 1}/{len(s.items)}]{R0}')
        for p in x['pali']:
            for l in wrap(p, cols - 2): print(f'{Y}{l}{R0}')
        print(); w1 = min(max([width(g['pi']) for g in x['gloss']] + [6]), 28); w2 = max(16, (cols - w1 - 4 - 2 * len(L)) // len(L))
        for g in x['gloss']: print(f'  {Y}{cut(g["pi"], w1)}{R0}  ' + '  '.join((D if i else '') + cut(g.get(l) or '—', w2) + R0 for i, l in enumerate(L)))
        print()
        for i, l in enumerate(L):
            for j, t in enumerate(wrap(x['tr'].get(l) or M['notr'], cols - 6)): print(f'{"" if i else B}{l + " " if not j else "   "} {t}{R0}')
        print(flush=True)
    def one(s, x):
        s.show(x); s.heard = False; r = s.play(x['files']('pi'), M['pi'], again=True)
        if r: return r
        if s.words:
            for g in x['gloss']:
                if not g.get('audio'): continue
                print(f'  {C}♪{R0} {Y}{g["pi"]}{R0}  ' + '  '.join(g.get(l) or '—' for l in s.a.langs), flush=True)
                r = s.play([[g['audio'].replace('words/', 'words/m/'), g['audio']]], '', again=True)
                if r: return r
        for l in s.a.langs[:2 if s.a.both else 1]:
            r = s.wait(0.5)
            if r and r != 'skip': return r
            r = s.play(x['files'](l), s.a.names[l])
            if r: return r
        if not s.auto or not s.heard: s.note(M['after']); return s.wait(0)
        return s.wait(s.a.gap)
    def run(s):
        while 0 <= s.i < len(s.items):
            save_place(s.a, s.items[s.i]['num']); r = s.one(s.items[s.i]); s.stop()
            if r == 'quit': break
            if r == 'goto': s.i = s.jump
            elif r == 'prev': s.i = max(0, s.i - 1)
            elif r != 'repeat': s.i += 1
        else: print('\n' + M['end']); save_place(s.a, None); return
        print('\n' + M['stop'].format(s.items[s.i]['head']))

# ---- your notes ----
marks_path = lambda a: os.path.join(a.notes, f'{a.lang}_marks.csv')
def marks(a):
    p = marks_path(a); return list(csv.reader(open(p, encoding='utf-8', newline='')))[1:] if os.path.exists(p) else []
place_key = lambda a: f'{a.lang}/{a.text}' + (f'/ch{a.ch}' if a.ch else '')
def save_place(a, num):
    if a.only_marked: return
    p = os.path.join(a.notes, 'state.json'); os.makedirs(a.notes, exist_ok=True); d = load(p) if os.path.exists(p) else {}
    if num is None: d.pop(place_key(a), None)
    else: d[place_key(a)] = num
    json.dump(d, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(p + '.tmp', p)

def main(argv=None, **defaults):
    global M
    names = {l['code']: l['native'] for l in load(os.path.join(TOP, 'languages.json'))['languages']}
    mine = (os.environ.get('LC_ALL') or os.environ.get('LANG') or locale.getlocale()[0] or 'en')[:2]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--lang', default=mine if mine in names else 'en', help='translation: ' + ' '.join(names)); ap.add_argument('--with', dest='second', default='en', help='second language beside it, or none')
    ap.add_argument('--text', choices=['dhp', 'dc'], default='dhp', help='dhp: Dhammapada, dc: Dhammacakkappavattana Sutta')
    ap.add_argument('--ch', type=int, help='one chapter of the Dhammapada'); ap.add_argument('--from', dest='start', type=int, help='start at this verse or section')
    ap.add_argument('--words', action='store_true', help='also play every word'); ap.add_argument('--repeat', action='store_true', help='pause after the Pāli to say it yourself')
    ap.add_argument('--both', action='store_true', help='also play the second language'); ap.add_argument('--manual', action='store_true', help='stop after each verse')
    ap.add_argument('--speed', type=float, default=1.0); ap.add_argument('--gap', type=float, default=1.5, help='seconds before the next verse')
    ap.add_argument('--voice', choices=['pi-m', 'pi-f', 'pi'], default='pi-m', help='Pāli voice for dc: male, female, or the earlier one')
    ap.add_argument('--marks', action='store_true', help='list your marks'); ap.add_argument('--only-marked', action='store_true')
    ap.add_argument('--ui', choices=list(MSG), default='ja' if mine == 'ja' else 'en', help='language of the messages'); ap.add_argument('--player', help='audio player to use')
    ap.add_argument('--notes', default=os.path.expanduser('~/anupada_notes'), help='folder for your marks and your place'); ap.set_defaults(**defaults)
    a = ap.parse_args(argv); a.names = names; M = MSG[a.ui]
    for l in [a.lang] + ([a.second] if a.second != 'none' else []):
        if l not in names: sys.exit(M['lang'].format(l))
    a.langs = [a.lang] + ([a.second] if a.second not in ('none', a.lang) else []); ms = marks(a)
    if a.marks:
        for m in ms: print(f'{m[1]:7s} {m[2]}  {m[3]}')
        print(M['items'].format(len(ms)), marks_path(a)); return
    items = items_dhp(a.ch) if a.text == 'dhp' else items_dc(a.voice)
    if a.only_marked: items = [x for x in items if x['id'] in {m[1] for m in ms}]
    if not items: sys.exit(M['none'])
    if not sys.stdin.isatty(): sys.exit(M['tty'])
    a.player = player(a.player); p = os.path.join(a.notes, 'state.json'); st = load(p).get(place_key(a)) if os.path.exists(p) and not a.only_marked else None
    want = a.start if a.start is not None else st
    with Keys() as k:
        app = App(a, items, k); app.i = next((i for i, x in enumerate(items) if want is not None and x['num'] >= want), 0)
        print(f'{B}{names[a.lang]}{R0} {M["items"].format(len(items))}' + (M['from'].format(items[app.i]['num']) if app.i else '') + f'\n{D}{M["keys"]}{R0}')
        try: app.run()
        except KeyboardInterrupt: print()
        finally: app.stop()

if __name__ == '__main__':
    main()
