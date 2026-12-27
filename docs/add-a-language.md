### Add a language

You can do this on your own computer without asking anyone. If you would like the result to be on the website, open an issue first so that two people do not do the same work.

The example adds Indonesian (`id`). Replace `id` with the code of your language.

#### 1. Add the language

Add one line to `languages.json`:

```json
{"code": "id", "name": "Indonesian", "native": "Bahasa Indonesia", "level": 2, "tts": null, "dir": "ltr", "font": "Noto Serif", "reviewer": null, "engine": "google"}
```

`tts` is the text-to-speech voice; `null` means there is no audio. Then prepare the chapter files:

```bash
cd anupada/dhammapada
python3 scripts/build_chapters.py --write
```

#### 2. Agree on the key terms

Before translating, decide how to render words such as *dhamma*, *nibbāna*, *dukkha* and *bhikkhu*. Use the terms normally used by Buddhists who speak your language. `glossary.json` explains each term.

#### 3. Translate a chapter

Copy the template to `dhammapada/drafts/ch01_id.py` and fill it in:

```bash
mkdir -p drafts
cp ../docs/templates/ch01_xx.py drafts/ch01_id.py
```

Work from the Pāli, the word-by-word gloss and the literal English. Do not copy published translations.

Then put it into the data and look at the page:

```bash
python3 scripts/apply_draft.py 1 --lang id            # check only
python3 scripts/apply_draft.py 1 --lang id --write
python3 scripts/make_review.py 1
python3 asr/web/serve.py
```

Always give `--lang` with your language code. Without it, every language in the draft files is written again.

You can translate a few verses at a time. "no draft" in the output only means that a verse is not in your file yet.

#### 4. Translate the Dhammacakkappavattana Sutta

Save your text as `dhammacakka/drafts/dc_id.json`:

```json
{
 "_lang": "id",
 "titles": {"dc1": "title of section 1"},
 "tr": {"dc1": "translation of section 1"}
}
```

```bash
cd ../dhammacakka
python3 scripts/apply_tr.py drafts/dc_id.json --write
python3 scripts/make_page.py
```

#### 5. Translate the buttons and menus

Copy the `en` block in `ui.json` and translate the values. Keep the keys as they are.

#### 6. Voice search (optional)

If espeak-ng supports your language, add its code to `ES` in `dhammapada/asr/lang/g2p.py`. Training needs recordings of some verses; see [voice-search.md](voice-search.md).

#### 7. Check

```bash
cd ..
pip install jsonschema
python3 tools/check_data.py
python3 tools/make_status.py     # updates the progress table
```

New translations are marked `draft`. Please leave them so until another person who reads the language well has checked them.
