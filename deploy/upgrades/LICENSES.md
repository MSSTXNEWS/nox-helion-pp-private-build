# Лицензии моделей: справка (заход 4)

Только заметка на будущее. На выбор моделей НЕ влияет: основными остаются лучшие по качеству.
Лицензии прочитаны по метаданным/карте HF (tags + cardData, MODEL_CARD для piper) 2026-12-03. Владелец в ЕС.
"?" = не подтверждено по файлу.

## Основные модели (по качеству) и их лицензии

| Модель | Лицензия | ЕС ок? | Коммерция ок? | Выходы для обучения ок? | Источник |
|---|---|---|---|---|---|
| tencent/HY-MT1.5-7B-GGUF (перевод, основной) | Tencent HY Community (License.txt, 2025-12-30) | НЕТ (территория без ЕС/UK/Ю.Кореи) | >100M MAU нужна лицензия | НЕТ | model_map.json (заход 3, прочитан License.txt) |
| bespokelabs/Bespoke-MiniCheck-7B (факт-чек, основной) | CC-BY-NC-4.0 | да | НЕТ | ? (NC) | model_map.json (заход 3) |
| katanemo/Arch-Router-1.5B.gguf (роутер, основной) | DigitalOcean Community License (на базе Llama 3.2) | ? | только по отдельной лицензии | ? | model_map.json (заход 3) |
| Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice (TTS, основной) | Apache-2.0 | да | да | да | model_map.json / function_registry.json (заход 3) |
| F5-TTS_RUSSIAN (альтернатива) | CC-BY-NC-4.0 | да | НЕТ | ? | function_registry.json (заход 3) |

## Пермиссивные альтернативы, найденные в заходе 4 (в model_map НЕ внесены)

### Перевод
| Модель | Лицензия | ЕС | Коммерция | Выходы-для-обучения | Бенчмарк (карта) | Формат |
|---|---|---|---|---|---|---|
| Helsinki-NLP/opus-mt-ru-es | apache-2.0 | да | да | да | BLEU newstest2013 28.2, Tatoeba 49.4 | CT2: ooeoeo/opus-mt-ru-es-ct2-float16 (apache-2.0) |
| Helsinki-NLP/opus-mt-es-ru | apache-2.0 | да | да | да | newstest2013 23.4, Tatoeba 47.0 | CT2: ooeoeo/opus-mt-es-ru-ct2-float16 (apache-2.0) |
| Helsinki-NLP/opus-mt-ru-en | cc-by-4.0 | да | да | да | newstest2019 31.4, Tatoeba 61.1 | PyTorch/Marian |
| Helsinki-NLP/opus-mt-en-ru | apache-2.0 | да | да | да | newstest2019 27.1, Tatoeba 48.4 | PyTorch/Marian |
| Helsinki-NLP/opus-mt-es-en | apache-2.0 | да | да | да | newstest2013 35.3, Tatoeba 59.6 | PyTorch/Marian |
| Helsinki-NLP/opus-mt-en-es | apache-2.0 | да | да | да | newstest2013 35.0, Tatoeba 54.9 | PyTorch/Marian |
| google/madlad400-3b-mt | apache-2.0 | да | да | да | числа только на картинках карты / arXiv 2309.04662 [ПРОВЕРИТЬ] | safetensors + model-q4k.gguf в репо (формат candle; совместимость с llama.cpp НЕ проверена); CT2 есть только avans06/madlad400-7b-mt-bt-ct2-int8_float16 |
| utter-project/EuroLLM-9B-Instruct | apache-2.0 | да | да | да | ru, es, en в списке языков; чисел перевода в тексте карты нет; карта пишет, что репо gated | GGUF: bartowski/EuroLLM-9B-Instruct-GGUF (apache-2.0, Q4_K_M 5.58 GB) |

Не пермиссивные (проверено): facebook/nllb-200-distilled-600M = cc-by-nc-4.0; Unbabel/TowerInstruct-7B-v0.2 = cc-by-nc-4.0.
Seamless не проверялся.

### Факт-чек
| Модель | Лицензия | Заметки |
|---|---|---|
| lytang/MiniCheck-Flan-T5-Large | MIT (тег) | en-only; "+4-10% abs над спец-фактчекерами, на уровне GPT-4" (текст карты, график картинкой) |
| lytang/MiniCheck-DeBERTa-v3-Large, MiniCheck-RoBERTa-Large | MIT | |
| GGUF Flan-T5: Linuss4880/MiniCheck-Flan-T5-Large-Q4_K_M-GGUF и Q8_0, nvhf/...-Q6_K-GGUF | MIT (теги) | работоспособность в llama.cpp НЕ проверена |
| FamiliarTools/MiniCheck-Flan-T5-Large-onnx | MIT | ONNX |
Bespoke-MiniCheck-7B (тег лицензии в API не найден; по заходу 3 CC-BY-NC-4.0) качественнее, остаётся основным.

### Роутер
Пермиссивного Apache/MIT-аналога Arch-Router на HF не искал; вывод заходов 3-4: Arch-Router остаётся. Если лицензия станет важна: Qwen3-1.7B/4B (Apache-2.0) + политики или эвристика. [НЕ ПРОВЕРЕНО в заходе 4]

### RU-TTS (rhasspy/piper-voices, репо license:mit; лицензия данных по MODEL_CARD каждого голоса)
| Голос ru_RU | Лицензия данных | Коммерция |
|---|---|---|
| denis/medium | CC0 (OHF-Voice/voice-datasets) | да |
| ruslan/medium | CC-BY-NC-SA-4.0 (корпус Ruslan) | НЕТ |
| irina/medium | не указана (датасет RHVoice) | ? |
| dmitri | не проверялся | ? |
Silero не проверялся. По качеству piper denis/medium с Qwen3-TTS и F5-TTS_RUSSIAN не сравнивался.
