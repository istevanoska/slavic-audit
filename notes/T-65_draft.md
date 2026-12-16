# T-65 draft: Model experiment (H4)

## Model experiment

H4 asks a practical question: if a team picks a model for Bulgarian, Croatian, Macedonian, Slovenian or Serbian by looking at scores on machine-translated benchmarks, would it pick the same model as when it looks at benchmarks written or translated by people? To answer it, we run a fixed set of open models on both kinds of benchmark, rank the models on each, and compare the rankings. Earlier work already showed that results on machine-translated data can depend on the translation as much as on the model \[galeshchuk-etal-2019-sentiment\]. The experiment has a controlled part and an observed part. In the controlled part, Belebele gives us the same 900 questions twice per language, once translated by professionals and once by a machine, so any change in the ranking comes from the translation alone. In the observed part, we compare benchmarks that were written in the language (EXAMS, INCLUDE, Global PIQA) with machine-translated ones. These ask different questions, so a difference there mixes content and translation. Bosnian and Montenegrin are left out because Bosnian has only 100 native Global PIQA items and Montenegrin has no benchmark at all.

### Models

We use 13 open-weight models between 7B and 12B parameters, so that each one fits on a single GPU. Eight are general models: Llama 3.1 8B Instruct, Qwen2.5 7B Instruct, Qwen3 8B, Gemma 2 9B, Gemma 3 12B, Mistral 7B Instruct v0.3, Ministral 3 8B and EuroLLM 9B Instruct. Their stated language support varies a lot. Llama 3.1 and Gemma 2 list none of the five languages, Mistral lists Croatian and Serbian, EuroLLM lists Bulgarian, Croatian and Slovenian, and Qwen3 claims 119 languages.

The other five were adapted to one language by continued training of a model that is already in the list. This gives us pairs of a general model and its adapted version:

| Base model | Adapted model | Language |
| --- | --- | --- |
| Llama 3.1 8B | domestic-yak 8B Instruct | Macedonian |
| Mistral 7B | MKLLM 7B Instruct | Macedonian |
| Mistral 7B | YugoGPT 7B (base model) | Bosnian, Croatian, Serbian |
| Gemma 2 9B | BgGPT Gemma-2 9B IT | Bulgarian |
| Gemma 3 12B | GaMS3 12B Instruct | Slovenian |

We expect an adapted model to gain more on native benchmarks than on translated ones, because native questions need knowledge of the region that translated questions do not ask for. The pairs let us check this directly. domestic-yak and its Macedonian benchmark suite are described in \[krsteski-etal-2025-towards\]. Sizes and licenses are listed in notes/T-49\_models.md. The memory use of each model on the cluster is \[TBD after T-03\].

### Benchmarks

All benchmarks are multiple choice. We converted each one into the same format (question, optional passage, list of options, index of the correct option) and used only the test splits.

| Benchmark | Origin | bg | hr | mk | sl | sr | Options |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Belebele | human translation from English | 900 | 900 | 900 | 900 | 900 | 4 |
| Belebele (ours) | machine translation from English | 900 | 900 | 900 | 900 | 900 | 4 |
| EXAMS | native school exams | 1,472 | 1,541 | 1,032 | – | 843 | 3–5 |
| INCLUDE | native academic and professional exams | 550 | 550 | 551 | – | 550 | 4 |
| Global PIQA | native, written by speakers | 100 | 100 | 100 | 100 | 100 | 2 |
| ARC or MMLU | machine translation from English | \[TBD\] | \[TBD\] | \[TBD\] | \[TBD\] | \[TBD\] | 4 |

The Belebele paper states that its questions were written in English and translated by a professional provider without machine translation, and that a second annotator checked every translation. The passages come from FLORES-200, which was also translated by people. Serbian Belebele exists only in Cyrillic, so we use Cyrillic Serbian in every benchmark. For Global PIQA we take the standard varieties (bul\_cyrl, hrv\_latn, mkd\_cyrl, slv\_latn, srp\_cyrl) and leave out the dialect sets and Latin-script Serbian. None of its 500 items in our languages was written with help from a language model.

We removed one Serbian EXAMS item because its answer key is missing. In EXAMS, 418 items have three options and 24 have five, so the chance level is not 25% everywhere. Some INCLUDE items labelled Serbian contain Croatian or Bosnian words (for example "овисе" instead of "зависе"). We keep them, since this is how the benchmark is distributed. Slovenian has no native exam set, so it takes part only in the Belebele and Global PIQA comparisons. The existing machine-translated ARC and MMLU sets are not made the same way across our languages. The Macedonian ones, for example, were translated from Serbian rather than from English \[krsteski-etal-2025-towards\]. \[TBD: we translate ARC ourselves with NLLB.\]

### Machine translation

We translated the English Belebele questions and answer options with NLLB-200 3.3B. We chose a dedicated translation model rather than one of the LLMs we evaluate, so that no evaluated model is tested on its own output. NLLB also uses the same FLORES-200 language codes as Belebele and writes Serbian in Cyrillic. Each question and each of the four options was translated as a separate sentence, with greedy decoding in half precision. Across the five languages none of the 22,500 outputs was empty. The Croatian and Slovenian outputs contain no Cyrillic, and Latin words appear in only 1–2% of the Bulgarian, Macedonian and Serbian outputs, mostly in names and abbreviations. \[Passages: whether we also translate the passages is still open. They come from FLORES-200, which NLLB was evaluated on, so a machine translation of them could be unusually good.\]

To see how often the translation changes the meaning of an item, one reader per language checks the same 30 randomly drawn items (seed 20261215) against the English and marks each item where an error makes the correct option wrong or unclear. Across the five languages, 14 of 150 items (9%) have such an error: three each in Bulgarian, Croatian, Macedonian and Serbian, and two in Slovenian. Two items fail in every language, and in both a short correct option was translated without context. In the Macedonian set, two items had the correct option itself mistranslated ("Grasshoppers" became "Комарци", mosquitoes, and "email address" became "Политичката адреса", political address), and in the third "recall" was translated as withdrawal. Many more items have smaller errors that do not change the answer: "passage" became "стих" (verse) or "одвод" (drain), and short options lost their sense when translated on their own. In a five-item test, place names were also translated ("Bordentown" became "Граничниот град") and a Russian letter appeared in Serbian output. Errors in names are a known weakness of machine translation into Slavic languages \[lohar-etal-2019-building; shimorina-etal-2019-creating\]. We keep all such errors, because they are part of what a machine-translated benchmark contains.

### Evaluation

Every benchmark goes through the same prompt and the same scoring, with no examples in the prompt. The prompt gives the passage if there is one ("P: …"), then the question ("Q: …"), then the options as "A: …", "B: …" and so on, and ends with "Answer:". We do not let the model generate text. Instead we read the probability the model gives to each option letter as the next token and take the most likely one, looking only at the letters that the item actually has. This works the same way for instruction-tuned models and for base models such as YugoGPT, which do not follow instructions.

This prompt is the format of the Belebele task in lm-evaluation-harness. To check our code, we ran Qwen2.5-0.5B-Instruct on English and Macedonian Belebele with both. Our code gave 50.1% and 30.1%, and the harness gave 50.0% and 30.0% (standard error about 1.7 points). For all 1,800 items, our code builds exactly the same prompt as the harness format. Published Belebele scores for the same model vary between papers because they use different numbers of examples and different prompts, so we compare against the harness rather than a single published number.

### Comparing rankings

For each language and each pair of benchmarks, we rank the models by accuracy and compute Spearman's rank correlation between the two rankings. A value of 1 means both benchmarks put the models in the same order. To show how certain each value is, we use a bootstrap: we draw the items of each benchmark again with replacement, keeping the same items for every model, recompute the accuracies and the correlation, repeat this 1,000 times, and report the 2.5th and 97.5th percentiles as a 95% interval. This matters most for Global PIQA, where 100 items give an accuracy that is uncertain by about 9 points either way.

The main comparison is human-translated against machine-translated Belebele in each language. Because the questions are the same, a correlation clearly below 1 there can only come from the translation. The comparisons between native benchmarks and machine-translated ARC or MMLU show how large the difference is in a setting closer to everyday practice.
