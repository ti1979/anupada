### How it was made

A summary for readers who want to know how far they can trust what they see.

#### 1. The Pāli text
Taken from VRI's files by script, never typed by hand. See [sources.md](sources.md).

#### 2. Word-by-word gloss
Every word has its meaning and grammar. The glosses were drafted with an AI model (Claude, made by Anthropic) and compared with dictionaries. A script checks that the glossed words, put together, match the verse.

#### 3. Translations
- **English** has up to three versions: *Literal* follows the Pāli closely, *Modern* is plain present-day English, and *Müller* is the 1881 translation (Dhammapada only). The modern version was made by comparing the first and the third with the Pāli.
- **Other languages** were drafted with AI from the Pāli and the glosses. The aim is language a person would use today, with the Buddhist terms that are normal in that language.
- In Thai, Burmese, Sinhala, Lao and Khmer, the Dhammacakkappavattana Sutta follows the style of temple chanting books, and a plain version is given in the notes.
- Copyrighted translations were not copied.

#### 4. Audio
All voices are synthesized; none is a recording of a person.

| Text | Pāli voice |
|---|---|
| Dhammapada | Google Hindi voice reading the Pāli in Devanagari |
| Dhammacakkappavattana Sutta | Azure Hindi voices, male and female, guided by phonetic symbols (`dhammapada/scripts/pali_ipa.py`) |

No text-to-speech service offers a Pāli voice, so some sounds differ from traditional chanting. The voice for each translation is listed in `languages.json`.

#### 5. How far it has been checked
Each translation has a status in the data:

| Status | Meaning |
|---|---|
| `draft` | AI draft |
| `checked` | passed the automatic checks (key terms, data format, audio) |
| `reviewed` | corrected after reports from readers |
| `verified` | confirmed by a native reader or a specialist |

Today everything is `draft`. AI drafts can contain mistakes. Please read them as a help towards the Pāli, not as a final authority. Reports from native readers are the most useful contribution you can make.
