"""Zero-shot multiple-choice evaluation (T-52 to T-55).

  python code/eval_mc.py MODEL FILE [FILE ...] [--revision SHA] [--dtype bfloat16] [--limit N]

The model gets the passage (if any), the question and the options, then "Answer:".
The prediction is the option letter with the highest probability as the next token.
Prompts run one at a time, so padding cannot change a score.
One result file per model and benchmark goes to results/items/. A finished file is
skipped on a second run, so an interrupted job can simply be started again.
"""
import argparse, json, os, time
from collections import defaultdict

import torch
from transformers import AutoTokenizer

LETTERS = "ABCDE"


def build_prompt(x):
    lines = [f"P: {x['passage']}"] if x.get("passage") else []
    lines += [f"Q: {x['question']}"]
    lines += [f"{LETTERS[i]}: {c}" for i, c in enumerate(x["choices"])]
    return "\n".join(lines) + "\nAnswer:"


def option_ids(tok):
    """Token id of " A", " B", ... exactly as it follows "Answer:"."""
    base = tok.encode("Answer:", add_special_tokens=False)
    ids = []
    for letter in LETTERS:
        full = tok.encode("Answer: " + letter, add_special_tokens=False)
        if full[:len(base)] != base or len(full) != len(base) + 1:
            raise SystemExit(f"'{letter}' is not one token after 'Answer:' for this tokenizer: {full}")
        ids.append(full[-1])
    if len(set(ids)) != len(LETTERS):
        raise SystemExit("option letters share a token")
    return ids


def load_model(name, revision, dtype, device):
    from transformers import AutoConfig, AutoModelForCausalLM, AutoModelForImageTextToText
    config = AutoConfig.from_pretrained(name, revision=revision)
    # Ministral 3 and Gemma 3 12B are published with an image encoder; they are used here with text only.
    multimodal = any("ConditionalGeneration" in a for a in (config.architectures or []))
    cls = AutoModelForImageTextToText if multimodal else AutoModelForCausalLM
    return cls.from_pretrained(name, revision=revision, dtype=dtype).to(device).eval()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("model")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--revision")
    ap.add_argument("--dtype", default="bfloat16", choices=["bfloat16", "float16", "float32"],
                    help="keep bfloat16: Gemma models can overflow in float16")
    ap.add_argument("--limit", type=int, help="first N items of each language, for a quick test")
    ap.add_argument("--out", default="results/items")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    safe = args.model.replace("/", "__")
    jobs = []
    for path in args.files:
        bench = os.path.basename(path).replace(".jsonl", "")
        out_path = f"{args.out}/{safe}__{bench}.jsonl"
        if os.path.exists(out_path):
            print("already done:", out_path)
        else:
            jobs.append((path, out_path))
    if not jobs:
        return

    device = "cuda" if torch.cuda.is_available() else "cpu"
    # Ministral 3 ships a faulty split pattern; transformers asks for this flag to correct it.
    fix = {"fix_mistral_regex": True} if "Ministral-3" in args.model else {}
    tok = AutoTokenizer.from_pretrained(args.model, revision=args.revision, **fix)
    letter_ids = option_ids(tok)
    model = load_model(args.model, args.revision, getattr(torch, args.dtype), device)

    @torch.no_grad()
    def predict(x):
        ids = tok(build_prompt(x), return_tensors="pt")["input_ids"].to(device)
        logits = model(input_ids=ids).logits[0, -1]
        if not torch.isfinite(logits).all():
            raise SystemExit("the model returned NaN or infinite values; use --dtype bfloat16")
        return int(torch.argmax(logits[letter_ids[:len(x["choices"])]]))

    for path, out_path in jobs:
        items = [json.loads(l) for l in open(path, encoding="utf-8")]
        score, seen, start = defaultdict(lambda: [0, 0]), defaultdict(int), time.time()
        with open(out_path + ".part", "w", encoding="utf-8") as f:
            for i, x in enumerate(items):
                key = (x["source"], x["lang"])
                seen[key] += 1
                if args.limit and seen[key] > args.limit:
                    continue
                pred = predict(x)
                ok = int(pred == x["answer"])
                f.write(json.dumps({"model": args.model, "source": x["source"], "lang": x["lang"],
                                    "item": i, "id": x.get("id", str(i)), "pred": pred, "correct": ok}) + "\n")
                score[key][0] += ok
                score[key][1] += 1
        os.replace(out_path + ".part", out_path)
        for (source, lang), (c, n) in sorted(score.items()):
            print(f"{args.model}\t{source}\t{lang}\t{n}\t{c / n:.4f}")
        print(f"saved {out_path} ({time.time() - start:.0f} s)", flush=True)
    if device == "cuda":
        print(f"PEAK_GPU_GB\t{args.model}\t{torch.cuda.max_memory_allocated() / 1e9:.1f}")


if __name__ == "__main__":
    main()
