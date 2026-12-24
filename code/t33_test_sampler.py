"""T-33: test the sampler on ten repositories that differ in file format and size.

Run: python code/t33_test_sampler.py
How the ten are drawn: notes/T-33.md
"""
import csv, glob, gzip, json, os, random, re, subprocess, sys, time

from t22_stream_trial import strings

SEED = 20261224
TIMEOUT = 900
OUT, NOTE = "results/T-33/sampler_test.csv", "notes/T-33.md"
SMALL, MIDDLE = ["n<1K", "1K<n<10K"], ["10K<n<100K", "100K<n<1M"]
LARGE = ["1M<n<10M", "10M<n<100M", "100M<n<1B", "1B<n<10B"]
GROUPS = [("parquet", SMALL), ("parquet", MIDDLE), ("parquet", LARGE), ("json", SMALL), ("json", LARGE),
          ("csv", SMALL), ("csv", LARGE), ("text", LARGE), ("arrow", MIDDLE + LARGE), ("no tag", MIDDLE + LARGE)]
NAMES = {"bg": "bg|bul", "bs": "bs|bos", "cnr": "cnr", "hr": "hr|hrv", "mk": "mk|mkd", "sh": "sh|hbs", "sl": "sl|slv", "sr": "sr|srp"}


def tags(record, prefix):
    return [t.removeprefix(prefix) for t in record["tags"] if t.startswith(prefix)]


def pick_subset(record, language, rng):
    """A random subset, one that names the language if there is any."""
    names = []
    for key in ("configs", "dataset_info"):
        entries = record["cardData"].get(key) or []
        entries = entries if isinstance(entries, list) else [entries]
        names = names or sorted({e["config_name"] for e in entries if e.get("config_name")})
    named = [n for n in names if re.search(rf"(?<![a-z])({NAMES[language]})(?![a-z])", n.lower())]
    return rng.choice(named or names) if len(names) > 1 else ""


def draw():
    with open("data/full_list/full_list.csv", encoding="utf-8") as f:
        languages = {}
        for r in csv.DictReader(f):
            if r["host"] == "huggingface" and r["gated"] == "false":
                languages.setdefault(r["repo_id"], []).append((r["language"], r["revision"]))
    records = {}
    for path in sorted(glob.glob("data/harvest/raw/*.jsonl.gz")):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            records.update((r["id"], r) for r in map(json.loads, f) if r["id"] in languages)
    rng, items = random.Random(SEED), []
    for file_format, sizes in GROUPS:
        pool = [i for i, r in sorted(records.items()) if tags(r, "size_categories:")[:1] and tags(r, "size_categories:")[0] in sizes
                and (tags(r, "format:") or ["no tag"])[0] == file_format]
        repo = rng.choice(pool)
        language, revision = rng.choice(sorted(languages[repo]))
        items.append({"repo_id": repo, "revision": revision, "subset": pick_subset(records[repo], language, rng), "language": language,
                      "format": file_format, "size": tags(records[repo], "size_categories:")[0]})
    return items


def run(item):
    command = [sys.executable, "code/sample_rows.py", item["repo_id"], "--revision", item["revision"]]
    if item["subset"]:
        command += ["--subset", item["subset"]]
    start = time.time()
    try:
        p = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT)
        rows = [json.loads(line)["row"] for line in p.stdout.splitlines()]
        errors = re.findall(r"^[\w.]+(?:Error|Exception)\b.*", p.stderr, re.M)
        cause = "" if p.returncode == 0 else (errors or [f"exit {p.returncode}"])[-1][:300]
    except subprocess.TimeoutExpired:
        rows, cause = [], f"timeout after {TIMEOUT} s"
    with_text = sum(bool(strings(r)) for r in rows)
    return {**item, "rows": len(rows), "rows_with_text": with_text, "columns": ";".join(dict.fromkeys(c for r in rows for c in r)),
            "seconds": round(time.time() - start), "cause": cause or ("" if with_text else "no text in the rows")}


def main():
    results = []
    for item in draw():
        print(item["repo_id"], item["subset"], end=" ", flush=True)
        results.append(run(item))
        print("->", results[-1]["rows_with_text"], "rows", results[-1]["cause"], flush=True)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(results[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(results)
    columns = ["repo_id", "subset", "format", "size", "rows_with_text", "seconds", "cause"]
    table = ["| Repository | Subset | Format | Rows in the dataset | Rows with text | Seconds | Cause of failure |", "|---" * len(columns) + "|"]
    table += ["| " + " | ".join(str(r[c]).replace("|", "/") for c in columns) + " |" for r in results]
    with open(NOTE, encoding="utf-8") as f:
        note = f.read().split("## Result")[0]
    with open(NOTE, "w", encoding="utf-8") as f:
        f.write(note + "## Result\n\n" + "\n".join(table) + "\n")
    print("\n".join(table))


if __name__ == "__main__":
    main()
