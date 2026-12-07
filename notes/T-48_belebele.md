# T-48: Who translated Belebele

Source: Bandarkar et al., "The Belebele Benchmark: a Parallel Reading Comprehension Dataset in 122 Language Variants", ACL 2024, arXiv:2308.16884v2 (25 July 2024). Page numbers are those of the arXiv v2 PDF.

## Passages

- **p. 4, §3.3 Translating the Corpus:** the context passages "were taken directly from the FLoRes-200 dataset", with exceptions only for romanized Hindi, Bengali, Urdu, Nepali, and Sinhala. None of these exceptions affects the five languages.
- **p. 3, §2.4 FLoRes-200:** the FLoRes translations were done by native speakers "with high English fluency and translation experience".

## Questions and answers

- **p. 3, §3:** "We opted to create multiple-choice questions and answers in English and then translate, as opposed to creating resources natively in each language."
- **p. 4, §3.3:** "Belebele was created end-to-end without the use of machine translation technology, relying solely on experts fluent in English and the target language."
- **p. 5, §3.3:** "All translations were proofread and edited by an additional annotator."
- **p. 20, Appendix A.5.2 Translation Specifications:** the Language Service Provider (LSP) was told "to use the same localization as in the FLORES-200 creation".

## Conclusion for the plan

The plan's assumption holds: the Bulgarian, Croatian, Macedonian, Serbian, and Slovenian Belebele questions are human translations from English, made by a professional translation provider without machine translation and checked by a second annotator. The passages are human-translated FLoRes-200 text.

The paper gives no notes on any of the five languages. It names neither the provider nor the translators. Serbian is distributed only in Cyrillic (srp_Cyrl), so the machine-translated version in T-50 should also be Serbian Cyrillic, or the script difference becomes a confound.

Belebele is translationese by design (the paper's Limitations warn about it). The controlled comparison is therefore *human translation vs. machine translation*, not *native vs. translated*. The paper should say this.
