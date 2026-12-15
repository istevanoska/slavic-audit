import os, json, torch
from datasets import load_dataset
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM

OUT = "data/mt"
os.makedirs(OUT, exist_ok=True)

name = "facebook/nllb-200-3.3B"
tok = AutoTokenizer.from_pretrained(name, src_lang="eng_Latn")
mt = AutoModelForSeq2SeqLM.from_pretrained(name, torch_dtype=torch.float16).to("cuda")
eng = load_dataset("facebook/belebele", "eng_Latn", split="test")

def translate(texts, tgt, bs=32):
    out = []
    for i in range(0, len(texts), bs):
        enc = tok(texts[i:i+bs], return_tensors="pt", padding=True).to("cuda")
        gen = mt.generate(**enc, forced_bos_token_id=tok.convert_tokens_to_ids(tgt), max_new_tokens=256)
        out += tok.batch_decode(gen, skip_special_tokens=True)
    return out

langs = {"bul_Cyrl": "bg", "hrv_Latn": "hr", "mkd_Cyrl": "mk", "slv_Latn": "sl", "srp_Cyrl": "sr"}
qs = [r["question"] for r in eng]
flat = [r[f"mc_answer{k}"] for r in eng for k in range(1, 5)]

for tgt, code in langs.items():
    q_mt = translate(qs, tgt)
    a_mt = translate(flat, tgt)
    with open(f"{OUT}/belebele_mt_qa_{tgt}.jsonl", "w", encoding="utf-8") as f:
        for i, r in enumerate(eng):
            f.write(json.dumps({"lang": code, "source": "belebele_mt", "idx": i,
                                "question": q_mt[i], "choices": a_mt[4*i:4*i+4],
                                "answer": int(r["correct_answer_num"]) - 1,
                                "question_en": r["question"]}, ensure_ascii=False) + "\n")
    print(code, "done")
