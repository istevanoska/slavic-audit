"""T-12 and T-13: turn the five catalog sheets into one table in the label format.

Input:  data/catalog/links-slavic-datasets.xlsx (unchanged original)
Output: data/catalog/catalog_clean.csv           one row per catalog row (1,386)
        schema/maps/dataset_type_map.csv         every original type value -> class
        schema/maps/task_map.csv                 every original task value -> Hub task tag
        schema/maps/license_map.csv              every original license value -> SPDX id
The map files are generated for review. To change a mapping, edit the rules below and re-run.
Run: python code/clean_catalog.py
"""
import collections
import csv
import json
import pathlib
import re

import openpyxl
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKBOOK = ROOT / "data" / "catalog" / "links-slavic-datasets.xlsx"
OUT = ROOT / "data" / "catalog" / "catalog_clean.csv"
MAPS = ROOT / "schema" / "maps"
VOCAB = ROOT / "schema" / "vocab"

# Original column name -> our name. The sheets name some columns differently.
HEADER = {
    "dataset_name": "name", "name": "name", "link": "link", "url": "url2", "note": "note",
    "subset": "subset", "subset_name": "subset", "num_columns": "num_columns",
    "column_names": "column_names", "column_dtypes": "column_dtypes",
    "datset_type": "type", "dataset_type": "type", "num_rows": "num_rows",
    "description": "description", "size_kb": "size_kb", "nlp_task": "task",
    "is_synthetic": "synthetic", "license_type": "license",
}
RED, ORANGE, YELLOW = "FFFF0000", "FFF9CB9C", "FFFFFF00"

# ---- dataset type: first matching rule wins (agreed rule: type = what the data looks like) ----
TYPE_RULES = [
    ("instruction", r"instruction|alpaca|fine-tuning"),
    ("preference", r"preference|rlhf|dpo"),
    ("dialogue", r"conversation|chat"),
    ("benchmark", r"benchmark|evaluation|reading_comprehension|multiple_choice|knowledge probing"),
    ("multimodal", r"multimodal|image|video|vqa|computer_vision|ui understanding"),
    ("speech", r"speech|audio|\basr\b"),
    ("lexical_resource", r"lexicon|lexical|dictionary|terminology|embedding|word list|phonetic transcription"),
    ("parallel_corpus", r"parallel|translation|subtitles"),
    ("labeled_dataset", r"\bner\b|named.entity|classif|sentiment|morpholog|syntax|parsing|treebank|annotated|"
                        r"pos-tagged|part-of-speech|toxicity|emotion|paraphrase|quality_estimation|similarity|"
                        r"question.answering|\bqa\b|summarization|text2text"),
    ("text_corpus", r"language_model|language_modeling|pretraining|corpus|^text$|news|monolingual|wikipedia|"
                    r"\bweb\b|educational|legal|biomedical|scientific|religious|adult|parliament"),
    ("other", r"database|^json$"),
]
TYPE_UNKNOWN = {"", "miscellaneous", "generation", "text_generation"}   # agreed: miscellaneous -> unknown
TYPE_IS_SYNTHETIC_LABEL = {"real", "synthetic", "semi-synthetic"}       # synthetic label typed into the type column

# ---- task: original value -> Hub task tag (values already on the Hub list pass unchanged) ----
TASK_MAP = {
    "machine-translation": "translation", "transation": "translation",
    "parallel-sentence-retrieval": "text-retrieval",
    "language-modeling": "text-generation", "masked-language-modeling": "fill-mask",
    "multilingual-pretraining": "text-generation", "pretraining": "text-generation",
    "pretraining-corpus": "text-generation", "text-corpus": "text-generation",
    "historical-text-corpus": "text-generation", "sequence-modeling": "text-generation",
    "generation": "text-generation", "report-generation": "text-generation",
    "text2text-generation": "text-generation", "chat-modelling": "text-generation",
    "conversational": "text-generation", "instruction-following": "text-generation",
    "instruction-tuning": "text-generation", "supervised-fine-tuning": "text-generation",
    "instruction": "text-generation", "grapheme-to-phoneme": "text-generation",
    "spell-checking": "text-generation", "grammatical-error-correction": "text-generation",
    "named-entity-recognition": "token-classification", "ner": "token-classification",
    "pos-tagging": "token-classification", "part-of-speech-tagging": "token-classification",
    "morphosyntactic-tagging": "token-classification", "morphology": "token-classification",
    "morphological-analysis": "token-classification", "named-entity-linking": "token-classification",
    "wikification": "token-classification", "coreference-resolution": "token-classification",
    "dependency-parsing": "token-classification", "word-sense-disambiguation": "token-classification",
    "terminology-extraction": "token-classification",
    "sentiment-analysis": "text-classification", "sentiment-classification": "text-classification",
    "emotion-detection": "text-classification", "classification": "text-classification",
    "language-identification": "text-classification", "linguistic-acceptability": "text-classification",
    "multimodal-topic-classification": "text-classification", "paraphrase-detection": "text-classification",
    "natural-language-inference": "text-classification", "nli": "text-classification",
    "quality-estimation": "text-classification",
    "semantic-similarity": "sentence-similarity", "semantic-textual-similarity": "sentence-similarity",
    "paraphrasing": "sentence-similarity", "embedding": "sentence-similarity",
    "word-embeddings": "feature-extraction",
    "reading-comprehension": "question-answering", "commonsense-reasoning": "question-answering",
    "mathematical-reasoning": "question-answering",
    "multiple-choice-question-answering": "multiple-choice",
    "text-summarization": "summarization",
    "speech-recognition": "automatic-speech-recognition",
    "automic-speech-recognition": "automatic-speech-recognition",
    "speech-processing": "automatic-speech-recognition", "spoken-language": "automatic-speech-recognition",
    "speech-synthesis": "text-to-speech",
    "preference-learning": "text-ranking", "rewar-modeling": "text-ranking",
    "image-captioning": "image-to-text", "vision-language": "image-text-to-text",
    "vision-language-alignment": "image-text-to-text", "cross-modal-matching": "image-text-to-text",
    "video-analysis": "video-classification", "computer-vision": "image-classification",
    "llm-evaluation": "other", "nlp-benchmarking": "other", "benchmark-suite": "other",
    "cross-lingual-transfer": "other", "natural-language-understanding": "other",
    "tokenization-evaluation": "other", "lexicon": "other", "lexical-resource": "other",
    "lexical-resources": "other", "legal": "other", "news": "other", "database": "other",
}

# ---- license: original value -> SPDX id (SPDX and Hub ids are matched automatically) ----
LICENSE_MAP = {
    "cc-0": "CC0-1.0", "cc0": "CC0-1.0", "cc0-no rights reserved": "CC0-1.0", "cc0/public domain": "CC0-1.0",
    "public-domain": "LicenseRef-public-domain",
    "cc by-sa 4.0": "CC-BY-SA-4.0", "cc by-nc-sa 4.0": "CC-BY-NC-SA-4.0", "cc by-sa 3.0": "CC-BY-SA-3.0",
    "cc-by-nc": "LicenseRef-CC-BY-NC-unversioned", "cc-by": "LicenseRef-CC-BY-unversioned",
    "cc-licensed": "LicenseRef-CC-unversioned",
    "": "NOASSERTION", "not-explicitly-listed": "NOASSERTION", "not specified": "NOASSERTION",
    "not-listed": "NOASSERTION", "unspecified": "NOASSERTION",
    "mixed-various": "LicenseRef-mixed", "mixed": "LicenseRef-mixed",
    "freely-available": "LicenseRef-freely-available",
    "meta dataset research license": "LicenseRef-Meta-Dataset-Research-License",
    "qcri": "LicenseRef-QCRI-open", "aca-id-by-inf-nored": "LicenseRef-ACA-ID-BY-INF-NORED",
    "multext-east licence": "LicenseRef-MULTEXT-East", "jrc-names-eula": "LicenseRef-JRC-Names-EULA",
    "ud-2.7": "LicenseRef-UD-2.7", "custom ecdc terms of use": "LicenseRef-ECDC-TM-Terms-of-Use",
    # not licenses: source names or access notes typed into the license column
    "mc4": "NOASSERTION", "oscar": "NOASSERTION", "gated": "NOASSERTION",
}
NOT_A_LICENSE = {"mc4", "oscar", "gated"}

SIZE_BINS = [(1e3, "n<1K"), (1e4, "1K<n<10K"), (1e5, "10K<n<100K"), (1e6, "100K<n<1M"), (1e7, "1M<n<10M"),
             (1e8, "10M<n<100M"), (1e9, "100M<n<1B"), (1e10, "1B<n<10B"), (1e11, "10B<n<100B"),
             (1e12, "100B<n<1T")]


def text(v):
    return "" if v is None else str(v).strip()


def fill(cell):
    f = cell.fill
    if f is not None and f.fill_type == "solid" and f.fgColor is not None and f.fgColor.type == "rgb":
        return f.fgColor.rgb
    return None


def load_vocab(name):
    with open(VOCAB / name, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]


def map_type(raw):
    v = raw.lower().strip()
    if v in TYPE_UNKNOWN or v in TYPE_IS_SYNTHETIC_LABEL:
        return "unknown"
    for cls, pattern in TYPE_RULES:
        if re.search(pattern, v):
            return cls
    return "unknown"


def task_tokens(raw):
    raw = re.sub(r"\([^)]*\)", "", raw)
    out = []
    for part in re.split(r"[,;/\n]", raw):
        part = re.sub(r"\(.*$", "", part)
        tok = re.sub(r"[\s_]+", "-", part.strip().lower()).strip("-.")
        if tok:
            out.append(tok)
    return out


def license_tokens(raw):
    raw = re.sub(r"\([^)]*\)", "", raw)
    if raw.strip().lower().startswith("gated"):
        return ["gated"]
    out = [re.sub(r"\s+", " ", p.strip().lower()) for p in re.split(r"[,;\n]", raw)]
    return [p for p in out if p] or [""]


def parse_list(s, keep_empty=False):
    """Split a cell that lists values (JSON list, comma- or space-separated).
    keep_empty keeps empty positions such as the middle of 'string, , int64'."""
    s = text(s)
    if not s:
        return []
    if s.startswith("["):
        try:
            return [str(x).strip() for x in json.loads(s)]
        except json.JSONDecodeError:
            s = s.strip("[]")
    parts = s.split(",") if "," in s else s.split()
    parts = [p.strip().strip("'\"") for p in parts]
    return parts if keep_empty else [p for p in parts if p]


def parse_int(v):
    if isinstance(v, (int, float)):
        return int(round(v))
    s = text(v).replace(",", "").replace(" ", "")
    if re.fullmatch(r"\d+(\.\d+)?", s):
        return int(round(float(s)))
    return None


def read_sheets():
    wb = openpyxl.load_workbook(WORKBOOK, data_only=True)
    for ws in wb.worksheets:
        lang = ws.title[:2]
        header_row = next(r for r in range(1, 6)
                          if any(text(c.value).lower() == "link" for c in ws[r]))
        cols = {}
        for c in ws[header_row]:
            key = text(c.value).lower()
            if key in HEADER and HEADER[key] not in cols.values():
                cols[c.column] = HEADER[key]
            if key == "license_type":
                break
        license_col = next(k for k, v in cols.items() if v == "license")
        for r in range(header_row + 1, ws.max_row + 1):
            cells = {name: ws.cell(r, col) for col, name in cols.items()}
            values = {name: cell.value for name, cell in cells.items()}
            if not text(values.get("name")) and not text(values.get("link")):
                continue
            colours = [fill(c) for c in cells.values()]
            flags = []
            if colours.count(RED) >= len(cells) // 2:
                flags.append("remove_suggested")
            if fill(ws.cell(r, license_col)) == ORANGE:
                flags.append("license_problem")
            if YELLOW in colours:
                flags.append("overlaps_other_entries")
            yield lang, r, values, flags


def main():
    schema = yaml.safe_load(open(ROOT / "schema" / "label_schema.yaml", encoding="utf-8"))
    columns = list(schema["tables"]["catalog"]["columns"])
    hub_tasks = set(load_vocab("hub_task_categories.txt"))
    spdx = {s.lower(): s for s in load_vocab("spdx_ids.txt")}
    with open(VOCAB / "licenses.csv", encoding="utf-8") as f:
        hub_lic = {r["license_hub"]: r["license_spdx"] for r in csv.DictReader(f) if r["license_hub"]}

    type_map, task_map, lic_map = collections.Counter(), collections.Counter(), collections.Counter()
    unmapped = collections.Counter()
    rows = []
    for lang, r, v, flags in read_sheets():
        notes = []
        link = text(v.get("link")) or text(v.get("url2"))
        if link and not link.startswith("http"):
            link = "https://" + link
        m = re.search(r"huggingface\.co/datasets/([^/?#\s]+/[^/?#\s]+)", link)
        repo_id = m.group(1) if m else ""
        host = ("huggingface" if "huggingface.co" in link else
                "clarin.si" if ("clarin.si" in link or "hdl.handle.net/11356" in link) else
                "github" if "github.com" in link else
                "jrc" if re.search(r"jrc|joint-research-centre", link) else
                "zenodo" if "zenodo.org" in link else
                "other" if link else "none")
        if host == "huggingface" and not repo_id:
            notes.append("Hub link without a dataset id")
        if not link:
            notes.append("no link in the catalog")

        names = parse_list(v.get("column_names"))
        dtypes = parse_list(v.get("column_dtypes"), keep_empty=True)
        while len(dtypes) > len(names) and dtypes and not dtypes[-1]:
            dtypes.pop()   # trailing comma
        if names and len(names) == len(dtypes):
            cols = ";".join(f"{n}:{t or '?'}" for n, t in zip(names, dtypes))
            if "" in dtypes:
                notes.append("some column types missing (?)")
        else:
            cols = ";".join(names)
            if names and dtypes:
                notes.append("column names and types differ in number; types dropped")

        n_rows = parse_int(v.get("num_rows"))
        if n_rows is None and text(v.get("num_rows")):
            notes.append(f"num_rows not a number: {text(v.get('num_rows'))!r}")
        size_kb = v.get("size_kb")
        size_bytes = int(round(float(size_kb) * 1000)) if isinstance(size_kb, (int, float)) else parse_int(size_kb)
        if isinstance(size_bytes, int) and not isinstance(size_kb, (int, float)):
            size_bytes *= 1000
        if size_bytes is None and text(size_kb):
            notes.append(f"size_kB not a number: {text(size_kb)!r}")
        size_cat = ""
        if n_rows is not None:
            size_cat = next((c for lim, c in SIZE_BINS if n_rows < lim), "n>1T")

        raw_type = text(v.get("type"))
        dtype = map_type(raw_type)
        type_map[(raw_type, dtype)] += 1
        if raw_type.lower() in TYPE_IS_SYNTHETIC_LABEL:
            notes.append("type column held a synthetic label")

        raw_task = text(v.get("task"))
        tasks = []
        for tok in task_tokens(raw_task):
            tag = tok if tok in hub_tasks else TASK_MAP.get(tok)
            if tag is None:
                unmapped[("task", tok)] += 1
                tag = "other"
            task_map[(tok, tag)] += 1
            if tag not in tasks:
                tasks.append(tag)
        if not tasks:
            tasks = ["unknown"]
        if tasks[0] == "other" and len(tasks) > 1:
            tasks.append(tasks.pop(0))

        raw_lic = text(v.get("license"))
        lics = []
        for tok in license_tokens(raw_lic):
            spdx_id = LICENSE_MAP.get(tok) or spdx.get(tok) or hub_lic.get(tok)
            if spdx_id is None:
                unmapped[("license", tok)] += 1
                spdx_id = "LicenseRef-other"
            if tok in NOT_A_LICENSE:
                notes.append("license column held a non-license value")
            lic_map[(tok, spdx_id)] += 1
            if spdx_id not in lics:
                lics.append(spdx_id)
        if len(lics) > 1 and "NOASSERTION" in lics:
            lics.remove("NOASSERTION")

        synth = text(v.get("synthetic")).lower()
        if synth not in ("real", "semi-synthetic", "synthetic"):
            if synth:
                notes.append(f"is_synthetic not readable: {synth!r}")
            synth = ""

        rows.append({
            "catalog_row": r, "entry_id": repo_id or link or text(v.get("name")), "language": lang,
            "in_catalog": True, "catalog_sheet": lang, "host": host, "repo_id": repo_id, "url": link,
            "revision": "", "revision_missing_reason": "not matched yet (T-14)" if repo_id else "",
            "link_status": "unchecked", "subsets": ";".join(parse_list(v.get("subset"))) if "," in text(v.get("subset")) else text(v.get("subset")),
            "columns": cols, "dataset_type": dtype, "dataset_type_catalog": raw_type,
            "task": tasks[0], "task_secondary": ";".join(tasks[1:]), "task_catalog": raw_task,
            "n_rows": "" if n_rows is None else n_rows, "size_bytes": "" if size_bytes is None else size_bytes,
            "size_category": size_cat, "license_catalog": raw_lic, "license_spdx": ";".join(lics),
            "description": text(v.get("description")), "catalog_synthetic_label": synth,
            "catalog_note": text(v.get("note")), "catalog_flag": flags, "cleaning_note": "; ".join(notes),
        })

    seen = collections.Counter((r["catalog_sheet"], r["entry_id"], r["subsets"]) for r in rows)
    for r in rows:
        if seen[(r["catalog_sheet"], r["entry_id"], r["subsets"])] > 1:
            r["catalog_flag"].append("duplicate_in_sheet")
        r["catalog_flag"] = ";".join(r["catalog_flag"])

    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="raise")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in columns})

    MAPS.mkdir(parents=True, exist_ok=True)
    for name, counter, head in [("dataset_type_map.csv", type_map, ["catalog_value", "dataset_type"]),
                                ("task_map.csv", task_map, ["catalog_value", "hub_task"]),
                                ("license_map.csv", lic_map, ["catalog_value", "license_spdx"])]:
        with open(MAPS / name, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(head + ["rows"])
            for (a, b), n in sorted(counter.items(), key=lambda x: (-x[1], x[0])):
                w.writerow([a, b, n])

    print(f"rows: {len(rows)}", dict(collections.Counter(r["catalog_sheet"] for r in rows)))
    print("dataset_type:", dict(collections.Counter(r["dataset_type"] for r in rows).most_common()))
    print("flags:", dict(collections.Counter(f for r in rows for f in r["catalog_flag"].split(";") if f)))
    print("unmapped (set to other):", dict(unmapped))


if __name__ == "__main__":
    main()
