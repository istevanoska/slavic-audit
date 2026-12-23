#!/bin/bash
# H4 model experiment. Run from the root of the repository: bash gpu/run_h4.sh [STEP]
#   test     2 items per language with one small model, a few minutes
#   data     fix the ARC and Belebele translations (needs a GPU) and build the test files
#   models   run the 13 models one after another
#   model N  run only model number N (1 to 13), for running several GPUs in parallel
#   harness  compare our scores with lm-evaluation-harness on Qwen2.5 7B
#   tables   score table and rank correlations
# Without a step: data, models, tables. Everything can be started again; finished parts are skipped.
set -uo pipefail
cd "$(dirname "$0")/.."
B=data/benchmarks
FILES="$B/belebele_human.jsonl $B/belebele_mt.jsonl $B/native.jsonl $B/arc_mt.jsonl"
mkdir -p results/logs

data() {
  python code/mt_fix_sentences.py && python code/prepare_belebele.py && python code/prepare_belebele_mt.py
}

check_data() {
  for f in $FILES; do [ -s "$f" ] || { echo "missing $f; run: bash gpu/run_h4.sh data"; exit 1; }; done
  if python code/mt_fix_sentences.py --count | grep -vq ': 0 of'; then
    echo "the translations are not fixed yet; run: bash gpu/run_h4.sh data"; exit 1
  fi
}

one() {
  local model rev
  read -r model rev < <(awk -F'\t' -v n="$1" 'NR==n+1 {print $1, $2}' gpu/models.tsv)
  [ -n "${model:-}" ] || { echo "no model number $1"; return 1; }
  echo "== $1 $model $(date '+%F %T')"
  python code/eval_mc.py "$model" $FILES --revision "$rev" 2>&1 | tee "results/logs/${model//\//__}.log"
}

models() {
  local failed="" n
  n=$(($(wc -l < gpu/models.tsv) - 1))
  for i in $(seq "$n"); do one "$i" || failed="$failed $i"; done
  [ -z "$failed" ] || { echo "FAILED models:$failed (see results/logs)"; return 1; }
}

case "${1:-all}" in
  test)    python code/eval_mc.py Qwen/Qwen2.5-0.5B-Instruct $B/native.jsonl $B/arc_mt.jsonl --limit 2 --out results/test_items ;;
  data)    data ;;
  models)  check_data; models ;;
  model)   check_data; one "${2:?give a model number}" ;;
  harness) python -c "import importlib.metadata as m; print('lm_eval', m.version('lm_eval'))" | tee results/logs/harness.log
           lm_eval --model hf --model_args pretrained=Qwen/Qwen2.5-7B-Instruct,revision=a09a35458c702b33eeacc393d103063234e8bc28,dtype=bfloat16 \
             --tasks belebele_eng_Latn,belebele_mkd_Cyrl --num_fewshot 0 --batch_size 1 2>&1 | tee -a results/logs/harness.log ;;
  tables)  python code/rank_correlation.py ;;
  all)     data && check_data && { models; python code/rank_correlation.py; } ;;
  *)       echo "unknown step: $1"; exit 1 ;;
esac
