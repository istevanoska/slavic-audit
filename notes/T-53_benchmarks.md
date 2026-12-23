# T-53: Benchmarks in one format

Format (one JSON per line): lang, source, question, choices (list), answer (index from 0).
Script: code/prepare_native.py -> data/benchmarks/native.jsonl

## Native benchmarks (test splits, 15 Dec 2026)
| Benchmark | Hub | bg | hr | mk | sl | sr | Options |
|---|---|---|---|---|---|---|---|
| EXAMS | mhardalov/exams (multilingual) | 1472 | 1541 | 1032 | - | 843 | 3-5 |
| INCLUDE | CohereLabs/include-base-44 | 550 | 550 | 551 | - | 550 | 4 |
| Global PIQA | mrlbenchmarks/global-piqa-nonparallel | 100 | 100 | 100 | 100 | 100 | 2 |

Notes:
- EXAMS: 1 Serbian item skipped (answer key "@", no valid answer). 418 items have 3 options, 24 have 5, so chance is not always 25%.
- Serbian is Cyrillic in all three (same as Belebele). Global PIQA: srp_cyrl used; srp_latn and dialect configs left out.
- INCLUDE "Serbian" has some Croatian/Bosnian words (e.g. "овисе").
- Global PIQA: llm_used = 0 for all 500 items.
- Slovenian has no native exam set, only Global PIQA (as in the plan).


## Check: all native benchmarks load through code/eval_mc.py (Qwen2.5-0.5B-Instruct, 15 Dec 2026)
EXAMS bg 26.0, hr 29.1, mk 30.4, sr 26.2 | INCLUDE bg 26.7, hr 28.2, mk 29.2, sr 25.5 |
Global PIQA bg 45.0, hr 45.0, mk 52.0, sl 48.0, sr 54.0 (near chance for a 0.5B model, as expected).
Total items: 7,589.


## Belebele in the common format
Script: code/prepare_belebele.py -> data/benchmarks/belebele_human.jsonl (en, bg, hr, mk, sl, sr; 900 each; not in git, rebuild with the script).
Has a "passage" field; code/eval_mc.py puts it first as "P: ...".
Check: eval_mc builds the same prompt as the T-52 code for all 1800 en+mk items, so the scores match the lm-evaluation-harness check.


## Machine-translated ARC-Challenge (22 Dec 2026, Colab T4)
Source: allenai/ai2_arc, ARC-Challenge, test split (1,172 items), translated from English.
Script: code/mt_arc.py -> data/mt/arc_mt_<lang>.jsonl, joined into data/benchmarks/arc_mt.jsonl (5,860 items).
NLLB-200 3.3B, fp16, greedy, batch 32; question and each option translated separately, same as Belebele.
Why our own translation: one translator for all five languages keeps the comparison fair, and Serbian comes out in Cyrillic like the other tests.
Checks: 1,172 items per language, 0 empty translations, no Cyrillic in hr and sl.

## Update, 23 December 2026: ARC questions with several sentences

NLLB-200 often translated only one sentence of a question. 610 of the 1,172 ARC questions have more than one sentence, and in about 300 to 370 per language the part that asks the question was lost. `code/mt_fix_sentences.py` translates these questions again, sentence by sentence. It needs a GPU and is the first step of `gpu/run_h4.sh`. Do not use the current `arc_mt.jsonl` for results before that.


Done on 23 December 2026 (Colab T4): `code/mt_fix_sentences.py` re-translated the 610 questions in each language. `arc_mt.jsonl` now holds the fixed version and can be used. 4 of 5,860 translations still lack a question mark that the English has. No Belebele question has more than one sentence, so the Belebele translations and the T-51 check did not change.
