### Read and listen in the terminal

`tools/listen.py` goes through a text one verse at a time. It shows the Pāli, every word with its meaning, and the translation, and plays the Pāli and then the translation. It is useful for learning the words by ear, and for checking a translation.

```bash
git clone https://github.com/ti1979/anupada.git
cd anupada
python3 tools/listen.py --lang fr
```

You need Linux or macOS, Python 3.8 or newer, and an audio player: mpv, ffplay (part of ffmpeg) or mpg123. No Python packages are needed. The audio is played from files.anupada.org, so you also need to be online.

#### Keys

| Key | What it does |
|---|---|
| space | pause, go on |
| `n` or → / `b` or ← | next / previous verse |
| `r` | the same verse again |
| `s` | skip the audio that is playing |
| `g` | go to a verse number |
| `w` | play every word, with its meaning |
| `p` | after the Pāli, a pause of the same length to say it yourself |
| `m` | mark the verse, with a note |
| `a` | go on by itself, or stop after each verse |
| `+` `-` | speed (not with mpg123) |
| `q` | quit; next time it continues here |

#### Ways to practise

- **Listen and repeat:** `--repeat`, with `--ch 1` for a first chapter.
- **Word by word:** `--words`. Say the meaning before you look at it.
- **Two languages:** `--lang sv --with ja` shows two translations side by side. `--both` also plays the second one.
- **The discourse often chanted in temples:** `--text dc`.

All options: `python3 tools/listen.py --help`. Messages are in English or Japanese (`--ui ja`).

#### If something sounds or reads wrong

Mark it with `m`. `--marks` lists your marks, and `--only-marked` plays those verses again. The marks stay on your computer, in `~/anupada_notes`. If you would like to share a correction, please open an issue on GitHub with the verse number and your note.

The voices are synthesized, not human recordings, and the translations are drafts. Please do not take the pronunciation as a model of traditional chanting.
