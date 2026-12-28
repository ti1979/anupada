### Anupada — Verses and discourses in Pāli

Early Buddhism as it was taught in Pāli, made easy to pick up: the original text, a plain translation in your language, a word-by-word gloss, and audio, side by side on one page.

It is free, with no ads, no account and nothing for sale. The translations and glosses are made with the help of AI, and the audio uses synthesized (text-to-speech) voices.

- **Website:** https://anupada.org
- **日本語の説明:** [docs/ja/README_ja.md](docs/ja/README_ja.md)

#### What you can read and hear now

| Text | Content | Languages | Audio |
|---|---|---|---|
| Dhammapada | 26 chapters, 423 verses | 12 | Pāli, every translation, every glossed word |
| Dhammacakkappavattana Sutta (SN 56.11) | The Buddha's first discourse, 21 sections | 12 | Pāli (male and female voice), every translation, every glossed word |

Languages: English, Japanese, Spanish, Thai, Burmese, Khmer, Lao, Sinhala, Vietnamese, Swahili, French, Swedish.

**All translations are still drafts.** They have not yet been checked by native readers, and each one is marked `draft` in the data. Progress by text and language, with links to the original Pāli: [docs/texts.md](docs/texts.md).

#### What would you like to do?

| I want to… | Start here |
|---|---|
| read and listen | the website above |
| practise by ear in the terminal, verse by verse | [docs/listen.md](docs/listen.md) |
| download MP3 or PDF for offline use | the *Downloads* page of the website |
| run the site on my own computer | [docs/run-locally.md](docs/run-locally.md) |
| use the texts and translations as data (JSON) | [docs/data-format.md](docs/data-format.md) |
| check where the Pāli text comes from | [docs/sources.md](docs/sources.md) |
| improve the voice search, or test it with my own voice | [docs/voice-search.md](docs/voice-search.md) |
| translate into a language that is missing | [docs/add-a-language.md](docs/add-a-language.md) |
| report a mistake | [Issues](https://github.com/ti1979/anupada/issues) (one verse per report) |
| know how the translations and audio were made | [docs/how-it-was-made.md](docs/how-it-was-made.md) |
| find other Pāli resources | [docs/references.md](docs/references.md) |

#### Quick start

You need Python 3. Nothing else has to be installed to read the site on your computer.

```bash
git clone https://github.com/ti1979/anupada.git
cd anupada/dhammapada
python3 asr/web/serve.py
```

Then open http://localhost:8765/ in your browser. You can also use *Code → Download ZIP* instead of `git clone`.

The texts, translations and glosses work without a connection. Audio and the voice-search model are not in this repository; the pages load them from files.anupada.org.

#### What is in this repository

| Folder or file | Content |
|---|---|
| `dhammapada/data/`, `dhammacakka/data/` | Pāli text, translations, glosses and notes as JSON, and the unchanged source files from VRI |
| `dhammapada/html/` | The finished web pages |
| `dhammapada/scripts/`, `dhammacakka/scripts/` | Python scripts that build the data and pages |
| `dhammapada/asr/` | Voice search: the browser code, the scoring and the test sets |
| `glossary.json` | 74 key terms with explanations |
| `languages.json`, `ui.json` | The languages, and the interface text for each |
| `schema/` | JSON Schema files for checking the data |
| `tools/` | `listen.py` for reading and listening in the terminal, and the data checks |
| `fonts/` | Noto fonts for all the scripts used |
| `docs/` | The guides listed above |

#### Voice search

Say a line or a word, in Pāli or in one of the 12 languages, and the site finds it. The recognition runs inside your browser, and **your voice is never sent anywhere**. It searches the texts on this site; it does not write down arbitrary speech.

Whole lines are found reliably; single words are harder in some languages. Results and how to help: [docs/voice-search.md](docs/voice-search.md).

#### Licences

| Part | Terms |
|---|---|
| Pāli text | Vipassana Research Institute (VRI). Free for non-commercial use, credit VRI, keep in sync with their files |
| Translations, glosses, notes, guides | [CC BY-NC-SA 4.0](LICENSE-CONTENT.txt) |
| Audio in a translation language | CC BY-NC-SA 4.0 |
| Audio that contains Pāli | VRI's terms: non-commercial use only, credit VRI |
| Code | [MIT](LICENSE-CODE) |

The texts, translations and audio may be used for non-commercial purposes only. Credit Anupada for the translations and VRI for the Pāli text. If you make a new translation, please work from the Pāli rather than from the translations here. Details: [LICENSE](LICENSE) and [docs/sources.md](docs/sources.md).

#### Support

Anupada stays free whatever happens. How support would be used: [docs/FUNDING.md](docs/FUNDING.md).

Made by Amblery, a private individual not connected with any temple or organization.
