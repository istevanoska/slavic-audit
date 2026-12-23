# Paper outline (T-61)

Draft, 23 December 2026. Planned for SlavicNLP 2027: 8 pages of content, up to 2 pages of references, anonymous, deadline 9 January 2027. Limitations come after the references and do not count.

**Working title:** Native and Translated Data for the South Slavic Languages

**The claim in one sentence:** Many datasets tagged with a South Slavic language hold translated or generated text, their cards often do not say so, and this matters for how we rank language models. *(Adjust once the results are in. If a result goes the other way, the claim changes, not the result.)*

| # | Section | Pages | Owner | Tasks | What it must contain | Waits for |
|---|---|---|---|---|---|---|
| 1 | Introduction | 1.0 | Luka | T-62 | The problem, the four hypotheses, the contributions | all results |
| 2 | Related work | 0.75 | Luka | T-62 | Dataset audits, translationese, South Slavic resources, translated benchmarks | – |
| 3 | Data: the full list | 0.75 | Ilina | T-63 | Harvest, catalog, what was left out, Table 1 | – |
| 4 | Labeling | 1.0 | Ilina | T-63 | The four labels, evidence rule, trial, agreement, Table 2 | T-23, T-47 |
| 5 | H1: sources | 0.75 | Luka | T-64 | Share of the largest source families, one figure | T-59 |
| 6 | H2: wrong language | 0.75 | Filip | T-64 | Weighted rate of wrong-language text, one table | T-58 |
| 7 | H3: translated text and silent cards | 1.0 | Ilina | T-64 | Weighted shares, cards with and without a paper, one figure | T-60 |
| 8 | H4: model rankings | 1.25 | Petar | T-65 | 13 models, rank correlations with intervals, the general 8 alone, one table | T-56 |
| 9 | Discussion and conclusion | 0.75 | Petar | T-66 | What dataset authors and users should do | all results |
| | **Total** | **8.0** | | | | |
| – | Limitations (after the references) | – | Petar | T-66 | See below | – |
| – | Appendix | – | all | | Labeling guide, tables per language, model list, prompt | – |

## For the limitations

- The full list covers repositories that carry one of our language tags. 52 catalog datasets exist on the Hub without such a tag and are not in it.
- Slovenian has the fewest readers in the team.
- In the machine-translated Belebele, only questions and answers are translated. A question can use a different word than its passage.
- Report how many translation mistakes were found (14 of 150 checked questions change the answer).
- 13 models give a wide interval for a rank correlation.
- The full list outside the Hub comes almost only from the Croatian and Macedonian catalogs.

## Before submission

- The repository link must be anonymous (for example Anonymous GitHub), with no names in files or commits.
- Croatian ARC translations exist (okapi_arc_challenge, m_arc). Do not write that there are none.
- Counts are from 7 December 2026. The preliminary findings are from 10 November 2026 and keep that date.
