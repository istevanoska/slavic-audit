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
