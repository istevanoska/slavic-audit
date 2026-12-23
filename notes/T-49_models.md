# T-49: Open models for the experiment

| Model | Size | License | Supports bg/hr/mk/sl/sr? | Memory (bf16) | Hub link |
|---|---|---|---|---|---|
| Llama 3.1 8B Instruct | 8B | Llama 3.1 Community (gated) | not official (8 langs, no South Slavic) | ~16 GB | meta-llama/Llama-3.1-8B-Instruct |
| Qwen2.5 7B Instruct | 7.6B | Apache 2.0 | not stated (29+ langs, Russian listed) | ~15 GB | Qwen/Qwen2.5-7B-Instruct |
| Gemma 2 9B it | 9B | Gemma license (gated, access granted) | no (English only per card) | ~18 GB | google/gemma-2-9b-it |
| Mistral 7B Instruct v0.3 | 7B | Apache 2.0 | not stated | ~14 GB | mistralai/Mistral-7B-Instruct-v0.3 |
| EuroLLM 9B Instruct | 9.2B | Apache 2.0 (gated, accept conditions) | partly: bg, hr, sl yes; mk, sr no | ~18 GB | utter-project/EuroLLM-9B-Instruct |
| Qwen3 8B | 8B | Apache 2.0 | yes, 119 langs (mk, bs listed; check rest) | ~16 GB | Qwen/Qwen3-8B |
| Ministral 3 8B Instruct | 8B | Apache 2.0 | no (11 languages listed, no South Slavic) | ~16 GB | mistralai/Ministral-3-8B-Instruct-2512-BF16 |
| YugoGPT | 7.2B | Apache 2.0 | bs, hr, sr (base model) | ~15 GB | gordicaleksa/YugoGPT |
| domestic-yak 8B Instruct | 8B | Llama 3.1 license | mk (from Llama 3.1 8B) | ~16 GB | LVSTCK/domestic-yak-8B-instruct |
| MKLLM 7B Instruct | 7B | CC-BY-NC-SA 4.0 (non-commercial) | mk, en (from Mistral 7B) | ~14 GB | trajkovnikola/MKLLM-7B-Instruct |
| BgGPT Gemma-2 9B IT | 9B | Gemma terms | bg, en (from Gemma 2 9B) | ~18 GB | INSAIT-Institute/BgGPT-Gemma-2-9B-IT-v1.0 |
| GaMS3 12B Instruct | 11.8B | Gemma terms | sl, en, sr, hr, bs (from Gemma 3 12B) | ~25 GB | cjvt/GaMS3-12B-Instruct |
| Gemma 3 12B it | 12B | Gemma terms (gated) | check card | ~24 GB | google/gemma-3-12b-it |


## Why these models
- General models: Llama 3.1, Qwen2.5, Qwen3, Gemma 2, Gemma 3, Mistral 7B, Ministral 3, EuroLLM.
- Language-adapted pairs (same base, adapted to one language):
  Llama 3.1 8B -> domestic-yak (mk); Mistral 7B -> MKLLM (mk), YugoGPT (bcs);
  Gemma 2 9B -> BgGPT (bg); Gemma 3 12B -> GaMS3 (sl).
- Memory column is a bf16 estimate; real use needs to be checked on the cluster.
