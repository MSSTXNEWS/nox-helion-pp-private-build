# NOX · ночной план (через GitHub, без ssh)

## Механизм (прочитан из `deploy/nox_control_poll.py`)
- Ветка `ops-activate`; клон на сервере `/workspace/nox/control_repo`; каждый проход: `git fetch --depth 1` + `reset --hard origin/ops-activate`. Каденс ~30с по README (в самом .py цикла нет — его даёт служба `nox_control_poll`; **не проверено**).
- Берёт `glob(control_repo/control/slot*.cmd)` (НЕ рекурсивно, верхней границы N нет; README говорит 1..10, но glob шире). Слоты 1-10 заняты (slot4 = очередь саморабота; slot10 = обратный канал отчётов).
- Выполняет `bash -lc "cd /workspace/nox && <текст слота>"`, **синхронно**, таймаут 900с на слот. Таймаут = исключение -> поллер падает и хеши не сохраняются (поэтому все наши слоты только запускают фон и возвращаются за секунды).
- Дедуп: sha256[:16] текста слота в `/workspace/nox/state/control_hashes.json`. Слот исполняется **один раз на каждое изменение текста**, не каждый проход (хеш пишется в конце прохода). Повтор = изменить текст (метка rev).
- Отчёт: `/workspace/nox/control_reports/slotN.txt` = заголовок + stdout (последние 6000 символов; stderr теряется). slot10 копирует control_reports на GitHub.
- Следствие: «HOLD и перепроверка на следующем проходе» самим поллером невозможна, поэтому ожидание сделано внутри фонового оркестратора (опрос раз в 60с).

## Что создано
| Файл | Роль |
|---|---|
| `control/slot11.cmd` | запускает `deploy/night/nox_overnight.sh` фоном (копия в `state/overnight/runner_<ts>.sh`, `nohup setsid`), возвращается сразу |
| `control/slot12.cmd` | статус только чтением (health, сентинелы, хвост отчёта) |
| `deploy/night/nox_overnight.sh` | оркестратор S1-S4: flock (один экземпляр), сентинелы `state/overnight/done/<s>.{ok,fail,skip}`, лимит 12ч, ничего не удаляет |
| `control/approved/*` | припаркованные A1-A5 (поллер их не видит) |

## Порядок и гарды
1. **S1 каскад**: `deploy/fix_cascade_reliable.sh` (актуальный каскад: совет = локальные llm7 разных семейств через шлюз :8793 с d>=2, внешние старшие только d>=3, декомпозиция всегда; рестарт только мозга :8790 с `fuser -k 8790`) -> `deploy/serve_web_8080.sh` (веб-адаптер :8080, ветка web-live как и у вотчдога). Самотест depth 2/3 из `logs/fix_cascade_reliable.txt` + свой depth=0 (path/СОВЕТ/СТАРШИЕ) в отчёт. Проверка, что pid тела :8104 не изменились. До 2 попыток. Ночью закреплено `NOX_STREAM=0`.
2. **S2** `load_all_models.sh` (ищется в `deploy/` и `deploy/*/`): гард «файл есть» иначе `HOLD waiting for load_all_models.sh`; статический скан (rm -r, kill тела, llama-swap, TRAIN_OK, enable_training, git push) — совпало = HOLD; запуск с `CUDA_VISIBLE_DEVICES=""` (CPU/RAM), таймаут 2ч.
3. **S3** `selfwork_load_night.sh` (идемпотентен, уже в ветке; бэкапит очередь, дубли по id пропускает, ставит `nox_selfwork` при необходимости). Стартует после S2 или через 30 мин ожидания S2.
4. **S4** `integrate_features_P0.sh`: гарды «файл есть» + скан + в скрипте должно быть слово `stag*`; запуск только с `NOX_STAGING=1 NOX_APPLY=0 NOX_APPLIED=false NOX_STAGING_ROOT=/workspace/nox/state/staging/features_P0`; сверка HEAD `webserve` до/после.
Идемпотентность/повтор: сентинелы + flock; перезапуск = новый текст slot11 (rev).

## Ждёт Создателя (припарковано; триггер = одна строка)
Шаблон: `git mv control/approved/<файл> control/slotNN.cmd && git commit -m approve && git push origin ops-activate`
| # | Что | Файл -> слот |
|---|---|---|
| A1 | живой веб -> `web-live-redesign` (ветки в репо пока НЕТ -> HOLD) | `A1_web_live_redesign.cmd` -> slot21 |
| A2 | `NOX_PAR_ADV=1` (в коде мозга флага пока нет -> HOLD) | `A2_enable_par_adv.cmd` -> slot22 |
| A3 | стриминг `NOX_STREAM=1` (мозг + веб) | `A3_enable_streaming.cmd` -> slot23 |
| A4 | правка/рестарт llama-swap (заглушка, ничего не делает) | `A4_llama_swap_edit.cmd` -> slot24 |
| A5 | реальный запуск integrate_features_P0 вне staging (нужен `done/s4.ok`) | `A5_integrate_features_P0_real.cmd` -> slot25 |

## Где читать результат
`/workspace/nox/control_reports/overnight.txt` (основной), `slot11.txt`/`slot12.txt`, логи `logs/overnight_s*_*.log`, `logs/fix_cascade_reliable.txt`, сентинелы `state/overnight/done/`; копия на GitHub — через slot10 (`server-reports`).

## Допущения / не проверено
Каденс поллера и реальный интерфейс `load_all_models.sh`/`integrate_features_P0.sh` (их пушит другой агент) не проверены; env для S2/S4 — защитные. Рестарт каскада подтягивает свежий код мозга из репо (cp razum/*.py) — как и все штатные лаунчеры.
