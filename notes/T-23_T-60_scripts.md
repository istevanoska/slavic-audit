# Scripts for T-23, T-25, T-40, T-42, T-47 and T-60

23 December 2026. All tested on made-up labels; there are no results yet. The agreement formula gives 0.743 on the published example of Krippendorff (2011), as it should.

| Task | When | Command |
|---|---|---|
| T-23 | all four trial files are in `data/trial/` | `python code/agreement.py results/T-23_trial data/trial/labels_filip.csv data/trial/labels_ilina.csv data/trial/labels_luka.csv data/trial/labels_petar.csv` |
| T-25 | after T-23 | `python code/draw_evaluation.py size --minutes <median> --hours <hours per student>` shows which sizes fit |
| T-25, T-40 | once, after the size is agreed | `python code/draw_evaluation.py draw --per-language <n>` |
| T-42, T-47 | after the first third, and at the end | `python code/agreement.py results/T-47 data/evaluation/labels_*.csv` |
| T-60 | after T-46 | `python code/h3_shares.py data/evaluation/labels_adjudicated.csv` |

Items with the word `discussed` in a note were talked about before labeling. The agreement is reported with and without them.

`draw` picks the subset that holds the language. Where the subset names do not show it, the item says `TO_PICK` and somebody has to choose the subset before labeling starts. In a test draw this was about 1 in 7 items.

The 20 trial repositories are not in the draw, because the guide was changed after looking at them.
