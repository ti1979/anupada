### Sources and licences

#### Pāli text

All Pāli text comes from the Chaṭṭha Saṅgāyana Tipiṭaka (the Sixth Council edition) published by the **Vipassana Research Institute (VRI)**.

- Reading site: https://tipitaka.org
- Source files: https://github.com/VipassanaTech/tipitaka-xml (folder `deva master`)

<!-- status:sources:start -->
| Text | VRI file | VRI version (commit) | Date of that version |
|---|---|---|---|
| Dhammapada | [`s0502m.mul.xml`](https://github.com/VipassanaTech/tipitaka-xml/blob/d1ff38dcc0284f6470d365068c414d4d45f966f3/deva%20master/s0502m.mul.xml) | `d1ff38d` | 2026-11-30 |
| Dhammapada commentary (story titles only) | [`s0502a.att.xml`](https://github.com/VipassanaTech/tipitaka-xml/blob/d1ff38dcc0284f6470d365068c414d4d45f966f3/deva%20master/s0502a.att.xml) | `d1ff38d` | 2026-11-30 |
| Dhammacakkappavattana Sutta | [`s0305m.mul.xml`](https://github.com/VipassanaTech/tipitaka-xml/blob/c2e2ad64164ee185c001e9810b39866433fe8f1d/deva%20master/s0305m.mul.xml) | `c2e2ad6` | 2026-11-27 |
<!-- status:sources:end -->

**How it is kept faithful.** The source files are stored unchanged in `data/raw/vri/`. They are converted from Devanagari to Roman letters with VRI's own conversion rules (`dhammapada/scripts/vri_deva.py`). The words, spelling and punctuation are not edited. If something looks wrong, it is reported to VRI instead of being changed here. Other readings recorded by VRI are kept in the `variants` field.

**Where something is added.** In the Dhammacakkappavattana Sutta, passages that the printed text shortens with "…pe…" are written out for reading and listening. They are marked `added: true` and shown in a lighter colour. The original line is kept in `source_pi`.

**How to check it yourself.**

```bash
cd dhammapada  && python3 scripts/sync_vri.py    # compares with VRI's current files; changes nothing
cd ../dhammacakka && python3 scripts/sync_vri.py
```

VRI corrects its files from time to time. The comparison is meant to be run twice a month.

**VRI's terms:** free for non-commercial use, credit the Vipassana Research Institute, and keep the text in sync with their repository. These terms apply to the Pāli text wherever it appears in this repository, on the website, in the PDF files and in audio.

#### Other material used

| Source | Used for | Terms |
|---|---|---|
| F. Max Müller, *The Dhammapada* (1881), [Project Gutenberg #2017](https://www.gutenberg.org/ebooks/2017) | Shown as the older English translation | Public domain |
| [Digital Pāḷi Dictionary](https://digitalpalidictionary.github.io/) | Checking the word-by-word glosses; no text copied | CC BY-NC-SA 4.0 |
| [wav2vec2-xlsr-53-espeak-cv-ft](https://huggingface.co/facebook/wav2vec2-xlsr-53-espeak-cv-ft) | Voice search model | Apache-2.0 |
| [ONNX Runtime Web](https://github.com/microsoft/onnxruntime) 1.20.1 | Runs the model in the browser | MIT |
| [Noto fonts](https://notofonts.github.io/) | All scripts on the site and in the PDFs | SIL OFL 1.1 |
| Google Cloud Text-to-Speech, Microsoft Azure Speech | Audio | Each provider's terms |

Dictionaries and other translations that were only consulted, or not used at all, are in [references.md](references.md).

#### Licence of this project's own work

- **Translations, glosses, notes, guides:** CC BY-NC-SA 4.0. You may share and adapt them for non-commercial purposes if you give credit, say what you changed, and use the same licence. This does not include the Pāli text printed next to them.
- **Audio:** audio in a translation language is CC BY-NC-SA 4.0. Audio that contains Pāli follows VRI's terms: non-commercial use only, credit VRI. The terms of the text-to-speech services may also apply.
- **AI:** this content was made with the help of AI. The licence covers whatever rights the project holds in it.
- **Code:** MIT.
- **Suggested credit:** Anupada (Amblery and contributors), CC BY-NC-SA 4.0, https://github.com/ti1979/anupada

Two requests, not conditions: if you change the Pāli text or its core meaning, please publish it under another title so that readers can tell the versions apart. If you make a new translation, please translate from the Pāli rather than from the translations here, because meaning is easily lost when a translation is translated again.
