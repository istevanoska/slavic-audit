"""T-34: manual check of the column rule on random repositories, in two rounds.

  python code/t34_review.py draw 2      sample the repositories of round 2
  python code/t34_review.py review 2    look at the columns and mark the wrong decisions
  python code/t34_review.py changes 1   what the present rule decides differently from round 1

What counts as right: notes/T-34.md
"""
import csv, glob, gzip, json, os, random, re, subprocess, sys

from t33_test_sampler import pick_subset
from text_columns import split_columns

SEED = 20261224
ROUND = int(sys.argv[2]) if len(sys.argv) > 2 else 1
WANTED = {1: 30, 2: 15}[ROUND]
SUFFIX = "" if ROUND == 1 else f"_{ROUND}"
TIMEOUT = 300
ROWS = os.path.expanduser(f"~/t34_rows{SUFFIX}.jsonl")      # text of the datasets, so not in the repository
REPOSITORIES, COLUMNS = f"results/T-34/repositories{SUFFIX}.csv", f"results/T-34/columns{SUFFIX}.csv"
NOTE, HEADING = "notes/T-34.md", f"## Result of round {ROUND}"


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def candidates():
    """All open repositories in a random order, without the ones used to build the sampler and the rule."""
    before = ["data/trial/trial_repos.csv", "results/T-33/sampler_test.csv"] + ["results/T-34/repositories.csv"] * (ROUND > 1)
    used = {r["repo_id"] for p in before for r in read(p)}
    languages = {}
    for r in read("data/full_list/full_list.csv"):
        if r["host"] == "huggingface" and r["gated"] == "false" and r["repo_id"] not in used:
            languages.setdefault(r["repo_id"], []).append((r["language"], r["revision"]))
    records = {}
    for path in sorted(glob.glob("data/harvest/raw/*.jsonl.gz")):
        with gzip.open(path, "rt", encoding="utf-8") as f:
            records.update((r["id"], r) for r in map(json.loads, f) if r["id"] in languages)
    order = sorted(records)
    random.Random(SEED).shuffle(order)
    for repo in order:
        rng = random.Random(f"{SEED}|{repo}")
        language, revision = rng.choice(sorted(languages[repo]))
        yield {"repo_id": repo, "revision": revision, "subset": pick_subset(records[repo], language, rng), "language": language}


def draw():
    drawn = [json.loads(l) for l in open(ROWS, encoding="utf-8")] if os.path.exists(ROWS) else []
    seen, good = {d["repo_id"] for d in drawn}, sum(bool(d["rows"]) for d in drawn)
    for item in candidates():
        if good >= WANTED:
            break
        if item["repo_id"] in seen:
            continue
        command = [sys.executable, "code/sample_rows.py", item["repo_id"], "--revision", item["revision"]]
        command += ["--subset", item["subset"]] if item["subset"] else []
        try:
            p = subprocess.run(command, capture_output=True, text=True, timeout=TIMEOUT)
            rows = [json.loads(l)["row"] for l in p.stdout.splitlines()] if p.returncode == 0 else []
            errors = re.findall(r"^[\w.]+(?:Error|Exception)\b.*", p.stderr, re.M)
            cause = "" if rows else (errors or [f"exit {p.returncode}"])[-1][:300]
        except subprocess.TimeoutExpired:
            rows, cause = [], f"timeout after {TIMEOUT} s"
        good += bool(rows)
        print(f"{good}/{WANTED} {item['repo_id']} {cause}", flush=True)
        drawn.append({**item, "rows": rows, "cause": cause})
        with open(ROWS, "a", encoding="utf-8") as f:
            f.write(json.dumps(drawn[-1], ensure_ascii=False) + "\n")
    write(REPOSITORIES, [{**d, "rows": len(d["rows"])} for d in drawn])


def short(text):
    return "".join(c for c in " ".join(text.split())[:90] if c.isprintable())


def review():
    checked = read(COLUMNS) if os.path.exists(COLUMNS) else []
    items = [d for d in map(json.loads, open(ROWS, encoding="utf-8")) if d["rows"]]
    for n, d in enumerate(items, 1):
        if d["repo_id"] in {c["repo_id"] for c in checked}:
            continue
        columns = list(split_columns(d["rows"], d["language"]).items())
        print(f"\n===== {n}/{len(items)}  {d['repo_id']}  {d['subset']}  expected language: {d['language']}")
        for i, (name, (reason, values)) in enumerate(columns, 1):
            print(f"{i:>3} {'TAKEN  ' if not reason else 'skipped'} {name}" + (f"  ({reason})" if reason else ""))
            for text in list(dict.fromkeys(t for _, t in values))[:3 if not reason else 1]:
                print(f"              {short(text)}")
        while True:
            answer = input("Numbers of the wrong decisions (Enter = all right, q = stop): ").strip()
            wrong = re.findall(r"\d+", answer)
            if answer == "q" or not answer or wrong and all(1 <= int(w) <= len(columns) for w in wrong):
                break
        if answer == "q":
            return
        checked += [{"repo_id": d["repo_id"], "subset": d["subset"], "language": d["language"], "column": name,
                     "taken": "no" if reason else "yes", "reason": reason, "right": "no" if str(i) in wrong else "yes"}
                    for i, (name, (reason, _)) in enumerate(columns, 1)] \
            or [{"repo_id": d["repo_id"], "subset": d["subset"], "language": d["language"], "column": "", "taken": "no",
                 "reason": "no strings", "right": "yes"}]
        write(COLUMNS, checked)
    summary(checked)


def listed(names):
    return f"{len(names)} columns, such as `{names[0]}`" if len(names) > 6 else ", ".join(f"`{n}`" for n in names) or "none"


def changes():
    old = {(c["repo_id"], c["column"]): c for c in read(COLUMNS)}
    for d in map(json.loads, open(ROWS, encoding="utf-8")):
        for column, (reason, _) in split_columns(d["rows"], d["language"]).items():
            c = old[d["repo_id"], column]
            if (c["taken"] == "yes") != (not reason):
                print(f"{d['repo_id']}  {column}: {'taken' if c['taken'] == 'yes' else 'skipped'} -> {reason or 'taken'}"
                      f"   (you said the old decision was {'right' if c['right'] == 'yes' else 'wrong'})")


def summary(checked):
    repos = dict.fromkeys(c["repo_id"] for c in checked)
    bad = {c["repo_id"] for c in checked if c["right"] == "no"}
    part = lambda rows: f"{sum(r['right'] == 'yes' for r in rows)} of {len(rows)}"
    taken, skipped = [c for c in checked if c["taken"] == "yes"], [c for c in checked if c["taken"] == "no"]
    lines = ["| | Right |", "|---|---|", f"| Repositories with every column right | {len(repos) - len(bad)} of {len(repos)} |",
             f"| Columns taken | {part(taken)} |", f"| Columns skipped | {part(skipped)} |", "",
             "| Repository | Language | Taken | Wrong decisions |", "|---|---|---|---|"]
    for repo in repos:
        rows = [c for c in checked if c["repo_id"] == repo]
        names = lambda keep: listed([c["column"] for c in rows if keep(c)])
        lines.append(f"| {repo} | {rows[0]['language']} | {names(lambda c: c['taken'] == 'yes')} | {names(lambda c: c['right'] == 'no')} |")
    with open(NOTE, encoding="utf-8") as f:
        note = f.read().split(HEADING)[0]
    with open(NOTE, "w", encoding="utf-8") as f:
        f.write(note.rstrip() + f"\n\n{HEADING}\n\n" + "\n".join(lines) + "\n")
    print("\n" + "\n".join(lines))


if __name__ == "__main__":
    {"draw": draw, "review": review, "changes": changes}[sys.argv[1]]()
