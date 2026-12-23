# H4: running the model experiment on the GPU cluster

13 models answer the same multiple-choice questions in Bulgarian, Croatian, Macedonian, Slovenian and Serbian. We then check whether the models rank the same way on human-made and on machine-translated tests.

## What is needed

- One GPU with 32 GB or more for all 13 models. The 7–9B models need about 14–19 GB, the two 12B models about 25 GB. These are estimates from the model sizes; the scripts print the real peak.
- About 240 GB of disk for the model files.
- A Hugging Face account with access to `meta-llama/Llama-3.1-8B-Instruct`, `google/gemma-2-9b-it`, `google/gemma-3-12b-it` and `utter-project/EuroLLM-9B-Instruct`. Accept the terms on each page first.

The models and their exact versions are in `models.tsv`.

## Steps

From the root of the repository, in a new Python environment (3.10 or newer):

```bash
pip install torch            # the build for the cluster's CUDA version
pip install -r gpu/requirements.txt
hf auth login
export HF_HOME=/path/with/240GB

bash gpu/run_h4.sh test      # a few minutes, one small model
bash gpu/run_h4.sh           # everything
```

The full run does three things: it repairs the translated tests, runs the 13 models, and writes the tables. It can be stopped and started again; finished models are skipped. If a model fails, the others still run and the failed numbers are listed at the end.

With several GPUs, run `bash gpu/run_h4.sh data` once, then `bash gpu/run_h4.sh model N` for N = 1 to 13 in parallel, then `bash gpu/run_h4.sh tables`. With Slurm, `run_h4.slurm` does the middle step.

Please also run this check once. It compares our scores with lm-evaluation-harness on Qwen2.5 7B and records the harness version:

```bash
pip install "lm_eval[hf]"
bash gpu/run_h4.sh harness
```

## What to send back

The folder `results/`: `items/` (one file per model and test), `logs/`, and the two CSV tables. Also `data/mt/arc_mt_*.jsonl` and `data/benchmarks/arc_mt.jsonl`, because the first step changes them.

## Why the translations are repaired first

NLLB-200 translates one sentence at a time. In 610 of the 1,172 ARC questions there are two or more sentences, and the first translation often kept only one. In about 300 to 370 questions per language the part that asks the question was lost. `code/mt_fix_sentences.py` translates these questions again, sentence by sentence. The model step refuses to start before this is done.
