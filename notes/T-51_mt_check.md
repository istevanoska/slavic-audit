# T-51: Manual check of the machine-translated Belebele

Same 30 random items in each language (seed 20261215, code/t51_sample.py).
A row is "yes" when a translation error makes the correct answer wrong or unclear.
Review sheets: results/T-51/review_<lang>.csv

| Language | Answer-changing errors |
|---|---|
| mk | 3/30 |
| sr | 3/30 |
| hr | 3/30 |
| bg | 3/30 |
| sl | 2/30 |
| Total | 14/150 (9%) |

- Rows 46 ("recall") and 95 ("grasshoppers") fail in all five languages: short options with no context.
- Row 862 ("email address") fails in mk and hr; 525 (sr) and 562 (bg) fail because a true option became false.
- Many more items have small errors that do not change the answer (see the notes in the sheets).
