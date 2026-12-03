# Third-party resources supplied with NOX

The three data files listed below are unmodified upstream bytes. The NOX adapter reads them locally. Full license texts accompany the files. Revision IDs, original download URLs, SHA-256 digests and byte lengths are in `micro_models.json`.

| Distributed filename | Resource, attribution and source | License file |
|---|---|---|
| pol_ru.csv | PolSentiLex, HSE SCILA and LINIS contributors. O. Koltsova, S. Alexeeva, S. Pashakhin, S. Koltsov (2020), *PolSentiLex: Sentiment Detection in Socio-Political Discussions on Russian Social Media*. [Project](https://github.com/hse-scila/PolSentiLex/tree/2bbd23a917871f7797c255d918e673c15ab91cf4) · [Publication](https://doi.org/10.1007/978-3-030-59082-6_1). Original filename `PolSentiLex-raw.csv`. | pol_license.txt · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| senticon.es.xml | ML-SentiCon. Copyright (c) 2022 ITALIC-US. F. L. Cruz, J. A. Troyano, B. Pontes, F. J. Ortega (2014), *Building layered, multilingual sentiment lexicons at synset and lemma levels*. [Project](https://github.com/ITALIC-US/ML-Senticon/tree/59df28942e2f366dde7d4f9d6454648b69054dff). | es_license.txt · MIT |
| silero_vad_16k_op15.onnx | Silero VAD. Copyright (c) 2020-present Silero Team. [Project](https://github.com/snakers4/silero-vad/tree/446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4). | vad_license.txt · MIT |

The optional ONNX conversion of cointegrated's RU sentiment model is separately downloadable with `micro_neural.py --install`. Its weights and tokenizer are not included in this package. The upstream Silero test recording is used only in local evaluation and is not included.
