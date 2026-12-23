# T-17: the full list

23 December 2026. Script: `code/build_full_list.py`. Output: `data/full_list/full_list.csv`, one row per dataset and language.

## Result

| | Datasets |
|---|---|
| Hub (harvest of 7 December) | 2,053 |
| Outside the Hub | 64 |
| **Total** | **2,117** |

588 of the 2,053 Hub datasets are also in our catalog. The list has 5,192 rows, because one dataset can have several languages. `mk` and `mkd` count as one language.

| Language | Hub | Outside the Hub |
|---|---|---|
| Bulgarian | 1,096 | 1 |
| Croatian | 967 | 42 |
| Macedonian | 542 | 22 |
| Slovenian | 954 | 0 |
| Serbian | 879 | 0 |
| Bosnian | 517 | 0 |
| Montenegrin | 22 | 0 |
| Serbo-Croatian | 150 | 0 |

`language_source` says where the language comes from: a Hub tag, our catalog, or both. In 70 rows only the catalog says so. `validate.py`: 0 problems.

## Catalog rows that are not in the full list

131 of the 1,386 rows, each with its reason in `data/full_list/left_out.csv`.

| Reason | Rows | Datasets |
|---|---|---|
| Hub repository without any of our language tags | 57 | 52 |
| Dead link (14 on the Hub, 13 outside) | 33 | 27 |
| No Croatian found in it (T-16); it stays under its other languages | 27 | 24 |
| Link to a paper or a general page, and no data found | 12 | 11 links |
| Not a dataset (sr 81, hr 329) | 2 | 2 |

For 7 more rows the link also led to a general page, but we found the data: DIALECT-COPA, MaCoCu-hr, MaCoCu-hr-en, ParlaSent, the EAC and ECDC translation memories, and Granary (which is on the Hub). Their links are replaced. The decision for each of the 19 rows is in `data/full_list/offhub_decisions.csv`.

`data/catalog/catalog_final.csv` keeps all 1,386 rows. Rows without data have the flag `no_data_found`.

## Why the plan says 92 off-Hub entries and we have 87 links

The catalog has 94 rows outside the Hub. One is a bookmark with no link (sr 81). The other 93 rows lead to 87 different pages, because 6 rows repeat a page: five Croatian datasets share one CLARIN.SI page, two share one JRC page, and one CLARIN.SI corpus is in both the Macedonian and the Croatian sheet. So 92 is close to the number of rows and 87 is the number of pages. We could not reproduce 92 exactly.

## To know when reading the numbers

- 52 catalog datasets exist on the Hub but have none of our language tags, so the harvest does not see them. The full list describes tagged repositories, not everything on the Hub. This belongs in the limitations.
- The four rows marked red in the sheets (`joelniklaus/…`) are in the harvest, so they stay, with the flag `remove_suggested`.
- 9 of the dead links are old Macedonian Wikipedia dumps. Newer dumps exist, but they are not the versions in the catalog.
