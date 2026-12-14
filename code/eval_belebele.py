import sys
import torch
from datasets import load_dataset
from transformers import AutoTokenizer, AutoModelForCausalLM

model_name = sys.argv[1]
langs = sys.argv[2].split(",")

tok = AutoTokenizer.from_pretrained(model_name)
model = AutoModelForCausalLM.from_pretrained(model_name, torch_dtype=torch.float16).to("cuda")
letter_ids = [tok.encode(" " + L, add_special_tokens=False)[-1] for L in "ABCD"]

def prompt(row):
    return (f"P: {row['flores_passage']}\nQ: {row['question']}\n"
            f"A: {row['mc_answer1']}\nB: {row['mc_answer2']}\n"
            f"C: {row['mc_answer3']}\nD: {row['mc_answer4']}\nAnswer:")

@torch.no_grad()
def predict(row):
    ids = tok(prompt(row), return_tensors="pt").to("cuda")
    logits = model(**ids).logits[0, -1]
    return int(torch.argmax(logits[letter_ids])) + 1

for lang in langs:
    ds = load_dataset("facebook/belebele", lang, split="test")
    correct = sum(predict(r) == int(r["correct_answer_num"]) for r in ds)
    print(f"{model_name}\t{lang}\t{correct / len(ds):.4f}")

