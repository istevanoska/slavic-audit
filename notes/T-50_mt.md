# T-50: Machine translation of Belebele

## Decision
MT system: NLLB-200 3.3B (facebook/nllb-200-3.3B), license CC-BY-NC 4.0.

## Reasons
1. It is a translation model, not one of the 13 LLMs we evaluate, so no model gets an advantage on its own translations.
2. It uses the same FLORES-200 language codes as Belebele.
3. Its Serbian output is Cyrillic, like Belebele's Serbian.
4. It runs on one GPU.

## Languages
From eng_Latn to: bul_Cyrl, hrv_Latn, mkd_Cyrl, slv_Latn, srp_Cyrl.

## Open question that needs to be thought about
Each Belebele item = passage + question + 4 answers.
A) Translate only the question and answers; keep the human passage.
B) Translate the passage too.

B gives a fully machine-translated item, but the passages come from FLORES,
which NLLB was evaluated on, so its passage translations may be too good.

## Test: 5 questions, English -> Macedonian (14 Dec 2026, Colab T4)
Method: each question and each answer translated separately with NLLB-200 3.3B.

Errors found:
- Place name translated: "Bordentown" -> "Граничниот град" (answer no longer matches the passage).
- Meaning changed: "So the image fills the screen" -> "Значи сликата..." (purpose lost).
- Wrong word: "bellows" -> "мет" (should be "мевот"); "keys" -> "клучевите" (should be "дирките").
- "passage" -> "стих" (verse) in every question.
- Short answers lose context: "More speed" -> "Побрзај!".

Conclusion: errors are normal MT errors, which is what H4 measures. We keep them and do not fix them.
Same method for all five languages.

## Test: 5 questions, English -> Serbian (srp_Cyrl)
Output is Cyrillic (confirmed). Only "DVD" stays Latin.
Errors found:
- Russian letter in output: "ударяте" (я is not Serbian).
- Mixed ijekavian/ekavian forms: "Умјењите" next to "Према".
- Answer-changing: "Partially cut subtitles" -> "Деоносни превод"; "Cut borders" -> "Ограничења".
- Same as Macedonian: "Bordentown" -> "Гранични град", "So..." -> "Дакле...".


## Full translation: questions + answers (15 Dec 2026, Colab T4)
Script: code/mt_belebele_qa.py -> data/mt/belebele_mt_qa_<lang>.jsonl (5 files, 900 items each).
NLLB-200 3.3B, fp16, greedy, batch 32; question and each answer translated separately.
Checks: 0 empty translations; hr and sl have no Cyrillic; Latin words in bg/mk/sr: 99/73/27 of 4,500 texts (names, abbreviations).
Passages: see the test file below.


## Test file (option A: human passage + MT question and answers)
Script: code/prepare_belebele_mt.py -> data/benchmarks/belebele_mt.jsonl (900 per language; not in git, rebuild with the script).
Belebele rows are not in the same order in every language, so items are matched by (link, question_number), not by position.
The correct answer was checked to be the same in the English and target-language version of every item.
