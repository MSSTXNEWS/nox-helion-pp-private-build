# NOX · модели, файлы и точки вызова

Постоянные ссылки указывают на конкретную ревизию. Размеры приведены в байтах. Три набора в папке `models/micro` дополняют два загрузчика нейросетей и уже выбранный держатель. Действующие веса корпуса NOX и истории владельца в поставку не входят.

## Установка в тестовое окружение

Для двух необязательных нейросетей проверенная конфигурация CPU — `onnxruntime==1.32.0`, `tokenizers==0.23.3`, NumPy. Выполнять в отдельном окружении проекта. Сетевые операции выполняются только при явном запуске установщика. При отсутствии файла чат сохраняет доступные возможности. Задать `NOX_ROOT` для своего тестового экземпляра. Из корня полной рабочей копии:

```sh
python deploy/razum/install_micro_models.py
python deploy/razum/micro_neural.py --install
python deploy/razum/micro_nli.py --install
```

Для автономной проверки извлечённого архива — `python package_smoke.py`. Ревизия, источник, права и хэши распространяемых словарей и голосовой модели указаны также в [уведомлении правообладателей](MICRO_ASSETS_NOTICE.md).

## Что обучается внутри NOX

[Night preference](night_preference.py) — собственная малая модель предпочтений NOX. Её стартовое состояние задаёт код. После оценок владельца локально меняются параметры модели и прогноз для трёх вариантов. [Ночная студия](night_studio.py) использует этот прогноз при создании HTML. Адрес скачивания сторонних весов для этой модели не нужен. Выбор, оценка и пересчёт воспроизводятся из локальных данных. [Creative choice](creative_choice.py) дополнительно хранит примеры творческого выбора и успешной арифметики; [точный вычислитель](reasoning.py) проверяет численные доли.


## Держатель памяти · Qwen2.5-14B-Instruct-1M, Q4_K_M

Одна выбранная в карте модель объединяет допущенную память, задачу и сигналы. Возвращает выбор маршрута, краткое обоснование и ID источников.

**Поставка и проверка.** Класс disk в карте, stream_ok=false. Размер и SHA из LFS-метаданных издателя. Для этой поставки проверены карта и маршрут с двойником. Реальное окно, KV и скорость на K1 предстоит измерить.

**Ревизия издателя** `f9f82825ed669910c9083619190a2931eec1c980`.

**Вход в код NOX.** [карта моделей](../model_map.json) · [supercontext.ask_holder, consult](supercontext.py) · [holder_probe.check](holder_probe.py).

| Файл | Байт | SHA-256 | Скачать |
|---|---:|---|---|
| `Qwen2.5-14B-Instruct-1M-Q4_K_M.gguf` | 8988110912 | `a1a0fa3e2c3f9d63f9202af9172cffbc0b519801dff740fffd39f6a063a731ef` | [Файл у издателя](https://huggingface.co/bartowski/Qwen2.5-14B-Instruct-1M-GGUF/resolve/f9f82825ed669910c9083619190a2931eec1c980/Qwen2.5-14B-Instruct-1M-Q4_K_M.gguf) |

## Независимый советник · Qwen3.5-4B, Q4_K_M

Постобученная модель-кандидат получает вывод держателя и короткие выдержки для повторной проверки. Отдельный режим thinking; вывод advisory с ID источников.

**Поставка и проверка.** Каталог издателя и заголовок GGUF проверены, полный файл и K1 не тестировались. Лицензия весов Apache-2.0. Установку имеет смысл оценивать по SCX-REV-02.

**Ревизия издателя** `e87f176479d0855a907a41277aca2f8ee7a09523`.

**Вход в код NOX.** [адаптер reasoning_review.review](reasoning_review.py) · [реестр и протокол сравнения](reasoning_model.json).

| Файл | Байт | SHA-256 | Скачать |
|---|---:|---|---|
| `Qwen3.5-4B-Q4_K_M.gguf` | 2740937888 | `00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4` | [Файл у издателя](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/e87f176479d0855a907a41277aca2f8ee7a09523/Qwen3.5-4B-Q4_K_M.gguf) |

## Тональность · ruBERT-tiny, INT8

Учитывает короткое прямое высказывание владельца по-русски. Три выходных оценки sigmoid; итог ограничивает фильтр авторства.

**Поставка и проверка.** Стенд, реальные веса CPU. У карточек исходной модели и экспорта не указана лицензия на веса. Пакет включает проверяющий загрузчик; бинарный вес и токенизатор получает владелец у издателя.

**Ревизия издателя** `822213a162cb33e1ed632625a4433d327f0d6e10`.

**Вход в код NOX.** [micro_neural.observe_sentiment](micro_neural.py) · [micro_signals.observe_text](micro_signals.py).

| Файл | Байт | SHA-256 | Скачать |
|---|---:|---|---|
| `config.json` | 968 | `c21aa739ce6de22492af7131cdd900c999b0fc859800ac4cbd957ee373d01ee5` | [Файл у издателя](https://huggingface.co/onnx-community/rubert-tiny-sentiment-balanced-ONNX/resolve/822213a162cb33e1ed632625a4433d327f0d6e10/config.json) |
| `tokenizer.json` | 705727 | `064a132db204e46351abb4c3acb9da22fc4a837390be3b87877e79212e10dffa` | [Файл у издателя](https://huggingface.co/onnx-community/rubert-tiny-sentiment-balanced-ONNX/resolve/822213a162cb33e1ed632625a4433d327f0d6e10/tokenizer.json) |
| `onnx/model_int8.onnx` | 11965912 | `a824418c57cca8ee64b6ed883d8c2623a5fb3e9b62ea714490b7aab85b60ab8a` | [Файл у издателя](https://huggingface.co/onnx-community/rubert-tiny-sentiment-balanced-ONNX/resolve/822213a162cb33e1ed632625a4433d327f0d6e10/onnx/model_int8.onnx) |

## Логическое следование · ruBERT-tiny bilingual NLI, FP32

Проверяет направленную пару «источник → утверждение», две метки entailment и not_entailment. В этой сборке вход допущен для русского. Проверка чисел и межъязыковых пар вынесена за его пределы.

**Поставка и проверка.** Стенд, реальные веса CPU. Лицензия весов в карточке не указана. Пакет содержит проверяющий загрузчик. Сырые высокие оценки могут быть ошибочны при смене ролей.

**Ревизия издателя** `7af4923a3c2c4b6ffc633dbc37e0a2009337f4e2`.

**Вход в код NOX.** [micro_nli.check_pair](micro_nli.py) · [holder_checks.check](holder_checks.py).

| Файл | Байт | SHA-256 | Скачать |
|---|---:|---|---|
| `model.onnx` | 47219789 | `aeb85d1b156a0a206e7fa9d2f7bc483330e1b88775969c3ee4ef89ccf5b2b94a` | [Файл у издателя](https://huggingface.co/Stepami/rubert-tiny-bilingual-nli-onnx/resolve/7af4923a3c2c4b6ffc633dbc37e0a2009337f4e2/model.onnx) |
| `tokenizer.json` | 468145 | `b177f8e2180f8c6e966217bafa371a76523c1d079a1a83e089ffcb2296845231` | [Файл у издателя](https://huggingface.co/Stepami/rubert-tiny-bilingual-nli-onnx/resolve/7af4923a3c2c4b6ffc633dbc37e0a2009337f4e2/tokenizer.json) |
| `config.json` | 875 | `65c3373895526af377152c0a3edea1d2eb8119ca359934e61a019027d68fbd0d` | [Файл у издателя](https://huggingface.co/Stepami/rubert-tiny-bilingual-nli-onnx/resolve/7af4923a3c2c4b6ffc633dbc37e0a2009337f4e2/config.json) |

## Поиск по смыслу · multilingual-E5-small INT8

Многоязычные эмбеддинги ранжируют разрешённые записи памяти.

**Поставка и проверка.** Реальные закреплённые файлы проверены и запущены на CPU. Результаты и критерии в CPU_EXECUTION.md.

**Ревизия издателя** `761b726dd34fb83930e26aab4e9ac3899aa1fa78`.

**Вход в код NOX.** [cpu_recall.rank](cpu_recall.py) · [recall_order.rank](recall_order.py).

| Файл | Байт | SHA-256 | Скачать |
|---|---:|---|---|
| `onnx/model_int8.onnx` | 118054593 | `4d24e2bc01a447951524466ef533e52944bf48509e6552810bcee1a2711cb02c` | [Файл у издателя](https://huggingface.co/Xenova/multilingual-e5-small/resolve/761b726dd34fb83930e26aab4e9ac3899aa1fa78/onnx/model_int8.onnx) |
| `tokenizer.json` | 17082730 | `0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39` | [Файл у издателя](https://huggingface.co/Xenova/multilingual-e5-small/resolve/761b726dd34fb83930e26aab4e9ac3899aa1fa78/tokenizer.json) |
| `config.json` | 658 | `cb99455288675345e1a4f411438d5d0adbba5fbd3a67ea4fb03c015433b996c1` | [Файл у издателя](https://huggingface.co/Xenova/multilingual-e5-small/resolve/761b726dd34fb83930e26aab4e9ac3899aa1fa78/config.json) |

## Вторая оценка памяти · mMARCO MiniLM QUINT8 AVX2

Кросс-энкодер сортирует ограниченный список исходных фрагментов.

**Поставка и проверка.** Реальные закреплённые файлы проверены и запущены на CPU. Результаты и критерии в CPU_EXECUTION.md.

**Ревизия издателя** `1427fd652930e4ba29e8149678df786c240d8825`.

**Вход в код NOX.** [cpu_rerank.rerank](cpu_rerank.py) · [recall_order.rank](recall_order.py).

| Файл | Байт | SHA-256 | Скачать |
|---|---:|---|---|
| `config.json` | 891 | `cc2cfe51aa3fd759d21d21acf5dfd6994aa67a3c9210636d22e143699d336c77` | [Файл у издателя](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1/resolve/1427fd652930e4ba29e8149678df786c240d8825/config.json) |
| `tokenizer.json` | 17082660 | `62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626` | [Файл у издателя](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1/resolve/1427fd652930e4ba29e8149678df786c240d8825/tokenizer.json) |
| `onnx/model_quint8_avx2.onnx` | 118620016 | `6c2513767fb63d008a4377bef7a7a3555433d9436342bb53e35a3a72ffc52d4b` | [Файл у издателя](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1/resolve/1427fd652930e4ba29e8149678df786c240d8825/onnx/model_quint8_avx2.onnx) |

## Генератор черновых идей · Qwen3.5-0.8B Q4_K_M

Две идеи по явному творческому запросу. Держатель оценивает предложения.

**Поставка и проверка.** Проверены закреплённые LFS-метаданные издателя. Приёмка CPU-генерации на NOX ожидает результата.

**Ревизия издателя** `6ab461498e2023f6e3c1baea90a8f0fe38ab64d0`.

**Вход в код NOX.** [cpu_ideas.propose](cpu_ideas.py).

| Файл | Байт | SHA-256 | Скачать |
|---|---:|---|---|
| `Qwen3.5-0.8B-Q4_K_M.gguf` | 532517120 | `bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517` | [Файл у издателя](https://huggingface.co/unsloth/Qwen3.5-0.8B-GGUF/resolve/6ab461498e2023f6e3c1baea90a8f0fe38ab64d0/Qwen3.5-0.8B-Q4_K_M.gguf) |

## PolSentiLex

Русский словарь эмоциональной окраски при подтверждённом авторстве высказывания.

**Поставка и проверка.** Включены в ZIP. Размер, SHA и живое выполнение проверены. O. Koltsova, S. Alexeeva, S. Pashakhin, S. Koltsov; HSE SCILA (see project citation). Лицензия CC-BY-4.0.

**Ревизия издателя** `2bbd23a917871f7797c255d918e673c15ab91cf4`.

**Вход в код NOX.** [micro_signals.observe_text](micro_signals.py).

| Файл | Байт | SHA-256 | Скачать |
|---|---:|---|---|
| `pol_ru.csv` | 577622 | `0b476e467938b5c1a3ea0908ae0427a37073b336b3e3387816df2c6ceb1decee` | [Файл у издателя](https://raw.githubusercontent.com/hse-scila/PolSentiLex/2bbd23a917871f7797c255d918e673c15ab91cf4/PolSentiLex-raw.csv) |
| `pol_license.txt` | 18650 | `7e7170e3cebf88a9f60c7b8421418323c09304da1af4d5e90f4da1dc1c8a2661` | [Файл у издателя](https://raw.githubusercontent.com/hse-scila/PolSentiLex/2bbd23a917871f7797c255d918e673c15ab91cf4/LICENSE) |

## ML-SentiCon

Испанский словарь эмоциональной окраски с явной атрибуцией и обработкой неопределённости.

**Поставка и проверка.** Включены в ZIP. Размер, SHA и живое выполнение проверены. Fermín L. Cruz, José A. Troyano, Beatriz Pontes, F. Javier Ortega; Copyright (c) 2022 ITALIC-US. Лицензия MIT.

**Ревизия издателя** `59df28942e2f366dde7d4f9d6454648b69054dff`.

**Вход в код NOX.** [micro_signals.observe_text](micro_signals.py).

| Файл | Байт | SHA-256 | Скачать |
|---|---:|---|---|
| `senticon.es.xml` | 718579 | `3368dd643bcaec48fbe35bc8e642181f3f2e2a4655abf3fb95fb2ab202629043` | [Файл у издателя](https://raw.githubusercontent.com/ITALIC-US/ML-Senticon/59df28942e2f366dde7d4f9d6454648b69054dff/senticon.es.xml) |
| `es_license.txt` | 1066 | `26ac3ffa4b592967fbe116b859706a1914ba125e36cd9b1a7d21aee76c1cc2d8` | [Файл у издателя](https://raw.githubusercontent.com/ITALIC-US/ML-Senticon/59df28942e2f366dde7d4f9d6454648b69054dff/LICENSE) |

## Silero VAD 16 kHz opset 15

Отделяет звучащую речь от тишины при 16 кГц. Собирает PCM-вход разной длины в нужные ONNX окна.

**Поставка и проверка.** Включены в ZIP. Размер, SHA и живое выполнение проверены. Silero Team. Лицензия MIT.

**Ревизия издателя** `446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4`.

**Вход в код NOX.** [voice.make_vad и Duplex](../studii/voice.py) · [voice_ext.BlockAssembler](../studii/voice_ext.py).

| Файл | Байт | SHA-256 | Скачать |
|---|---:|---|---|
| `silero_vad_16k_op15.onnx` | 1250932 | `59892301a48e373121ff29ef512598b4e5ff7ebba1a461e05d490fb3c21b354b` | [Файл у издателя](https://raw.githubusercontent.com/snakers4/silero-vad/446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4/src/silero_vad/data/silero_vad_16k_op15.onnx) |
| `vad_license.txt` | 1075 | `2e63e9a38b6e8fc0c7bc37ce174caca1862870856c6daf5697cfb785e925520b` | [Файл у издателя](https://raw.githubusercontent.com/snakers4/silero-vad/446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4/LICENSE) |
