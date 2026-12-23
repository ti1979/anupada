### Run Anupada on your own computer

#### Read and listen

You need Python 3.

```bash
git clone https://github.com/ti1979/anupada.git
cd anupada/dhammapada
python3 asr/web/serve.py
```

Open http://localhost:8765/ in your browser. Press Ctrl+C in the terminal to stop. The server is reachable only from your own computer.

| Part | Without a connection |
|---|---|
| Text, translations, glosses, text search | works |
| Audio | needs a connection; loaded from files.anupada.org |
| Voice search | works after you have downloaded the model once (below) |

Tested on Debian 13. It should also work on Windows and macOS, but this has not been tested; reports are welcome.

#### Turn on voice search

On your own computer the page looks for the speech model in a local folder. Download it once (about 355 MB):

```bash
cd anupada/dhammapada
mkdir -p asr/web/model
curl -L -o asr/web/model/phoneme_int8.onnx https://files.anupada.org/models/phoneme_int8.onnx
```

Open the site through `serve.py`, not by double-clicking a file. Browsers allow the microphone only on `https://` or `http://localhost`.

#### Change something and rebuild the pages

The pages in `dhammapada/html/` are built from the JSON files. After editing the data, run:

```bash
cd anupada/dhammapada
python3 scripts/make_review.py 1        # one chapter (1 to 26)
python3 scripts/make_search.py          # the search page
python3 scripts/make_home.py            # the home page
python3 ../dhammacakka/scripts/make_page.py   # the Dhammacakkappavattana Sutta
```

No extra Python packages are needed for these steps.

#### Rebuild the Pāli text from VRI's files

```bash
cd anupada/dhammapada
python3 scripts/build_chapters.py            # check only: 26 chapters, 423 verses
python3 scripts/build_chapters.py --write    # write the chapter files
python3 ../dhammacakka/scripts/build_sutta.py --write
```

Translations, glosses and notes are kept when you rebuild.

#### Make your own audio

This needs your own Google Cloud or Azure account and key. The voices are listed in `languages.json`. Never put a key in the repository.
