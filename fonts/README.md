### Fonts

Noto Serif (Latin with Pāli diacritics, Vietnamese) and Noto Serif for Japanese, Thai, Burmese, Khmer, Lao and Sinhala. They are included so that pages and PDF files look the same everywhere and nothing is loaded from other sites.

| Folder | Used for | Source |
|---|---|---|
| `files/`, `fonts.css` | Browser. Split into small parts by character range, weights 400 and 700 | npm packages `@fontsource/noto-serif` 5.3.1, `noto-serif-jp` 5.3.2, and `noto-serif-thai`, `-myanmar`, `-khmer`, `-lao`, `-sinhala` 5.3.1 |
| `ttf/`, `pdf.css` | PDF files. Complete fonts | https://github.com/notofonts/notofonts.github.io and https://github.com/notofonts/noto-cjk |

Licence: SIL Open Font License 1.1 (`OFL.txt`, `ttf/OFL.txt`, `ttf/LICENSE-noto-cjk.txt`).
