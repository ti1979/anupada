### Voice search

Say a line, a phrase or a word, in Pāli or in one of the 12 languages of the site, and the site shows where it occurs. Saying 渇愛 in Japanese or "craving" in English leads to the verses about *taṇhā*. It is meant for people who cannot type Pāli letters, who find reading or typing hard, or who remember only how a verse sounds.

#### How it works

1. Your browser records your voice. Nothing is uploaded or stored.
2. A speech model turns the sound into phonemes (speech sounds), inside the browser.
3. The phonemes are compared with every line, phrase and word on the site (10,724 in Pāli, about 13,000 to 17,000 in each other language), and the five closest are shown.

Because it chooses from known texts, it can find a line even when the pronunciation is far from perfect. It does not write down speech; it looks for the best match.

#### Reading styles for Pāli

People read Pāli with the habits of their own language. A Thai reader says *p* for *b*, and a Burmese reader says *th* for *s*. You can choose your style, or "Not sure".

| Style available | Not available yet |
|---|---|
| Japanese, English, Thai, Vietnamese, Sinhala, Burmese, Lao, Swahili, French | Spanish, Khmer, Swedish |

#### Accuracy in Pāli

Measured in December 2026 with the full list of 10,724 candidates, exactly as the website searches. Each language was tested with 24 lines and 16 single words, read by a synthesized voice that imitates readers of that language.

| Reading style | Lines: right first | Single words: right first | Single words: in the top five |
|---|---|---|---|
| Lao | 100% | 88% | 100% |
| Swahili | 100% | 88% | 100% |
| French | 100% | 81% | 100% |
| English | 100% | 75% | 100% |
| Vietnamese | 100% | 75% | 88% |
| Thai | 100% | 69% | 94% |
| Burmese | 100% | 62% | 94% |
| Sinhala | 100% | 38% | 75% |

**Lines are found reliably; single words are the weak point.** A short word has few sounds, and Pāli has many similar ones: *citta* is easily taken for *sattā*, and *āsava* for *āsavā*. Reading two or three words together works better than one.

Please read these numbers with care:

- The voices were synthesized. **Real speakers of these languages have not been tested yet.** Results for Japanese readers are not listed for the same reason.
- With 16 words per language, one word changes the result by about 6 points.

#### Accuracy in the languages of the site

Lines, passages of several lines, short phrases and single words were cut out of the recorded translations of 37 verses (Swedish: 95 verses) and searched for. The first number is how often the right answer came first, the second how often it was in the top five. For lines, the right answer is the right verse; for phrases and words, the words that were said.

| Language | One line | Several lines | Phrase | One word |
|---|---|---|---|---|
| Spanish | 100% / 100% | 100% / 100% | 99% / 100% | 99% / 100% |
| French | 100% / 100% | 100% / 100% | 95% / 98% | 98% / 100% |
| English | 100% / 100% | 100% / 100% | 100% / 100% | 97% / 100% |
| Swahili | 100% / 100% | 100% / 100% | 96% / 99% | 97% / 99% |
| Japanese | 98% / 100% | 100% / 100% | 99% / 100% | 93% / 100% |
| Swedish | 98% / 100% | 99% / 100% | 77% / 85% | 90% / 99% |
| Lao | 100% / 100% | 100% / 100% | 96% / 100% | 84% / 99% |
| Burmese | 100% / 100% | 100% / 100% | 80% / 89% | 76% / 89% |
| Thai | 100% / 100% | 100% / 100% | 93% / 97% | 74% / 95% |
| Khmer | 99% / 100% | 99% / 99% | 86% / 94% | 72% / 91% |
| Sinhala | 96% / 98% | 100% / 100% | 92% / 93% | 64% / 90% |
| Vietnamese | 100% / 100% | 99% / 100% | 85% / 96% | 56% / 86% |

In languages with many short words, such as Vietnamese and Thai, a single word is often not enough. Two or three words together work better, and a whole line is best.

Please read these numbers with care:

- The recordings are synthesized voices, one for each language. **Real speakers have not been tested systematically yet.**
- The verses used for a test were never used for training, but the voice was the same. Another voice gives lower results. With a second synthesized Japanese voice, 27 of 50 phrases and words came first and 33 were in the top five; most of the misses were single words. That voice was also used to adjust the search, so even this is not a fully independent test.
- The words were cut out of sentences, which is not quite the same as saying one word alone.

Vietnamese words can be said the northern or the southern way: *v*, *d* and *gi* as [j], final *n* and *t* as [ŋ] and [k], and so on. The rules were drawn up with the help of Wikipedia's [Help:IPA/Vietnamese](https://en.wikipedia.org/wiki/Help:IPA/Vietnamese) and have not been checked by a speaker of Vietnamese. In tests with a voice model of 65 speakers this helped short phrases (51% to 60% first), but with the northern voice of the site it made them slightly worse (89% to 85%).

Vietnamese has a second sound table for learners, trained with a voice that reads Vietnamese with Japanese sounds. The better match of the two tables counts. In tests with synthesized speech, whole clauses were found reliably; short phrases and single words still often failed. Vietnamese is the weakest language at present.

Japanese words can be found by more than one reading, for example 眼 as *manako*, *me* or *gen*. Pāli terms can be said the way your language says them, such as アリヤ or ニッバーナ.

#### What we want to improve

- Single words: 95% or better in every language, starting with Vietnamese, Sinhala, Khmer and Thai
- Treat forms of the same word (*āsava*, *āsavā*) as one result
- Tests with real speakers
- Reading styles for Pāli read by Spanish and Khmer speakers
- More everyday words for each term, so that readers need not know the wording of the translation

#### Test Pāli with your own voice

This part needs Linux (it records with `arecord`) and Python with a few packages. The first run downloads a model of about 1.3 GB.

```bash
cd anupada/dhammapada
pip install torch transformers huggingface_hub numpy

# 1. Record 20 items, one at a time. Enter starts and stops, r repeats.
python3 asr/scripts/record_items.py --set 01 --take take1

# 2. Score them. Choose your reading style: ja en th vi si my lo sw fr
python3 asr/scripts/score_rec.py asr/rec_test/set01/take1 --accent en
```

The result is in `asr/rec_test/set01/take1/report.csv`:

| Column | Meaning |
|---|---|
| `rank` | Place of the right answer. 1 is a hit |
| `heard` | The sounds the model heard |
| `expected_phones` | The sounds it expected |

Your recordings and results stay on your computer; `.gitignore` keeps them out of the repository.

#### Improve the Pāli reading style of your language

1. Compare `heard` with `expected_phones` and look for a sound that is wrong again and again.
2. Add that habit to `ACCENT_SUB` in `asr/scripts/score_rec.py`. For example, `('ʋ', 'w')` means "this reader says *w* for *v*".
3. Rebuild the browser data and measure all languages again. This uses saved model output, so the model is not needed; it takes several minutes and needs numpy and Node.js.

```bash
python3 asr/web/make_web_data.py
python3 asr/web/evaluate.py --jobs 1 --misses
python3 asr/web/evaluate.py asr/rec_test/set01/take1 --accent en     # your own recording
```

4. Check that the other languages have not become worse.

If it helps, please open an issue with your language and the change. The numbers are enough; you do not need to send your voice.

#### Improve the search in your own language

The speech model is the same for all languages. What differs is small, and you can change it on an ordinary computer:

| Part | File in `dhammapada/asr/lang/` |
|---|---|
| How a text is turned into sounds | `g2p.py` |
| How the model hears those sounds | `sounds/<language>.json`, a small table made by training |
| How it hears learners (Vietnamese only, so far) | `sounds/<language>_learner.json` |
| The words and lines to search | made from the translations by `lang_search.py build` |

```bash
python3 asr/lang/lang_search.py build ja           # after changing a translation
python3 asr/lang/lang_search.py                    # shows all commands, for training and testing with recordings
```

Recordings by real speakers would help most. The training needs only the text and the recording of a few dozen verses, and the table it makes contains no voice.

To see which sounds were heard, add `?heard` to the address of the page and open the browser console (F12).
