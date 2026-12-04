# NOX HELION — ОСТАЛОСЬ ПРОВЕРИТЬ / ИСПРАВИТЬ (docs/NOX_REMAINING_CHECKLIST.md)

Независимый аудит 04.12 (аудитор работу не делал). Объект: `ops-activate` (после slot25) и `web-live-redesign` @ `6387bd76` (round 3). Метод: статический разбор + запуск того, что можно локально (`bash -n`, `py_compile`, `--check` у features, юнит-проверка `write_manifest`, `disk_cleanup --plan` в песочнице, пробы illustrate). **К живому серверу доступа нет — всё про :8080/:8790/:8104, GPU, tmpfs, hf-mirror, поллер = «нужна живая проверка» (раздел C).**
Быстрый способ закрыть раздел C: активировать **A12** (read-only) -> строки `VERIFY PASS|FAIL|INFO|WARN ...` появятся внизу `/status.html`.

---

## (A) СДЕЛАНО и подтверждено ПО КОДУ (не на сервере)

| # | Что | Чем подтверждено |
|---|---|---|
| A1 | Каскад: декомпозиция всегда; локальный совет только d>=2 через `:8793`, реально ответившие на пробе, по одному на семейство; старшие (внешние) только d3; `NOX_PAR_ADV` запускает старших раньше только при `d>=3` | чтение `fix_cascade_reliable.sh`, `smart_chat.py` стр. 152/186/200 |
| A2 | Загрузчик: `HF_ENDPOINT` задан ДО импорта `huggingface_hub` (+ `assert`), `endpoint=` в каждом вызове, hf_transfer выкл, `HF_TOKEN` вычищен, `*.py` из репо не качаются, `trust_remote_code` нет | чтение `load_all_models.py` |
| A3 | RAM-бюджет по cgroup (`ram_budget.py`): min(tmpfs free, cgroup_limit−usage−headroom), headroom=max(40 ГБ,25%), без cgroup — потолок 32 ГБ + WARNING; сторож тела каждые 5 с, `reserve()` атомарен (под `_lock`) | чтение; в песочнице `ram_budget.py --json` отдал cgroup-поля |
| A4 | `disk_cleanup`: по умолчанию `--plan`; защита тела, ACTIVE-ролей и всего открытого процессами (`/proc/*/fd`,`maps`); Tier A пишет манифест+fsync ДО удаления; Tier B = перенос в `_to_delete` (обратимо) | чтение; `--plan` отработал в песочнице без изменений |
| A5 | `integrate_features_P0.sh` — настоящий staging: `assert_in_root`, живой корень/webserve/razum/models запрещены как корень записи, после прогона сверка живого (`VIOLATION`, rc=4); `--check` печатает `MODE=staging`/`WRITE_ROOT` | запустил `--check` локально: `CHECK_OK MODE=staging`; dry-прогон в песочнице: `P0_FEATURES_DONE mode=staging wired=18` |
| A6 | Гарды оверночи/full_enable больше не ловят `load_all_models.sh` (нет `rm -r`), гард «по слову stag» заменён на поведенческий `staging_contract_ok` | прогнал regex `scan()` по обоим скриптам: 0 совпадений |
| A7 | `nox_full_enable.sh`: flock, копия runner, сентинелы, бэкапы `nox_env.json`/`web_branch`, `ROLLBACK.txt`, веб переключается только после смока PASS в staging, повторный смок на живом, авто-откат (перезапись `state/web_branch`, не rm), различение `brain_down` и поломки редизайна | чтение |
| A8 | `web_smoke.py`: браузер обязателен всегда (нет playwright = FAIL), 2 реальных хода, `/v7/health` сравнивается с заведомо несуществующим `/v7/*` (отсекает заглушку `{"ok":true}`) | чтение шапки/кода |
| A9 | Ни один просмотренный слот не включает обучение, не убивает тело `:8104` (`pkill` только по своим `runner_*`/`load_all_models.py`/`status_page.sh`/`tasks_page.sh`/`full_run.sh`), не коммитит в `web-live`, нет ключей/денег/отправки | grep по `control/slot*.cmd`, `deploy/*.sh` |
| A10 | «Самоодобрение»: слоты 13/14/15/20-25/27 одобрены коммитами ассистента по прямому указанию владельца в чате. Необратимых живых действий **без** ворот не найдено: веб — смок+откат+пин SHA; флаги — бэкап `nox_env.json`; чистка — манифест+карантин; загрузчик — только RAM и только свои процессы. Единственные «жёсткие» места — см. D3, D4, D6 | аудит слотов |

---

## (B) ИСПРАВЛЕНО В ЭТОМ ПРОХОДЕ (файл — что изменено)

| # | Было (known-open) | Файл | Что изменено |
|---|---|---|---|
| B1 | **Круговая проверка sha** (sha из того же hf-mirror) | `deploy/load_all_models.py`, новый `deploy/model_pins.json` | (а) если `huggingface.co` достижим (проба), LFS-sha сверяются с его метаданными (`ref_meta`), расхождение mirror-vs-main = карантин; (б) независимые эталоны `model_pins.json` (пусто, формат в `_doc`) — расхождение = карантин; (в) манифест `state/model_shas/<имя>.json` теперь **всегда** пишется (раньше при отсутствии метаданных — нет вовсе) и несёт `integrity` = `PINNED` / `CROSS-CHECKED` / `MIRROR-ONLY (UNVERIFIED)` / `NO-REFERENCE (UNVERIFIED)`; (г) предупреждение `size_anomaly` при отклонении размера >35% от известного. **Остаточное ограничение:** если с сервера достижим ТОЛЬКО hf-mirror и пинов нет — проверка остаётся самоаттестацией зеркала, это теперь явно написано в манифесте и логе (`целостность ... MIRROR-ONLY`). Юнит-проверено на фиктивных метаданных (4 сценария) |
| B2 | Карантин битой модели переносил гигабайты из tmpfs на `/workspace` (диск 96%) | `deploy/load_all_models.py` `quarantine()` | для каталога в `/dev/shm` карантин — rename внутри tmpfs (`/dev/shm/nox/_to_delete`), на диск не пишет; RAM держится до решения владельца |
| B3 | **`NOX_VRAM_GB=200`** против ~14.6 ГБ свободных | `deploy/razum/common.py`, `nox_full_enable.sh`, `night/nox_overnight.sh`, `council_up.sh` | источник: `nox_full_enable.sh` s1, `nox_overnight.sh` S1, `council_up.sh` (по умолч. 200). Теперь: автоопределение `nvidia-smi memory.total` (иначе 48). И главное — `common._vram_budget()` **режет любое значение выше реального объёма GPU** (даже уже записанное в окружении/`nox_env.json`), без GPU-данных — потолок 96. Нужен рестарт мозга (A10/A11-цепочка или любой запуск full_enable) |
| B4 | `disk_cleanup` Tier A: `/tmp` по mtime каталога (меняется только при add/remove детей) | `deploy/disk_cleanup.py` | возраст = самый свежий mtime во всём дереве; ничего моложе 15 мин (`NOX_CLEAN_MIN_AGE_S`) не удаляется во всех правилах A (живые `.incomplete`/`.lock` загрузчика); чужие владельцы/симлинки/сокеты пропускаются; расширен список исключений (playwright, pytest, systemd, supervisor, claude, ccr, pip-/npm-); для HF-blob >256 МБ в манифест пишется sha = имя blob (LFS-oid) вместо «-» |
| B5 | **Конкуренция slot11 / slot13 / slot25 / slot23** (каждый рестартует мозг) | `deploy/fix_cascade_reliable.sh`, `night/nox_overnight.sh`, `nox_full_enable.sh` | общий замок `state/cascade_restart.lock` внутри самого `fix_cascade_reliable.sh` (его зовут ВСЕ, включая самотест slot23 и ручной запуск): второй вызов ждёт первого до 1400 с и идёт сам (флаги могли измениться), без гонки `fuser -k`/старта `razum_service`; демон мозга запускается с `7>&-` и не держит замок; владелец замка в `state/cascade_restart.owner`. Overnight S1 больше не затирает `NOX_STREAM=1` (читает сохранённое значение из `nox_env.json`, а не жёсткий 0) |
| B6 | **Пин SHA редизайна** (по умолч. устаревший `8ddea9c`, tip уже `6387bd76`) | `deploy/nox_full_enable.sh` | по умолчанию полный `6387bd76341587adda9ca0323bb475bf64403c2a`; пин обязан быть hex >=7 символов (иначе s3 HOLD — раньше `NOX_REDESIGN_SHA=6` совпал бы с любым tip); любой другой tip ветки или staging HEAD = HOLD, живой веб не трогается (логика сравнения не менялась, проверена чтением) |
| B7 | `--require-stream` в смоке никогда не применялся (читалась несуществующая `NOX_STREAMING`) | `deploy/nox_full_enable.sh` | явный opt-in `NOX_SMOKE_REQUIRE_STREAM=1`; по умолчанию как и фактически было — только warn в отчёте смока (не блокирует переключение) |
| B8 | Done-проверки ночи «не измеряют заявленное» | `deploy/night/nox_night_probe.sh` | **council**: на КАЖДОМ из 3 повторов d2/d3 требуется final!=null, <120 с, совет непуст И >=2 **разных семейств** (семейства через `seniors_map.json`), причины провалов в `fails`; **perf**: ok только при 72 прогонах (4x6x3) без исключений, null-доля/медиана/макс по режимам записаны в `summary`; **illustrate**: реально прогоняет `make_chart` на подставном ask (валидный mermaid pie принят, `<script>`-диаграмма отвергнута), Википедия записывается отдельно; **roles**: читает ЖИВОЙ `/health` (ACTIVE/HOLD), без него `ok=false`; **web**: линт http://-ресурсов и ключеподобных строк в исходниках ветки, `tip`, обновление клона; **features**: `--check` обязателен (MODE=staging) и нет `VIOLATION` |
| B9 | Нет единого способа снять живые факты | новый `deploy/night/nox_live_verify.sh` (+ парк. A12) | read-only снимок для раздела C, строки `VERIFY ...` -> `control_reports/full_enable.txt` (виден на /status.html) |
| B10 | A10 парковал устаревший SHA `7f4430b`; A9 ставил `playwright install --with-deps` (это `apt-get install` системных пакетов, хотя A9 обещал «только venv») | `control/approved/A10_...round3.cmd`, `A9_install_playwright.cmd` | A10 переименован и перепинен на 6387bd7; A9 без `--with-deps` + проверка запуска chromium (см. D4 про slot25) |

Проверки после правок: `bash -n` на всех `deploy/*.sh`/`night/*.sh`, `py_compile` на `common.py`/`disk_cleanup.py`/`load_all_models.py`, `flock`-логика замка проверена локально (второй захват = busy), `write_manifest` — 4 сценария, пробы illustrate/features — OK.

---

## (C) ТРЕБУЕТ ЖИВОЙ ПРОВЕРКИ (что читать с /status.html; после A12 — строки `VERIFY`)

| # | Вопрос | Конкретная проверка | Хорошо = |
|---|---|---|---|
| C1 | Модели реально скачались с hf-mirror? (до сих пор НИ РАЗУ не доказано) | блок «ЗАГРУЗКА МОДЕЛЕЙ»: строка `PROBE hf-mirror ... OK`; `ГОТОВО <модель> источник=hf-mirror`; `итог загрузки: скачано N`; VERIFY `mirror_reachable`, `models_downloaded` | PASS, N>=1. Если `PROBE` все FAIL — код не поможет, нужен исходящий путь/side-load (`ingest_local_models.sh`) |
| C2 | Уровень целостности скачанного | VERIFY `integrity манифестов=N {...}`; в логе `целостность <модель> -> ...` | есть `CROSS-CHECKED`/`PINNED`. Если только `MIRROR-ONLY` — см. D2 |
| C3 | Бюджет RAM по cgroup и тело живо | строка `RAM budget: NNG {... cgroup_limit_gb ...}` (а НЕ `WARNING: лимит cgroup не определён`); нет `СТОРОЖ ТЕЛА`; `итог: тело :8104 не тронуто (pids: ...)` | cgroup-поля есть, pids до=после |
| C4 | Роли стали ACTIVE | `роли ACTIVE: a -> b; стали ACTIVE: ...`; VERIFY `roles` | b>a; оставшиеся HOLD перечислены с причиной (многие роли без резидентной службы — это не баг загрузки, см. D1/ревизию §2.6) |
| C5 | Каскад возвращает не-null совет/старших | VERIFY `cascade_council PASS`; в «FULL_ENABLE / КАСКАД»: `[depth=2] совет: [...]`, `[depth=3] старшие: [...]`, `ответили` >=2 семейств; НЕТ блока `ДИАГНОЗ: НИ ОДИН ЛОКАЛЬНЫЙ llm7-СОВЕТНИК НЕ ОТВЕТИЛ` | PASS. FAIL = серверный блокер llm7 за `:8793` (инструкция в самом отчёте) |
| C6 | Веб-смок прошёл с настоящим браузером и редизайн переключён | `playwright OK` (или `playwright chromium launch OK`); VERIFY `web_smoke PASS` (stage и live); `[s3] -> ok ЖИВОЙ ВЕБ = web-live-redesign (6387bd76...)`; VERIFY `web_branch` = `web-live-redesign`, HEAD=6387bd7 | s3 ok. `s3 -> held` читать причину: playwright не встал / tip != пин / смок FAIL (живой веб при этом НЕ тронут) |
| C7 | Реально ли стримится (`>=2 delta`) | в отчёте смока `stream deltas=N` и/или `warn: потоковый вывод не подтверждён` | N>=2. warn = адаптер в JSON-режиме или `NOX_STREAM` не дошёл до мозга (смок это не блокирует, см. B7) |
| C8 | Флаги и VRAM после рестарта | VERIFY `flags NOX_VRAM_GB=.. STREAM=1 PAR_ADV=1 KV_REUSE=1` | STREAM=1 (slot23 запускает самотест с `NOX_STREAM=0` — если он выполнялся ПОСЛЕ slot25, поток мог быть сброшен: перезапустить A10); VRAM-значение <= реального `gpu` |
| C9 | Нет двойного рестарта мозга | в `full_enable.txt`: `s2 fix_cascade_reliable rc=0 (... owner=...)`; VERIFY `cascade_lock` | один владелец за раз; при пересечении видна строка «другой рестарт каскада идёт - жду» |
| C10 | Чистка диска | «ПЛАН ЧИСТКИ» / `диск после чистки`; VERIFY `disk`, `cleanup_manifest`, `quarantine` | место освободил только Tier A (кэши). **Tier B — это rename в `_to_delete` на той же ФС, место НЕ освобождается** до решения владельца (D5) |
| C11 | Features staging | `s6 -> ok`, `s6 web-live не изменён features-скриптом` | ok; `held` = скрипт не подтвердил `--check` |
| C12 | `/new/` на round-3 | VERIFY `web_branch ... /new HEAD=6387bd7`; есть `new.old` | HEAD совпал |
| C13 | Ночная саморабота | `nox_selfwork` RUNNING; `state/selfwork/queue.jsonl` содержит night-01..11; пробы `state/night/probe_*.json` (council/illustrate/roles/web/features/perf) с ужесточёнными условиями | все `ok:true`; ранее зелёные пробы нужно перезапустить — условия стали строже |
| C14 | Не-LFS файлы (json/токенайзеры) | проверить нельзя: у них нет LFS-sha ни в зеркале, ни в main — не покрыты проверкой целостности | принять как остаточный риск (малые файлы, исполняемого кода из репо нет) |
| C15 | CPU-рантаймы | `СЛУЖБА <роль> ... up/down` (llama-server `--reranking` для Qwen3-Reranker, Qwen3-VL на CPU) | up; down = роль остаётся ACTIVE «по весам», но службы нет |
| C16 | UI на реальном стеке | прогон редизайна в Chromium+Firefox+WebKit с живым NDJSON, 150+ сообщений, иллюстрации с wikimedia | не покрыто смоком (только Chromium, 2 хода); P0 из ревизии §1 |

**Принципиально непроверяемо без живого сервера:** поведение hf-mirror/huggingface.co с сервера, cgroup-лимит контейнера и реальное давление на тело, видимость `nvidia-smi`, работает ли `llama-server --reranking`, ответы llm7 за `:8793`, реальный стрим мозга, что делает поллер при смене содержимого слота (хэш слота — `nox_control_poll.py` читает `control/slot*.cmd`; неизменённый слот не перезапускается, поэтому правки кода сами не выполняются — отсюда парк. A10/A11/A12).

---

## (D) РЕШЕНИЯ СОЗДАТЕЛЯ (не трогалось)

- **D1. VRAM-тяжёлые модели и GPU-тир:** `NOX_LOAD_HEAVY=1` (skywork-reward, math-prm, bespoke-minicheck-7b, lynx-8b, skywork-vl-reward, ace-step, flux2-klein-4b) и `NOX_LOAD_GPU_TIER=1` (совет/тело/gpt-oss-120b). Свободно ~14.6 ГБ при теле ~22 ГБ — компромисс только с вашего слова.
- **D2. Доверие к hf-mirror.com:** сторонний зеркальный хост. Без `huggingface.co` и без пинов подмена не обнаруживается. Варианты: заполнить `deploy/model_pins.json` хэшами из доверенного источника (страница модели на huggingface.co) хотя бы для моделей активных ролей; либо разрешить включать в каскад только модели с `CROSS-CHECKED/PINNED`; либо side-load своих файлов.
- **D3. Обучение** остаётся OFF; `enable_training.sh` не трогался.
- **D4. Playwright в slot25:** активный `slot25.cmd` ставит `playwright install --with-deps chromium` = `apt-get install` системных библиотек (меняет систему контейнера, не только venv). Я НЕ правил активный слот; парковый A9 исправлен. Решение: принять, либо заменить slot25 новой версией без `--with-deps` (основной сессией).
- **D5. Освобождение места:** `rm -rf _to_delete` по манифесту `state/disk_cleanup_manifest.tsv` и (опц.) `--include-unmapped` — только вы. Диск был 96%.
- **D6. Публичность `/status.html` и `/tasks.html`:** слоты 21/22 пишут их в раздаваемую папку веба, а адаптер слушает `0.0.0.0:8080`. Страницы содержат хвосты логов, пути, список сервисов, роли. Секретов нет, но если адрес Резонанса доступен извне — это раскрытие внутренней информации. Решить: ограничить доступ или оставить.
- **D7. slot23** (активный) делает `rm -rf "$WD/new"` (клон preview без манифеста; восстановим из GitHub, `slot24` аккуратнее — сохраняет `new.old`) и самотест каскада с `NOX_STREAM=0`. Не правил активный слот; принять либо заменить.
- **D8. Живое применение features P0** (`NOX_APPLY=1 NOX_STAGING=0`, A5), правка llama-swap (A4), реальное применение чего-либо вне staging.
- **D9. Включение флагов отдельными шагами:** сейчас STREAM+PAR_ADV+KV+ILLUSTRATE+редизайн включаются одним прогоном full_enable; при просадке качества причину трудно изолировать. Рекомендация ревизии (поэтапно с A/B) не реализована — решение о риске ваше.
- **D10. Канон-задачи сборки** (RECALL_BEFORE_RESPONSE+UNKNOWN, цитаты `[m:id]`/Graphiti, фазы сна, control vectors, NX10-ARC) и чтение V29.3/«5 миров» с Диска — не выполнены; нужен ваш приоритет (см. NOX_REVISION_REVIEW §5).

### Что осталось неисправленным и не требует решения (технический долг, P1/P2)
- Done-проверки night-02/08/09/10 («pytest в стейдже», «py_compile OK», «razbor.md») не машинно-проверяемы — это ревью-артефакты, не измерения.
- `docs/NOX_DOWNLOAD_MAP.md`: часть записей «запись не проверена», итог «82» устарел (92 записи).
- Инкрементальный рендер стрима/светлая тема/«вау»-пункты дизайнера (ревизия §1) — вне этого прохода.
- Роли без резидентной службы (stt/tts/ocr/segment/visfeat/summarizer/pairrank/jailbreak/factcheck) останутся HOLD даже при успешной загрузке весов.

### Припаркованные команды (в `control/approved/`, НЕ активны)
| Файл | Что делает | Активация (одна строка) |
|---|---|---|
| `A12_live_verify.cmd` | read-only снимок для раздела C -> `/status.html` | `git mv control/approved/A12_live_verify.cmd control/slot30.cmd && git commit -m "approve A12" && git push origin ops-activate` |
| `A11_reload_models_integrity.cmd` | перезапуск загрузчика на версии с независимой сверкой sha | `git mv control/approved/A11_reload_models_integrity.cmd control/slot29.cmd && git commit -m "approve A11" && git push origin ops-activate` |
| `A10_full_enable_rerun_redesign_round3.cmd` | повтор full_enable (рестарт мозга с VRAM-клампом + замком, смок, переключение веба при PASS) с пином 6387bd7 | `git mv control/approved/A10_full_enable_rerun_redesign_round3.cmd control/slot28.cmd && git commit -m "approve A10" && git push origin ops-activate` |

Рекомендуемый порядок: A11 (если загрузка ещё не доказана) -> A9 (если playwright не стоит) -> A10 -> A12 (после завершения предыдущих).
