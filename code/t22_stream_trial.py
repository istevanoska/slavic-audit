"""T-22: stream a text sample from the 20 trial repositories and record every failure.

Run: python code/t22_stream_trial.py     (items that are already ok are skipped)
Method, output files and causes: notes/T-22.md
"""
import csv, datetime, json, os, re, subprocess, sys, tempfile, time

SEED = 20261224
ROWS = 20          # per split
BUFFER = 200
TIMEOUT = 900      # seconds per item
ITEMS, OUT, NOTE = "data/trial/trial_items.csv", "results/T-22/status.csv", "notes/T-22.md"
SAMPLES = os.path.expanduser("~/t22_samples")
FIELDS = ["item_id", "repo_id", "revision", "subset", "language", "gated", "status", "cause", "splits", "rows",
          "text_columns", "seconds", "run_date", "error"]
CAUSES = [         # the first match wins
    ("gated_not_logged_in", r"gated dataset.*must be authenticated"),
    ("gated_no_access", r"gated dataset|GatedRepoError"),
    ("rate_limited", r"\b429\b|Too Many Requests"),
    ("revision_not_found", r"Revision .* doesn't exist"),
    ("loading_script", r"Dataset scripts are no longer supported"),
    ("network", r"Couldn't reach|Connect(ion)?Error|Timeout|ReadError|RemoteProtocolError|\b50[234]\b"),
    ("repo_not_found", r"doesn't exist on the Hub"),
    ("subset_not_found", r"BuilderConfig .* not found|Config name is missing"),
    ("schema_mismatch", r"CastError|Couldn't cast"),
    ("no_data_files", r"DataFilesNotFound|No (\(supported\) )?data files|EmptyDatasetError"),
    ("bad_file", r"ArrowInvalid|JSONDecodeError|UnicodeDecodeError|ParserError|BadZipFile"),
    ("pdf_files", r"pdfplumber"),
    ("unsupported_archive", r"WebDataset format"),
]


def explain(e):
    """(cause, message) from an error and the errors behind it."""
    parts = []
    while e is not None:
        parts.append(f"{type(e).__name__}: {e}")
        e = e.__cause__ or e.__context__
    text = " ".join(" | ".join(parts).split())
    cause = next((name for name, pattern in CAUSES if re.search(pattern, text, re.I)), "other")
    return cause, re.sub(r"(https?://[^\s?]+)\?\S+", r"\1", text)[:600]     # no signed links in the public table


def strings(value):
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, dict):
        value = value.values()
    elif not isinstance(value, (list, tuple)):
        return []
    return [s for v in value for s in strings(v)]


def read_split(ds):
    if ds.features:                        # unknown for some CSV and JSON files
        ds = ds.select_columns([c for c, f in ds.features.items() if type(f).__name__ not in ("Audio", "Image", "Video")])
        ds = ds.decode(False)
    rows = [{c: " ".join(strings(v))[:2000] for c, v in row.items()}
            for row in ds.shuffle(seed=SEED, buffer_size=BUFFER).take(ROWS)]
    return [{c: t for c, t in r.items() if t} for r in rows if any(r.values())]


def read_item(item):
    from datasets import load_dataset
    subset = None if item["subset"] == "default" else item["subset"]
    res = {"status": "failed", "cause": "", "splits": [], "rows": 0, "text_columns": [], "error": "", "samples": []}
    try:
        dataset = load_dataset(item["repo_id"], subset, revision=item["revision"], streaming=True)
    except Exception as e:
        res["cause"], res["error"] = explain(e)
        return res
    for split in dataset:
        try:
            rows = read_split(dataset[split])
            cause, error = ("", "") if rows else ("no_text", "")
        except Exception as e:
            rows, (cause, error) = [], explain(e)
        res["splits"].append(f"{split}:{cause or 'ok'}")
        res["cause"], res["error"] = res["cause"] or cause, res["error"] or error
        res["rows"] += len(rows)
        res["text_columns"] = list(dict.fromkeys(res["text_columns"] + [c for r in rows for c in r]))
        res["samples"] += [{"split": split, **r} for r in rows]
    if res["rows"]:
        res["status"] = "partial" if res["cause"] else "ok"
    return res


def run_item(item):
    """read_item in its own process, so that a hang or a crash costs one item and not the run."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "result.json")
        try:
            p = subprocess.run([sys.executable, __file__, json.dumps(item), path], timeout=TIMEOUT, capture_output=True, text=True)
        except subprocess.TimeoutExpired:
            return {"status": "failed", "cause": "timeout"}
        if not os.path.exists(path):
            return {"status": "failed", "cause": "crash", "error": " ".join(p.stderr.split())[-600:]}
        with open(path, encoding="utf-8") as f:
            return json.load(f)


def main():
    with open(ITEMS, encoding="utf-8") as f:
        items = list(csv.DictReader(f))
    done = {}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            done = {r["item_id"]: r for r in csv.DictReader(f)}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    os.makedirs(SAMPLES, exist_ok=True)
    for n, item in enumerate(items, 1):
        if done.get(item["item_id"], {}).get("status") == "ok":
            continue
        print(f"{n}/{len(items)} {item['item_id']}", end=" ", flush=True)
        start = time.time()
        res = run_item(item)
        with open(f"{SAMPLES}/{n:02d}.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(s, ensure_ascii=False) + "\n" for s in res.pop("samples", []))
        res = {k: ";".join(v) if isinstance(v, list) else v for k, v in res.items()}
        done[item["item_id"]] = {**item, "rows": 0, **res, "seconds": round(time.time() - start),
                                 "run_date": datetime.date.today().isoformat()}
        print("->", res["status"], res["cause"], flush=True)
        with open(OUT, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, FIELDS, lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            w.writerows(done[i["item_id"]] for i in items if i["item_id"] in done)

    rows = [done[i["item_id"]] for i in items]
    count = {s: sum(r["status"] == s for r in rows) for s in ("ok", "partial", "failed")}
    table = [f"{len(rows)} items: {count['ok']} ok, {count['partial']} partial, {count['failed']} failed.", "",
             "| Item | Gated | Status | Cause | Rows | Seconds |", "|---|---|---|---|---|---|"]
    table += ["| " + " | ".join([r["item_id"].replace("|", " / ")] + [str(r.get(k, "")) for k in ("gated", "status", "cause", "rows", "seconds")]) + " |"
              for r in rows]
    with open(NOTE, encoding="utf-8") as f:
        note = f.read().split("## Result")[0]
    with open(NOTE, "w", encoding="utf-8") as f:
        f.write(note + "## Result\n\n" + "\n".join(table) + "\n")
    print("\n".join(table))


if __name__ == "__main__":
    if len(sys.argv) == 3:                 # started by run_item
        result = read_item(json.loads(sys.argv[1]))
        with open(sys.argv[2], "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
        os._exit(0)                        # open streams can block a normal exit
    main()
