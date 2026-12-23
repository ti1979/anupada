### Data format

Everything is plain UTF-8 JSON. The schemas are in `schema/`.

#### Files

| File | Content |
|---|---|
| `dhammapada/data/index.json` | List of chapters |
| `dhammapada/data/chapters/dhp_ch01.json` … `dhp_ch26.json` | One file per chapter |
| `dhammacakka/data/dhammacakka.json` | The whole discourse, 21 sections |
| `glossary.json` | Key terms, their word forms and explanations |
| `languages.json` | Language codes, names and voices |
| `*/data/raw/` | Source files. Do not edit |

#### Example: print a verse in Pāli and Thai

```python
import json
chapter = json.load(open("dhammapada/data/chapters/dhp_ch01.json", encoding="utf-8"))
verse = chapter["verses"][0]
print(verse["id"], *verse["pali"], sep="\n")
print(verse["tr"]["th"], "-", verse["tr_status"]["th"])
```

#### Fields of a verse

| Field | Meaning |
|---|---|
| `id`, `num`, `chapter` | `dhp1` … `dhp423`, the standard verse numbers |
| `pali` | Pāli text, one string per line |
| `variants` | Other readings noted by VRI |
| `pages` | Page in four printed editions: `M` Myanmar, `V` VRI, `P` PTS, `T` Thai |
| `gloss` | Word list: `pi` (word), `grammar`, `en`, `ja` and the other language codes |
| `en_literal` | Literal English |
| `muller` | Müller's translation of 1881 |
| `tr` | Translation for each language code |
| `tr_status` | `todo`, `draft`, `checked`, `reviewed` or `verified`, for each language |
| `notes` | Notes, each with its language and its basis |
| `audio` | File name for each language. Add `https://files.anupada.org/` in front to get the MP3 |
| `corrections` | What was corrected, when and why |
| `verified` | `true` only after a qualified person has checked the whole entry |

#### Extra fields in a discourse

The discourse file has `sections` (`dc1` … `dc21`) instead of verses, with these additional fields:

| Field | Meaning |
|---|---|
| `source_pi` | The text exactly as VRI prints it |
| `reading` | The text for reading. Parts with `added: true` fill in "…pe…" |
| `title_en`, `title_ja`, … | Section title in each language |

#### Checking your changes

```bash
pip install jsonschema
python3 tools/check_data.py
```
