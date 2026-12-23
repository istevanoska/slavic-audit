"""Join the cleaned catalog and the harvest table into the full list (T-17).

Input   notes/T-16_croatian_relabeled.csv   the catalog with all checks up to T-16
        data/harvest/harvest.csv            2,053 Hub repositories, 7 December 2026
        data/full_list/offhub_decisions.csv what was found behind the links that do not lead to data
Output  data/catalog/catalog_final.csv      the catalog, 1,386 rows, with the T-17 notes
        data/full_list/full_list.csv        one row per dataset and language: the list we sample from
        data/full_list/left_out.csv         every catalog row that is not in the full list, with the reason
"""
import csv, re
from collections import Counter, OrderedDict

csv.field_size_limit(10**8)
CODES = {"Bulgarian": "bg", "Croatian": "hr", "Macedonian": "mk", "Slovenian": "sl", "Serbian": "sr",
         "Bosnian": "bs", "Montenegrin": "cnr", "Serbo-Croatian": "sh"}
FIELDS = ["entry_id", "language", "language_source", "in_catalog", "in_harvest", "in_plan_tags", "host",
          "host_domain", "repo_id", "url", "revision", "link_status", "gated", "created_at", "downloads",
          "n_language_tags", "catalog_rows", "catalog_flag", "dataset_type", "task", "license_hub",
          "license_spdx", "paper"]


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def add(cell, value):
    return f"{cell};{value}" if cell else value


def handle(url):
    """One form for the two ways CLARIN.SI pages are linked."""
    m = re.search(r"(?:hdl\.handle\.net|clarin\.si/repository/xmlui/handle)/(11356/\d+)", url)
    return f"https://www.clarin.si/repository/xmlui/handle/{m.group(1)}" if m else url


catalog = read("notes/T-16_croatian_relabeled.csv")
harvest = {r["repo_id"].lower(): r for r in read("data/harvest/harvest.csv")}
decisions = {(r["catalog_sheet"], r["catalog_row"]): r for r in read("data/full_list/offhub_decisions.csv")}
assert len(catalog) == 1386 and len(harvest) == 2053

entries, left_out = OrderedDict(), []   # (entry_id, language) -> row


def hub_row(h, lang):
    return {"entry_id": h["repo_id"], "language": lang, "language_source": "tag", "in_catalog": False,
            "in_harvest": True, "in_plan_tags": h["in_plan_tags"], "host": "huggingface",
            "host_domain": "huggingface.co", "repo_id": h["repo_id"],
            "url": f"https://huggingface.co/datasets/{h['repo_id']}", "revision": h["sha"],
            "link_status": "ok" if h["gated"] == "False" else "gated",
            "gated": "false" if h["gated"] == "False" else h["gated"], "created_at": h["created_at"],
            "downloads": h["downloads"], "n_language_tags": h["n_language_tags"], "catalog_rows": "",
            "catalog_flag": "", "dataset_type": "unknown", "task": h["task_categories"].split(";")[0] or "unknown",
            "license_hub": h["license_tags"], "license_spdx": "", "paper": h["arxiv"]}


for h in harvest.values():
    for name in h["languages_matched"].split(";"):
        entries[(h["repo_id"].lower(), CODES[name])] = hub_row(h, CODES[name])

used = set()
for r in catalog:
    where = (r["catalog_sheet"], r["catalog_row"])
    d = decisions.get(where)
    flags = r["catalog_flag"].split(";")
    reason, note, hub = "", "", None
    if d:
        used.add(where)
        note = d["note"]
        if d["decision"] == "no_data_found":
            r["catalog_flag"] = add(r["catalog_flag"], "no_data_found")
            reason = "no_data_found"
        else:
            r["cleaning_note"] = add(r["cleaning_note"], f" T-17: the link led to {r['url']}; replaced with the page of the data")
            r["url"] = d["data_url"]
            r["entry_id"] = d["data_url"]
    if "not_a_dataset" in flags:
        reason = "not_a_dataset"
    elif r["link_status"] == "dead":
        reason = "dead_link"
    if not reason:
        repo = r["renamed_to"] or r["repo_id"]
        if d and "huggingface.co/datasets/" in d["data_url"]:
            repo = d["data_url"].split("/datasets/")[1]
        if r["host"] == "huggingface" or "huggingface.co/datasets/" in r["url"]:
            hub = harvest.get(repo.lower())
            if hub is None:
                reason, note = "not_in_harvest", "the Hub page has none of our language tags"
            elif "language_not_found" in flags and (repo.lower(), r["language"]) not in entries:
                reason, note = "language_not_found", "T-16 found no Croatian in it; the repository stays in the list under its other languages"
    if reason:
        left_out.append({"catalog_sheet": where[0], "catalog_row": where[1], "entry_id": r["entry_id"],
                         "language": r["language"], "host": r["host"], "reason": reason, "note": note})
        continue

    if hub:
        key = (hub["repo_id"].lower(), r["language"])
        if key not in entries:
            entries[key] = hub_row(hub, r["language"])
            entries[key]["language_source"] = "catalog"
    else:
        url = handle(r["url"])
        key = (url, r["language"])
        if key not in entries:
            entries[key] = {f: r.get(f, "") for f in FIELDS}
            entries[key].update(entry_id=url, url=url, in_harvest=False, in_plan_tags="", language_source="catalog",
                                catalog_rows="", catalog_flag="", dataset_type="unknown", task="unknown", license_spdx="")
    e = entries[key]
    if hub and e["language_source"] == "tag":
        e["language_source"] = "both"
    e["in_catalog"] = True
    e["catalog_rows"] = add(e["catalog_rows"], f"{where[0]}:{where[1]}")
    for f in ("catalog_flag", "license_spdx"):
        for v in filter(None, r[f].split(";")):
            if v not in e[f].split(";") and v != "duplicate_in_sheet":
                e[f] = add(e[f], v)
    for f in ("dataset_type", "task", "paper"):
        if e[f] in ("", "unknown") and r[f]:
            e[f] = r[f]
assert used == set(decisions), set(decisions) - used

rows = sorted(entries.values(), key=lambda e: (e["host"] != "huggingface", e["entry_id"].lower(), e["language"]))
write("data/catalog/catalog_final.csv", list(catalog[0]), catalog)
write("data/full_list/full_list.csv", FIELDS, rows)
write("data/full_list/left_out.csv", list(left_out[0]), left_out)

hub_ids = {e["entry_id"] for e in rows if e["host"] == "huggingface"}
off_ids = {e["entry_id"] for e in rows if e["host"] != "huggingface"}
assert len(hub_ids) == 2053
assert len(left_out) + sum(len(e["catalog_rows"].split(";")) for e in rows if e["catalog_rows"]) == 1386
print("entries:", len(hub_ids), "Hub +", len(off_ids), "off-Hub; rows (entry x language):", len(rows))
print("Hub entries also in the catalog:", len({e["entry_id"] for e in rows if e["in_harvest"] and e["in_catalog"]}))
for lang in CODES.values():
    s = [e for e in rows if e["language"] == lang]
    print(lang, "Hub", sum(e["host"] == "huggingface" for e in s), "off-Hub", sum(e["host"] != "huggingface" for e in s))
print("language source:", Counter(e["language_source"] for e in rows))
print("left out, catalog rows:", Counter(r["reason"] for r in left_out))
print("left out, entries:", Counter(k for k, _ in {(r["reason"], r["entry_id"]) for r in left_out}))
print("left out off-Hub, entries:", Counter(k for k, _ in {(r["reason"], r["entry_id"]) for r in left_out if r["host"] != "huggingface"}))
print("flags:", Counter(f for e in rows for f in e["catalog_flag"].split(";") if f))
