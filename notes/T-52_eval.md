# T-52: Evaluation code

Code: code/eval_belebele.py. Zero-shot, log-likelihood of " A"/" B"/" C"/" D" after "Answer:",
same prompt format as the Belebele task in lm-evaluation-harness.

## Check (14 Dec 2026, Colab T4, Qwen/Qwen2.5-0.5B-Instruct, fp16)
| Language | Our code | lm-evaluation-harness |
|---|---|---|
| eng_Latn | 50.1 | 50.0 (±1.7) |
| mkd_Cyrl | 30.1 | 30.0 (±1.5) |

Our code matches the standard implementation.
Still to do: the same format for EXAMS, INCLUDE, MMLU/ARC, Global PIQA (T-53).

## Update, 23 December 2026: changes for the cluster runs

- `eval_mc.py` and `eval_belebele.py` give the same result: all 5,400 Belebele prompts are identical, and the predictions agree on 45 of 45 questions (English, Macedonian, Serbian; Qwen2.5-0.5B on CPU).
- `eval_mc.py` now uses bfloat16, the format all 13 models are published in. Gemma models can overflow in float16.
- It loads Ministral 3 and Gemma 3, runs several test files with one model load, and skips finished files.
- The Belebele items have an id, so `rank_correlation.py` can compare the human and the machine version question by question. It also reports the 8 general models alone.
- The 13 models with exact versions are in `gpu/models.tsv`. How to run everything: `gpu/README.md`.
