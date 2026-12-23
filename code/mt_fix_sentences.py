"""Re-translate the texts that hold more than one sentence (T-50, T-53).

NLLB-200 is trained on single sentences. Given two or more, it often translates
only one of them, so many ARC questions lost the sentence that asks the question.
This script splits every such text into sentences, translates each one, and joins them.
Texts with one sentence keep the translation they already have.

  python code/mt_fix_sentences.py --count      # count the affected texts, no GPU needed
  python code/mt_fix_sentences.py              # translate (one GPU, about 8 GB)

Same settings as code/mt_arc.py: NLLB-200 3.3B, fp16, greedy, batch 32.
Every changed row gets "resplit": true, so a second run skips what is done.
"""
import argparse, json, os, re

LANGS = {"bul_Cyrl": "bg", "hrv_Latn": "hr", "mkd_Cyrl": "mk", "slv_Latn": "sl", "srp_Cyrl": "sr"}
ABBR = re.compile(r"(?:\b(?:Mr|Mrs|Ms|Dr|St|Prof|Jr|Sr|vs|etc|e\.g|i\.e|approx|Fig|No)|\b[A-Z])\.$")


def split_sentences(text):
    parts, start = [], 0
    for m in re.finditer(r"[.!?][\"'”’)]*(\s+)(?=[\"'“‘(]?[A-Z0-9])|\s*\n+\s*", text):
        end = m.start(1) if m.group(1) else m.start()
        piece = text[start:end].strip()
        if m.group(1) and ABBR.search(piece):
            continue
        if piece:
            parts.append(piece)
        start = m.end()
    if text[start:].strip():
        parts.append(text[start:].strip())
    return parts


def read(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def write(path, rows):
    with open(path + ".part", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(path + ".part", path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", action="store_true")
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--model", default="facebook/nllb-200-3.3B", help="change only for a test")
    ap.add_argument("--cpu", action="store_true", help="only for a test")
    args = ap.parse_args()

    jobs = {}
    for bench in ("arc_mt", "belebele_mt_qa"):
        for tgt in LANGS:
            path = f"data/mt/{bench}_{tgt}.jsonl"
            rows = read(path)
            todo = [i for i, r in enumerate(rows)
                    if not r.get("resplit") and len(split_sentences(r["question_en"])) > 1]
            jobs[path] = (tgt, rows, todo)
            print(f"{path}: {len(todo)} of {len(rows)} questions to re-translate")
    if args.count:
        return

    if any(todo for _, _, todo in jobs.values()):
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
        tok = AutoTokenizer.from_pretrained(args.model, src_lang="eng_Latn")
        device, dtype = ("cpu", torch.float32) if args.cpu else ("cuda", torch.float16)
        mt = AutoModelForSeq2SeqLM.from_pretrained(args.model, dtype=dtype).to(device).eval()

        @torch.no_grad()
        def translate(texts, tgt):
            order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
            out = [None] * len(texts)
            for s in range(0, len(order), args.batch):
                ids = order[s:s + args.batch]
                enc = tok([texts[i] for i in ids], return_tensors="pt", padding=True).to(device)
                gen = mt.generate(**enc, forced_bos_token_id=tok.convert_tokens_to_ids(tgt),
                                  max_new_tokens=256, num_beams=1, do_sample=False)
                for i, t in zip(ids, tok.batch_decode(gen, skip_special_tokens=True)):
                    out[i] = t.strip()
            return out

        for path, (tgt, rows, todo) in jobs.items():
            if not todo:
                continue
            pieces = [split_sentences(rows[i]["question_en"]) for i in todo]
            flat = translate([p for ps in pieces for p in ps], tgt)
            pos = 0
            for i, ps in zip(todo, pieces):
                new = flat[pos:pos + len(ps)]
                pos += len(ps)
                assert all(new), f"empty translation in {path}, row {i}"
                rows[i]["question"] = " ".join(new)
                rows[i]["resplit"] = True
            write(path, rows)
            print("wrote", path)

    # joined ARC file used by the evaluation
    arc = [r for tgt in LANGS for r in read(f"data/mt/arc_mt_{tgt}.jsonl")]
    write("data/benchmarks/arc_mt.jsonl", arc)
    lost = sum("?" in r["question_en"] and "?" not in r["question"] for r in arc)
    print(f"arc_mt.jsonl: {len(arc)} items; English has a question mark but the translation does not: {lost}")


if __name__ == "__main__":
    main()
