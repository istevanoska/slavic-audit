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
