"""Write guide/label_template.csv (header only) and guide/examples.csv (the two examples of the guide)."""
import csv, yaml

cols = list(yaml.safe_load(open("schema/label_schema.yaml", encoding="utf-8"))["tables"]["labels"]["columns"])
P = "arXiv 2011.03080"
common = {"labeler": "example", "guide_version": "0.1", "labeled_on": "2026-12-23", "minutes": 0, "language": "mk", "script": "Cyrl"}
def labels(**k):
    out = {}
    for name, (value, ev, card, note) in k.items():
        out.update({name: value, f"{name}_evidence": ev, f"{name}_card": card, f"{name}_note": note})
    return out
rows = [
 {**common, "item_id": "mhardalov/exams|multilingual|mk", "repo_id": "mhardalov/exams", "subset": "multilingual",
  "revision": "4ff10804abb3341f8815cacd778181177bba7edd", **labels(
   text_origin=("human", "external", "undisclosed", f'"official state exams prepared by the ministries of education" ({P}, p. 3, 3.1). The card says only "high school examinations".'),
   translation_status=("original", "external", "undisclosed", f'"written by experts, rather than translated or crowdsourced" ({P}, p. 2).'),
   annotation_origin=("human", "external", "undisclosed", f"The answer key is part of the official exams ({P}, p. 3, 3.1)."),
   source_family=("school_exams", "card", "school_exams", '"from high school examinations" (Dataset Summary).'))},
 {**common, "item_id": "MBZUAI/Bactrian-X|mk|mk", "repo_id": "MBZUAI/Bactrian-X", "subset": "mk",
  "revision": "3698480a001cb3f62c61c314d4acb181eb31e983", **labels(
   text_origin=("mixed", "card", "mixed", 'Responses: "fed to ChatGPT (gpt-3.5-turbo)"; instructions from Alpaca (generated) and Dolly (human) (Dataset Summary).'),
   translation_status=("mixed", "card", "mixed", '"translating 67K English instructions ... using Google Translate API"; responses generated directly in Macedonian (Dataset Summary).'),
   annotation_origin=("absent", "card", "absent", "Fields: instruction, input, output, id (Data Fields)."),
   source_family=("alpaca", "card", "alpaca", "52K of 67K instructions from Alpaca, 15K from Dolly (Dataset Summary)."))},
]
for path, data in (("guide/label_template.csv", []), ("guide/examples.csv", rows)):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols, lineterminator="\n"); w.writeheader(); w.writerows(data)
