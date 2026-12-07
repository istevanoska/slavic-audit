"""T-14: match the catalog rows to Hub repositories; find dead links and renamed repositories.

Input:  data/catalog/catalog_clean.csv (T-12), data/harvest/harvest.csv (T-09)
Output: data/catalog/catalog_matched.csv     the catalog with Hub fields filled in
        data/catalog/hub_lookup.jsonl.gz      raw API answers for repos not in the harvest
Each Hub repository is taken from the harvest of 7 December 2026 when it is there,
so the catalog and the full list share one version. Others are looked up once, here.
Run: python code/match_catalog.py
"""
import datetime as dt
import gzip
import json
import pathlib

import pandas as pd
import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
API = "https://huggingface.co/api/datasets/"


def lookup(repo_id):
    """Follow Hub redirects by hand so that renames are visible."""
    url, hops = API + repo_id, []
    for _ in range(5):
        r = requests.get(url, allow_redirects=False, timeout=60)
        if r.status_code in (301, 302, 307, 308):
            url = requests.compat.urljoin(url, r.headers["Location"])
            hops.append(url[len(API):] if url.startswith(API) else url)
            continue
        return r.status_code, (r.json() if r.status_code == 200 else None), hops
    return "too many redirects", None, hops


def hub_fields(rec):
    tags = rec.get("tags", [])
    vals = lambda p: [t.split(":", 1)[1] for t in tags if t.startswith(p + ":")]
    langs = vals("language")
    return {
        "revision": rec.get("sha", ""),
        "gated": str(rec.get("gated", "")).lower() if rec.get("gated") is not None else "",
        "created_at": rec.get("createdAt", ""),
        "downloads": rec.get("downloads", ""),
        "n_language_tags": len(langs),
        "language_tags": ";".join(langs),
        "license_hub": ";".join(vals("license")),
        "paper": ";".join("arxiv:" + a for a in vals("arxiv")),
    }


def harvest_fields(row):
    return {
        "revision": row["sha"], "gated": str(row["gated"]).lower(), "created_at": row["created_at"],
        "downloads": row["downloads"], "n_language_tags": row["n_language_tags"],
        "language_tags": row["language_tags"], "license_hub": row["license_tags"],
        "paper": ";".join("arxiv:" + a for a in row["arxiv"].split(";") if a),
    }


def main():
    cat = pd.read_csv(ROOT / "data/catalog/catalog_clean.csv", dtype=str, keep_default_na=False)
    harvest = pd.read_csv(ROOT / "data/harvest/harvest.csv", dtype=str, keep_default_na=False)
    by_lower = {r.repo_id.lower(): r for r in harvest.itertuples(index=False)}

    results, raw = {}, []
    for repo_id in sorted(set(cat.loc[cat.repo_id != "", "repo_id"])):
        res = {"canonical": repo_id, "status": "ok", "renamed_to": "", "note": "", "fields": {}}
        hit = by_lower.get(repo_id.lower())
        if hit is not None:
            res["canonical"] = hit.repo_id
            res["fields"] = harvest_fields(hit._asdict())
            res["source"] = "harvest"
        else:
            code, rec, hops = lookup(repo_id)
            raw.append({"requested": repo_id, "status": code, "redirects": hops, "record": rec})
            res["source"] = "api"
            if code == 200:
                final = rec["id"]
                res["canonical"] = final
                if final.lower() != repo_id.lower():
                    res["status"], res["renamed_to"] = "renamed", final
                hit = by_lower.get(final.lower())
                res["fields"] = harvest_fields(hit._asdict()) if hit is not None else hub_fields(rec)
                if hit is not None:
                    res["source"] = "harvest (after rename)"
            else:
                res["status"] = "dead"
                res["note"] = (f"Hub answers HTTP {code}: the repository is private or does not exist"
                               if code == 401 else f"Hub answers {code}")
        if res["status"] == "ok" and res["fields"].get("gated") not in ("", "false"):
            res["status"] = "gated"
        if res["canonical"] != repo_id and res["status"] != "renamed":
            res["note"] = "id case corrected"
        results[repo_id] = res

    for i, row in cat.iterrows():
        if not row.repo_id:
            if not row.url:
                cat.at[i, "link_status"] = "dead"
                cat.at[i, "cleaning_note"] = "; ".join(filter(None, [row.cleaning_note, "dead: no link given"]))
                if not (row.description or row.columns or row.subsets):
                    # e.g. sr row 81 "do tuka sum": a bookmark left by the annotator, not a dataset
                    cat.at[i, "catalog_flag"] = ";".join(filter(None, [row.catalog_flag, "not_a_dataset"]))
            continue   # off-Hub entries: host and link status are checked in T-15
        res = results[row.repo_id]
        cat.at[i, "link_status"] = res["status"]
        cat.at[i, "renamed_to"] = res["renamed_to"]
        if res["status"] != "dead":
            cat.at[i, "entry_id"] = res["canonical"]
            cat.at[i, "repo_id"] = res["canonical"]
        for k, v in res["fields"].items():
            cat.at[i, k] = "" if v is None else str(v)
        cat.at[i, "revision_missing_reason"] = "" if cat.at[i, "revision"] else (res["note"] or "no revision returned")
        if res["note"] and res["status"] != "dead":
            cat.at[i, "cleaning_note"] = "; ".join(filter(None, [row.cleaning_note, res["note"]]))

    cat.to_csv(ROOT / "data/catalog/catalog_matched.csv", index=False)
    with gzip.open(ROOT / "data/catalog/hub_lookup.jsonl.gz", "wt", encoding="utf-8") as f:
        for r in raw:
            r["looked_up_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    uniq = pd.DataFrame([{"repo_id": k, **{x: v[x] for x in ("canonical", "status", "renamed_to", "source")}}
                         for k, v in results.items()])
    print(f"unique Hub ids in catalog: {len(uniq)}")
    print("by status:", uniq.status.value_counts().to_dict())
    print("by source:", uniq.source.value_counts().to_dict())
    print("case corrected:", int(((uniq.canonical != uniq.repo_id) & (uniq.status != "renamed")).sum()))
    print("\nrenamed:\n" + uniq[uniq.status == "renamed"][["repo_id", "renamed_to"]].to_string(index=False))
    print("\ndead:\n" + uniq[uniq.status == "dead"][["repo_id"]].to_string(index=False))
    print("\nrows by link_status:", cat.link_status.value_counts().to_dict())


if __name__ == "__main__":
    main()
