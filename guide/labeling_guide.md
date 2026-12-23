# Labeling guide

Version 0.1 (draft), 23 December 2026. Tasks T-18 and T-19. The label values are fixed in `schema/label_schema.yaml`. This guide explains how to choose them.

## What you label

One item is one dataset, one subset and one language, for example `mhardalov/exams|multilingual|mk`. For each item you answer four questions and write down why.

Two rules hold for every label:

1. **Label what is true, and separately what the card says.** The label (`text_origin`) is your best supported answer. The card column (`text_origin_card`) is only what the Hub card states. If the card says nothing, write `undisclosed`. An `undisclosed` card is a finding, not a mistake.
2. **No evidence means `unknown`.** Do not guess from the name, the uploader or the style of the text. The output of a detection tool is not evidence.

## Steps for one item

1. Start a timer. Open the repository at the commit in the `revision` column.
2. Read the whole card. Fill the four `_card` columns.
3. Open the data and read 20 rows in the language of the item. Take rows from different places, not only the first ones. Note the script.
4. If the card does not settle a label, follow its links: paper, website, source dataset. Stop after about 10 minutes of searching.
5. Fill the labels, the evidence and the notes. Write the minutes. Do not discuss the item with others before both of you have finished.

## Label 1: text origin

*Who wrote the text in the first place?*

| Value | Use it when |
|---|---|
| `human` | People wrote or spoke it: news, books, web pages, exams, transcripts. |
| `generated` | A language model or a template wrote it. |
| `mixed` | Both kinds are present, in different rows or in different columns. |
| `unknown` | There is no evidence. |

- Translation does not change this label. A human news article translated by a machine is still `human`; the translation goes in label 2.
- Web crawls are `human`. They may contain some generated pages, but write `mixed` only if the card or the rows show it.
- Speech and image datasets: label the text part (transcript, caption). OCR and automatic transcripts of human speech are `human`.

## Label 2: translation status

*Is the text in this language a translation?*

| Value | Use it when |
|---|---|
| `original` | It was written in this language. |
| `human_translated` | People translated it. This includes subtitles, EU documents and professionally translated tests. |
| `machine_translated` | A system translated it, even if people corrected it afterwards. Mention the correction in the note. |
| `mixed` | Some rows or columns are translated and others are not, or both kinds of translation are present. |
| `unknown` | There is no evidence. |

- Judge only the language of the item. English rows next to it do not count.
- Parallel corpora: if nothing says which side is the original, use `unknown`.
- Text that a model wrote directly in the language is `original` here and `generated` in label 1.
- Signs of machine translation in the rows (English word order, untranslated words, wrong gender) count as evidence `data` only if you can quote at least three rows.

## Label 3: annotation origin

*Who made the labels, answers or scores that come with the text?*

| Value | Use it when |
|---|---|
| `human` | People made them. This includes answer keys of exams and star ratings by users. |
| `automatic` | A model, a rule or a script made them. |
| `absent` | There are no annotations, only text. |
| `mixed` | Both kinds are present, or a model made them and people corrected them. |
| `unknown` | There are annotations, but nothing says who made them. |

- Metadata such as date, URL or row number is not an annotation. A dataset with only such columns is `absent`.
- Responses in instruction data are text, not annotation. Label them under label 1.
- Labels that were made for the English version and copied to a translation keep their origin. Say so in the note.

## Label 4: source family

*Which known source does the text come from?*

Write one id from the source family table (T-26), for example Wikipedia, Common Crawl or OpenSubtitles. Until that table is ready, write a short name in lower case. If there are several sources, write the one that gives most of the rows and list the others in the note. If you cannot tell, write `unknown`.

A copy, a filtered version or a translation belongs to the family of its source.

## The evidence note

Every label has three more cells: `_evidence`, `_card` and `_note`.

| `_evidence` | Meaning | What the note must contain |
|---|---|---|
| `card` | The Hub card states it. | A short quote from the card, with the section. |
| `external` | A paper, a website or the card of the source dataset states it. | A short quote, the link and the page or section. |
| `data` | You can see it in the rows. | The row numbers and what you saw. |
| `none` | You found nothing. The label must be `unknown`. | Where you looked. |

If two sources disagree, trust the data first, then the paper, then the card, and write the disagreement in the note.

**Template for the note:** `"<quote or what you saw>" (<where: section, page, link or rows>). <one sentence if the case is not obvious>`

## Example 1: `mhardalov/exams`, subset `multilingual`, Macedonian

| | Label | Evidence | Card says | Note |
|---|---|---|---|---|
| Text origin | `human` | `external` | `undisclosed` | "collected ... from official state exams prepared by the ministries of education" (arXiv 2011.03080, p. 3, §3.1). The card says only "high school examinations". |
| Translation status | `original` | `external` | `undisclosed` | "written by experts, rather than translated or crowdsourced" (same paper, p. 2). |
| Annotation origin | `human` | `external` | `undisclosed` | The answer key is part of the official exams (same paper, p. 3, §3.1). The card describes `answerKey` but not who made it. |
| Source family | `school_exams` | `card` | `school_exams` | "from high school examinations" (Dataset Summary). |

*Why it is useful:* the card leaves out three of the four facts, and the paper answers them. The paper also says some exams exist in several languages, so a few questions may be official translations.

## Example 2: `MBZUAI/Bactrian-X`, subset `mk`, Macedonian

| | Label | Evidence | Card says | Note |
|---|---|---|---|---|
| Text origin | `mixed` | `card` | `mixed` | Responses: "fed to ChatGPT (`gpt-3.5-turbo`) to obtain its natural responses". Instructions: "alpaca-52k + dolly-15k" (Dataset Summary). Alpaca instructions were generated by a model, Dolly instructions were written by people. |
| Translation status | `mixed` | `card` | `mixed` | "translating 67K English instructions ... using Google Translate API" (Dataset Summary). The instructions are machine-translated; the responses were generated directly in Macedonian. |
| Annotation origin | `absent` | `card` | `absent` | The fields are `instruction`, `input`, `output` and `id` (Data Fields). Responses are text, not annotation. |
| Source family | `alpaca` | `card` | `alpaca` | 52K of the 67K instructions come from Alpaca, 15K from Dolly (Dataset Summary). |

*Why it is useful:* two columns have different histories. In that case the label is `mixed`, and the note says which column is which.

The same two examples are in `guide/examples.csv`, in the format of the label files. The minutes there are placeholders.

## File to hand in

For the trial (T-21), the 20 items are in `data/trial/trial_items.csv`. Copy `data/trial/labels_START.csv` to `data/trial/labels_<your name>.csv`; the item columns are already filled in. Do not push your file, or open another student's file, before all four are finished. If you have no access to a gated repository, label from the card and the links and say so in the note.

Check the file before you push:

```bash
/data/slavic-audit/env/venv/bin/python code/validate.py data/trial/labels_<your name>.csv labels
```
