"""T-04: build the controlled vocabularies used by schema/label_schema.yaml.

Writes:
  schema/vocab/hub_task_categories.txt  allowed values of the `task` column
  schema/vocab/licenses.csv             Hub license id -> SPDX identifier
Sources: the Hub tag list (https://huggingface.co/api/datasets-tags-by-type)
and the SPDX license list (https://spdx.org/licenses/licenses.json).
Run: python code/build_vocab.py
"""
import csv
import datetime as dt
import pathlib

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "schema" / "vocab"
OUT.mkdir(parents=True, exist_ok=True)

# Task values seen on the Hub that the tag list does not include, plus our own values.
EXTRA_TASKS = ["document-question-answering", "audio-text-to-text", "other", "unknown"]

# Hub license ids that are not SPDX ids. Named licenses without an SPDX id become
# LicenseRef-<hub id>, as the SPDX specification allows.
HUB_TO_SPDX = {
    "odbl": "ODbL-1.0",
    "odc-by": "ODC-By-1.0",
    "pddl": "PDDL-1.0",
    "c-uda": "C-UDA-1.0",
    "gfdl": "LicenseRef-GFDL-unversioned",
    "gpl": "LicenseRef-GPL-unversioned",
    "lgpl": "LicenseRef-LGPL-unversioned",
    "bsd": "LicenseRef-BSD-unversioned",
    "cc": "LicenseRef-CC-unversioned",
    "other": "LicenseRef-other",   # card says "other" without naming a license
    "unknown": "NOASSERTION",      # card says "unknown"
}
# Value for a repository with no license tag at all (license_hub is left empty).
NO_TAG = "NOASSERTION"


def main():
    retrieved = dt.date.today().isoformat()
    tags = requests.get("https://huggingface.co/api/datasets-tags-by-type", timeout=60).json()
    spdx = requests.get("https://spdx.org/licenses/licenses.json", timeout=60).json()
    spdx_ids = {lic["licenseId"].lower(): lic["licenseId"] for lic in spdx["licenses"]}

    tasks = sorted({t["id"].split(":", 1)[1] for t in tags["task_categories"]} | set(EXTRA_TASKS))
    with open(OUT / "hub_task_categories.txt", "w", encoding="utf-8") as f:
        f.write(f"# Hub task_categories, retrieved {retrieved}, plus: {', '.join(EXTRA_TASKS)}\n")
        f.write("\n".join(tasks) + "\n")

    with open(OUT / "spdx_ids.txt", "w", encoding="utf-8") as f:
        f.write(f"# SPDX license list {spdx['licenseListVersion']}, retrieved {retrieved}, plus NOASSERTION and NONE\n")
        f.write("\n".join(sorted(spdx_ids.values()) + ["NOASSERTION", "NONE"]) + "\n")

    with open(OUT / "licenses.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["license_hub", "license_spdx", "kind"])
        hub_ids = sorted({t["id"].split(":", 1)[1] for t in tags["license"]} | set(HUB_TO_SPDX))
        for hub in hub_ids:
            if hub in spdx_ids:
                w.writerow([hub, spdx_ids[hub], "spdx"])
            elif hub in HUB_TO_SPDX:
                v = HUB_TO_SPDX[hub]
                w.writerow([hub, v, "spdx" if not v.startswith(("LicenseRef", "NOASSERTION")) else "non-spdx"])
            else:
                w.writerow([hub, f"LicenseRef-{hub}", "non-spdx"])
        w.writerow(["", NO_TAG, "no-tag"])
    print(f"tasks: {len(tasks)}; licenses: {len(hub_ids) + 1}; SPDX list {spdx['licenseListVersion']}")


if __name__ == "__main__":
    main()
