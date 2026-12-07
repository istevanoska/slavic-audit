# T-09 / T-10: Hub harvest

Run on 7 December 2026 with `code/harvest_hub.py` (Hub API `/api/datasets?filter=language:<code>&full=true`).
Output: `data/harvest/harvest.csv` (one row per repository) and `data/harvest/raw_<code>.jsonl` (raw API records per tag).

## Counts

Tags in the plan (bs, bg, hr, mk, cnr, sr, sl, sh, hbs): **1,868 unique repositories**.
Restricted to repositories created on or before 10 November 2026: **1,670** (plan: 1,668). The harvest reproduces the plan's count.

| Tag | Plan (10 Nov) | Now (7 Dec) | Now, created ≤ 10 Nov |
|---|---|---|---|
| bg | 895 | 959 | 899 |
| hr | 746 | 832 | 754 |
| mk | 406 | 436 | 407 |
| sl | 785 | 826 | 790 |
| sr | 687 | 733 | 689 |
| bs | 349 | 423 | 351 |
| cnr | 21 | 22 | 20 |
| sh | 80 | 85 | 79 |
| hbs | 64 | 65 | 62 |
| five catalog languages | 1,562 | 1,702 | 1,568 |

Small gaps in the last column come from tags added to older repositories after 10 November, and from deletions.
198 repositories were created after 10 November. The largest uploaders among them are BH-Language-AI (54), croguana (37), and HYUKI5 (23).

## T-10: versions

Every one of the 1,868 rows has a commit hash (`sha`), taken from the same API response. No row needs a missing-hash reason.

## Input for T-11 (gated datasets)

118 repositories are gated: 78 manual and 40 automatic approval. Automatic ones only need an accept click by an account holder. Manual ones can take days, so request them first.

## Decision needed: the cut-off date and the ISO 639-3 tags

1. **Cut-off.** The list grew by about 200 repositories in four weeks. The team should fix one cut-off, either 10 November (matches the plan's numbers) or the harvest date, and filter on `created_at`. A repository created before the cut-off but modified later is pinned to the hash in this harvest, not to its state at the cut-off.
2. **Three-letter codes.** The plan's tags miss repositories tagged only with bos, bul, hrv, mkd, srp, or slv: **185 more repositories** (179 created ≤ 10 November). They include some of the most-downloaded data for these languages: HuggingFaceFW/fineweb-2, google/fleurs, Helsinki-NLP/fineweb-edu-translated, Helsinki-NLP/nemotron-cc-translated, HuggingFaceFW/finepdfs, and allenai/tulu-3-sft-mixture. They are already in `harvest.csv` with `in_plan_tags = False`. Include them, or at least report the number under Threats to Validity.
