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


