# NOX HELION — ЗАБЫТОЕ: свод (docs/NOX_FORGOTTEN_SWEEP.md)

Снимок: 2026-12-04. Свод сделан по канону Google Диска и коду репозитория (`ops-activate`). Сервер недоступен: всё ниже проверено по коду, моделированием (мок-мозг + настоящий адаптер + настоящая ветка редизайна) и по HF API; **на настоящем сервере ничего не запускалось**.

## 0. Что прочитано (канон первым)

| Источник | Статус |
|---|---|
| Канон v10 «Дополнение сессии 03.12 (вечер)» (`1qijJplG…`) | прочитан целиком (18 разделов) |
| Реестр реализации канона v6.1 (`1hy2qoKk…`) | прочитан (лист «Untitled» 677 строк — образец 31 строка + лист T-52 2026-12-01) |
| Единая концепция и канон v10 (`1Bo3BX0j…`, 1,45 млн знаков) | прочитаны структура (571 заголовок) и разделы «Ядро NOX, модели и исполнение» (банк ролей, подсистемы C01–C08, допуск ускорителя); остальное (NX10-S01…S27, веб-каталог 540 позиций, 89 идей) **не читано построчно** |
| V29.3 веб-канон (`NOX_WEB_WOW_MASTER_UPGRADE_V29_3_TO_NEXT.md`, `NOX_HELION_WEB_V29_3_FROZEN_*.zip`) | найдены на Диске, **не читаны** — совместимость редизайна с замороженным V29.3 не проверена |
| «5 миров» | по названию на Диске **не найден** (в реестре есть карта миров MENU10 W01–W10 `world_map_menu10.json` — это серверный файл K1, не в репо) |
| Репо: `docs/NOX_DOWNLOAD_MAP.md`, `NOX_FEATURE_CATALOG.md`, `NOX_NIGHT_BACKLOG.md`, `NOX_OVERNIGHT_PLAN.md`, `deploy/*` | прочитаны. `REZONANS_REDESIGN_NOTES.md` в репо **нет** |

Оговорка: пункты «нет в репо» ниже могут существовать в коде на сервере K1 (`canon/`, `mods/`, `nox_organism/` — их в репозитории нет).

## 1. Забыто из чата (проверка по репо)

| Тема | Факт до свода | Сделано |
|---|---|---|
| 7 моделей MX-7 (siglip2, CompassVerifier, FLUX.2-klein-4B, Chatterbox, TabICL, gliner2.5, llmlingua-2) | были **только** в `download_mx_models.sh`; в `model_map.json`, `load_all_models`, `NOX_DOWNLOAD_MAP.md` — **нет** | все 7 добавлены в карту (repo проверены HF API, не gated); 5 CPU-моделей + CompassVerifier-веса в авто-прогон, FLUX.2-klein — тир Создателя |
| Критик CompassVerifier | `smart_chat._verify()` читает `NOX_CRITIC_URL` (есть); `mx_compassverifier_critic.py` — СТАБ, ничем не запускался, весов в пути загрузки не было | веса теперь в карте; сервис — шаг s8 `nox_full_enable.sh`, **opt-in** `NOX_ENABLE_CRITIC=1` (CPU fp32 ~13 ГБ ОЗУ, нужно >=20 ГБ свободно) |
| NX10-PERF (14 задач) | списка «14 PERF» в репо нет (UNVERIFIED состав). В коде есть PERF-02 стрим, PERF-03 отмена по id, PERF-04 классификация ошибок `enable_thinking`; `nox_boost.pmap`; saturate-stop (ARC-09) | **добавлено:** `NOX_PAR_ADV` в `smart_chat.py`, `cache_prompt` (KV-повтор префикса) в `common.ask`. **Осталось:** `--cache-reuse`/`--slot-save-path`/правка llama-swap (A4, Создатель), EAGLE/ik_llama.cpp/LiteLLM из каталога P1-P2 |
| NX10-ARC (14 задач) | `canon_tasks/nx10_arc_audit.json`: все PROPOSED/HOLD; в коде только ARC-09 (saturate-stop) и части ARC-08/01 | реализации нет (дорожная карта). P1: ARC-01 единый объект состояния, 04 память с пересчётом, 08 независимые методы проверки, 10 контракт модели, 11 CPU-служба длинных намерений. HOLD-training: ARC-07, 13, 14 |
| 13 карточек характера | `canon_tasks/character_tasks.json` — 15 записей: done 6 (GAP-A, GAP-B, S37, S54, S15, S18), partial 8 (S41, S50, S32, S55, S62, S71, SCX-MEM-04, SCX-RTE-01), hold 1 (SMX-03). Код: `razum/self_character.py`, `self_*.py` | число «13» с файлом не сходится (15); живая проверка на K1/людях — HOLD, не заявляется |
| `illustrate.py` (edc6b8c, NOX_ILLUSTRATE) | **есть**: `deploy/razum/illustrate.py`, вызывается в `smart_chat.chat()` при d>=1 | в мастер-скрипте шаг s7 (самопроверка), флаг `NOX_ILLUSTRATE=1` задан явно |
| Роли HOLD: body_mtp, prm, vision_reward | body-mtp 22,7 ГБ (GPU-тир); math-prm 15,3 ГБ и skywork-vl-reward 16,6 ГБ (HEAVY) | **canon-blocked / ждут Создателя**: тело держит ~22 ГБ, свободно ~14,6 ГБ; замена тела на MTP — решение Создателя |
| 6 VRAM-тяжёлых (skywork-reward-8B, math-prm, bespoke-minicheck-7b, lynx-8b, skywork-vl-reward, body-mtp) | в тирах HEAVY/GPU_TIER | **не тронуты**, авто-прогон их не качает (проверено `--plan`); качаются только при `NOX_LOAD_HEAVY=1`/`NOX_LOAD_GPU_TIER=1` по слову Создателя |

## 2. Забыто из канона (пробелы сборки)

Модели банка (канон v10 «Роли в банке моделей», допол. 03.12): **ACE-Step-1.5** (звук, §3) — добавлен, тир Создателя; **gpt-oss-120b** (глубокое рассуждение) — добавлен, GPU-тир, ~63 ГБ, не авто; **protectai-rejection** (проверка утверждений) — добавлен, CPU; **DUSHA** (эмоции по речи) — repo не подтверждён, не добавлен; RouteLLM-/Promptist-класс закрыты arch-router-1.5b и query-expander-1.7b.

Код/функции (по реестру v6.1 и допол. 03.12; поиск по репо без совпадений): Graphiti и цитаты `[m:id]` (ГЛ5-1); RECALL_BEFORE_RESPONSE + UNKNOWN (ГЛ5-2); фазы сна NREM/REM (ГЛ5-3); control vectors `human_voice`/`ai_mind_voice` (ГЛ3-2); режимы Человек/Разум (ГЛ3-1); ECE <= 0,1 (зонд K1: 0,209) (ГЛ6-3); `self_now` в префиксе чата (ГЛ6-1); решение Redis/arq (ГЛ2-2); красная-команда/защитник в юр-студии (допол. §6: в `studii/legal*.py` нет); код-студия «vibe-ship» (§10); профили консилиума 3x1/3x5/5x7/5x12/5x20 с картой волн (§7; в репо есть `council_run.py`, планировщик :8777, но профилей MEGA PRO нет). Операционно: поле `proxy:` в llama-swap (§11) — правка A4, Создатель.

Каждый пункт — задача для selfwork-очереди/Создателя, а не для ночного мастер-скрипта (это не загрузки).

## 3. Что изменено в коде

- `deploy/model_map.json` +10 записей (92); `load_all_models.py`: тиры/размеры/роли, `include` как список `a|b|c`; `download_all.py`: тот же разбор `include`.
- `deploy/razum/smart_chat.py`: `NOX_PAR_ADV=1` — при d>=2 тело и разложение идут одновременно; при d3 локальный совет и старшие стартуют одним веером (старшие и раньше только d3). Выкл по умолчанию в коде; мастер-скрипт включает. Проверено стабами: 0,80 с против 1,21 с (3 локальных + 2 старших). Побочный эффект: при PAR_ADV старшие вызываются и при насыщении совета (расход внешних лимитов).
- `deploy/razum/common.py`: `cache_prompt: true` в запросах к локальным llama-server (`NOX_KV_REUSE=0` выключает). Внешние/шлюз `senior_ask` не затронуты (строгие API).
- `deploy/serve_web_8080.sh`: порт/ветка/папка из env (`NOX_WEB_PORT`, `NOX_WEB_BRANCH`, `NOX_WEB_DIR`) и файла `state/web_branch`; значения по умолчанию = прежнее поведение (web-live, webserve, 8080).
- Новое: `deploy/nox_full_enable.sh`, `deploy/web_smoke.py`, `control/approved/A6_full_enable.cmd`.

Передача данных между моделями «структурой, а не текстом» через шлюз :8793 в этом проходе **не реализована** (в коде нет такого протокола; безопасной минимальной правки не нашлось).

## 4. Мастер-скрипт `deploy/nox_full_enable.sh`

Идемпотентен, flock (один экземпляр), сентинелы `state/full_enable/run_<ts>/done/<шаг>.{ok,fail,skip,held}`, отчёт `control_reports/full_enable.txt`, дедлайн 6 ч, не убивает тело :8104 (pid-снимки до/после), каждый шаг терпит отсутствие зависимостей (skip/held + лог). Режим `--dry`.

| Шаг | Что делает |
|---|---|
| s0 | preflight: диск/ОЗУ/pid тела, бэкап `nox_env.json` и `web_branch`, файл `ROLLBACK.txt` |
| s1 | флаги -> `state/nox_env.json` (персист) и в env рестарта |
| s2 | ждёт конец S1 ночной цепочки slot11 (до 25 мин); `fix_cascade_reliable.sh` (decomp всегда; локальный совет :8793 с d>=2; старшие d3) + `serve_web_8080.sh`; ждёт /health :8790 и :8080 |
| s3 | веб-редизайн (ниже) |
| s4 | `load_all_models.sh` **в фоне** (CPU/RAM, `CUDA_VISIBLE_DEVICES=""`, LOAD_HEAVY=0) |
| s5 | `selfwork_load_night.sh` |
| s6 | `integrate_features_P0.sh` только STAGING (applied=false), проверка что HEAD веба не изменился |
| s7 | `night/nox_night_probe.sh illustrate` + пробный ход d=1 (illustrated, mermaid) |
| s8 | критик CompassVerifier — только `NOX_ENABLE_CRITIC=1` |
| s9 | ждёт фоновую загрузку моделей, итог, проверка pid тела |

Флаги (по умолчанию «вау» включён; значение 0 выключает): `NOX_ENABLE_STREAMING=1`, `NOX_PAR_ADV=1`, `NOX_ACCEL=1` (PARALLEL, KV_REUSE, SATURATE_STOP, дедлайны COUNCIL 40 / SENIOR 12 / DECOMP 30 / SVOD_GRACE 15), `NOX_ILLUSTRATE=1`, `NOX_ENABLE_REDESIGN=1`. Всегда выключены по умолчанию: `NOX_LOAD_HEAVY=0` (тир Создателя), `NOX_ENABLE_CRITIC=0`. Обучение скрипт не трогает (`TRAIN_OK`/`enable_training` не упоминаются).

### Веб: staging, смок-тест, переключение, откат

1. Выбор: `git ls-remote` ветки `web-live-redesign`, tip должен начинаться с `NOX_REDESIGN_SHA` (по умолч. `8ddea9c`), иначе HOLD (неутверждённый код не выкатывается).
2. Staging: `serve_web_8080.sh` с `NOX_WEB_PORT=8081 NOX_WEB_BRANCH=web-live-redesign NOX_WEB_DIR=webserve_redesign` — отдельная папка и порт, живой :8080 и `webserve` не тронуты.
3. Смок `web_smoke.py` (настоящий мозг через адаптер): `/` 200 и не пустая оболочка; все локальные assets 200; `/v7/health`; **реальный `/api/turn`** (NDJSON, непустой delta, done=ok); тот же ход на живом :8080 как baseline (если он сам не отвечает — мозг лежит, переключение запрещено); браузерная проверка рендера (ввод сообщения, ответ в DOM, нет JS-ошибок) — если на сервере есть playwright+chromium, иначе «skipped» (на этом шаге без браузера рендер подтверждён только по протоколу; `--require-browser` ужесточает).
4. PASS -> в `state/web_branch` пишется `web-live-redesign`, живой адаптер перезапускается на нём, повторный смок на :8080. FAIL на любом шаге -> живой веб не меняется; staging-процесс убивается (только `nox_web8081.py`).
5. Откат: после переключения смок упал -> автоматически `echo web-live > state/web_branch` + перезапуск `serve_web_8080.sh`. Ручной откат — `ROLLBACK.txt` в папке запуска. Ничего не удаляется (старая `webserve` остаётся). Повторный запуск при уже живом редизайне только перепроверяет смоком; откат, только если мозг при этом отвечает (иначе HOLD: нечего откатывать).

Проверено на моделировании: PASS -> переключение -> повторный запуск; брак ответа мозга -> откат; мозг лежит -> HOLD без отката; staging на реальной ветке 8ddea9c.

## 5. Автозапуск через GitHub

`control/approved/A6_full_enable.cmd` — **припаркован**, поллер его не видит. Включение: `git mv control/approved/A6_full_enable.cmd control/slot13.cmd && git commit -m "approve A6" && git push origin ops-activate`. Команда запускает мастер-скрипт фоном и возвращается за ~2 с (лимит поллера 900 с не задет). Прямую запись в активный слот автоматический режим безопасности заблокировал: поллер выполнил бы живое переключение веба и рестарт сервисов без слова владельца, а согласие от посредника им не является.

## 6. Что осталось под воротами / не сделано

- Ждёт Создателя: A6 (автозапуск), A1/A2/A3 (теперь подменяются флагами мастер-скрипта), A4 llama-swap (`--cache-reuse`, `--slot-save-path`, поле `proxy:`), A5 features P0 вне staging, `NOX_LOAD_HEAVY=1` (6 VRAM-тяжёлых + flux2-klein + ace-step), `NOX_LOAD_GPU_TIER=1` (gpt-oss-120b, body-mtp), обучение (`TRAIN_OK`).
- Не реализовано: структурная передача данных между моделями через :8793; NX10-PERF полный список (не найден); NX10-ARC 14 задач; пробелы канона из раздела 2.
- Не проверено на сервере: весь мастер-скрипт, `PAR_ADV` на живом каскаде, `cache_prompt` через llama-swap (поле принимается llama-server; если swap его отбросит — без эффекта), состав файлов Chatterbox V3, рантайм CompassVerifier/FLUX/ACE-Step, совместимость редизайна с V29.3, наличие playwright на сервере.
- Баг найден: в `download_mx_models.sh` у Chatterbox пустой include (скачал бы весь репо ~23,6 ГБ при оценке 3,4); не запускать, MX-7 теперь идёт через `load_all_models.sh`.
