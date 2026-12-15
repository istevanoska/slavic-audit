import sys, json, torch
from collections import defaultdict
from transformers import AutoTokenizer, AutoModelForCausalLM

model_name, data_file = sys.argv[1], sys.argv[2]
device = "cuda" if torch.cuda.is_available() else "cpu"
dtype = torch.float16 if device == "cuda" else torch.float32

items = [json.loads(l) for l in open(data_file, encoding="utf-8")]
tok = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForCausalLM.from_pretrained(model_name, torch_dtype=dtype).to(device)

LETTERS = "ABCDE"
letter_ids = [tok.encode(" " + L, add_special_tokens=False)[-1] for L in LETTERS]

def prompt(x):
    lines = [f"Q: {x['question']}"]
    lines += [f"{LETTERS[i]}: {c}" for i, c in enumerate(x["choices"])]
    return "\n".join(lines) + "\nAnswer:"

@torch.no_grad()
def predict(x):
    ids = tok(prompt(x), return_tensors="pt").to(device)
    logits = model(**ids).logits[0, -1]
    return int(torch.argmax(logits[letter_ids[:len(x["choices"])]]))

score = defaultdict(lambda: [0, 0])
for x in items:
    key = (x["source"], x["lang"])
    score[key][0] += predict(x) == x["answer"]
    score[key][1] += 1

for (source, lang), (c, n) in sorted(score.items()):
    print(f"{model_name}\t{source}\t{lang}\t{n}\t{c / n:.4f}")

