"""T-09 / T-10: harvest Hub metadata for every dataset tagged with a South Slavic language.

Writes:
  data/harvest/raw_<code>.jsonl   one API record per line, per queried tag
  data/harvest/harvest.csv        one row per repository, with the tags that matched
Run: python code/harvest_hub.py
"""
import csv
import datetime as dt
import json
import pathlib
import time

import requests

API = "https://huggingface.co/api/datasets"
# Plan codes (ISO 639-1 where it exists, cnr for Montenegrin, sh/hbs for Serbo-Croatian)
PLAN_CODES = ["bs", "bg", "hr", "mk", "cnr", "sr", "sl", "sh", "hbs"]
# ISO 639-3 variants, harvested separately to see what the plan's tag list misses
EXTRA_CODES = ["bos", "bul", "hrv", "mkd", "srp", "slv"]
LANG_OF = {"bs": "Bosnian", "bos": "Bosnian", "bg": "Bulgarian", "bul": "Bulgarian",
           "hr": "Croatian", "hrv": "Croatian", "mk": "Macedonian", "mkd": "Macedonian",
           "cnr": "Montenegrin", "sr": "Serbian", "srp": "Serbian", "sl": "Slovenian",
           "slv": "Slovenian", "sh": "Serbo-Croatian", "hbs": "Serbo-Croatian"}

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "harvest"
OUT.mkdir(parents=True, exist_ok=True)


def fetch(code):
    url = API
    params = {"filter": f"language:{code}", "full": "true", "limit": 1000}
    rows = []
    while url:
        for attempt in range(5):
            r = requests.get(url, params=params, timeout=60)
            if r.status_code == 429:
                time.sleep(30 * (attempt + 1))
                continue
            r.raise_for_status()
            break
        rows.extend(r.json())
        url = r.links.get("next", {}).get("url")
        params = None  # the next link carries the parameters
    return rows


def main():
    harvested_at = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    repos = {}
    for code in PLAN_CODES + EXTRA_CODES:
        rows = fetch(code)
        with open(OUT / f"raw_{code}.jsonl", "w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"{code}: {len(rows)}")
        for row in rows:
            rec = repos.setdefault(row["id"], {"row": row, "codes": set()})
            rec["codes"].add(code)

    fields = ["repo_id", "author", "sha", "sha_missing_reason", "created_at", "last_modified",
              "downloads", "likes", "gated", "private", "disabled", "matched_codes",
              "in_plan_tags", "languages_matched", "n_language_tags", "language_tags",
              "license_tags", "task_categories", "task_ids", "size_categories",
              "source_datasets", "arxiv", "harvested_at"]
    with open(OUT / "harvest.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for repo_id, rec in sorted(repos.items()):
            row, codes = rec["row"], rec["codes"]
            tags = row.get("tags", [])

            def tagvals(prefix):
                return [t.split(":", 1)[1] for t in tags if t.startswith(prefix + ":")]

            langs = tagvals("language")
            w.writerow({
                "repo_id": repo_id,
                "author": row.get("author"),
                "sha": row.get("sha") or "",
                "sha_missing_reason": "" if row.get("sha") else "not returned by list API",
                "created_at": row.get("createdAt"),
                "last_modified": row.get("lastModified"),
                "downloads": row.get("downloads"),
                "likes": row.get("likes"),
                "gated": row.get("gated"),
                "private": row.get("private"),
                "disabled": row.get("disabled"),
                "matched_codes": ";".join(sorted(codes)),
                "in_plan_tags": bool(codes & set(PLAN_CODES)),
                "languages_matched": ";".join(sorted({LANG_OF[c] for c in codes})),
                "n_language_tags": len(langs),
                "language_tags": ";".join(langs),
                "license_tags": ";".join(tagvals("license")),
                "task_categories": ";".join(tagvals("task_categories")),
                "task_ids": ";".join(tagvals("task_ids")),
                "size_categories": ";".join(tagvals("size_categories")),
                "source_datasets": ";".join(tagvals("source_datasets")),
                "arxiv": ";".join(tagvals("arxiv")),
                "harvested_at": harvested_at,
            })
    print(f"unique repos: {len(repos)}; in plan tags: "
          f"{sum(bool(r['codes'] & set(PLAN_CODES)) for r in repos.values())}")


if __name__ == "__main__":
    main()
