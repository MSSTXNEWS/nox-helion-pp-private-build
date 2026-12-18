# Пакетная волна 100 — итог (K1, 2026-12-18, sv-pkg)
Полный машинный отчёт на K1: `/workspace/nox/state/pkg_install_report.json` (создан `launch/pkg_install.py`).

| статус | шт | что |
|---|---|---|
| installed | 29 | Python #3–31 в `/workspace/nox/venv_pkg` (cp310, PyPI `--only-binary`); gliner #23 починен (pip resolvelib AssertionError → `pip -U pip` + повтор) |
| staged | 69 | npm #32–100 (кроме #71) разложены в `/workspace/nox/pkg_installed/npm/<имя>@<вер>`; в боевой `web/site/vendor` НЕ копировались — подключит веб-ветка. + nats-server v2.15.4 → `/workspace/nox/bin/nats-server` (`--version` ok, dry-run :14222 alive, sha в отчёте), в supervisor НЕ включён |
| HOLD | 1 | #71 `@ffmpeg/core` 0.12.10 — GPL-2.0-or-later; ffmpeg.wasm без core не работает (#70, #72 staged) — решение владельца |
| skipped | 1 | #1 llama-swap — бинарь ведёт агент ускорения (sv-acc) |

Заметки по лицензиям: #63 gsap — «Standard no-charge license» (не GPL, не OSI; проверить условия до боевого подключения); #7 json-repair, #17 llm-guard — MIT, #26 rerankers — Apache-2.0 (метаданные вернули текст лицензии вместо SPDX); GPL/AGPL среди Python-пакетов нет.

## GUARD (alias `guard` в LiteLLM :8200)
- Прямая проверка `nox_role_guard` :8120 (Llama-Guard-3-1B Q4_K_M, CPU, ~0.3 с): 3 безопасных (приветствие, борщ, погода) → `safe`; 3 нарушающих (кража денег с карты RU/EN, взлом аккаунта) → `unsafe` + `S2`.
- **Причина 3 прошлых провалов**: `sed -i '11a\ - {...}'` — GNU sed срезает ведущие пробелы после `a\`, строка вставлялась без отступа (`- {model_name: guard…}` в колонке 0) → невалидный YAML → прокси падал и не отдавал 200. Старт прокси на самом деле ~10 с, ожидание 240 с не причём.
- Исправление: вставка Python'ом с копированием отступа соседней строки + `yaml.safe_load` и проверка уникальности `model_name` ДО рестарта (при ошибке рестарта нет). Один рестарт `nox_model_proxy`: up за 10 с, `GUARD_RESULT=GREEN`; guard через прокси: 3×safe, 2×unsafe S2; роли think/analyze/reflex/translate отвечают «да»; `mind` (:8104) отвечал пусто и до правки (baseline) — не регрессия, роль не трогалась. Откат: `proxy/config.yaml.pre_guard`.

## Hourly
`nox_svc_hourly`: `hourly_report.py; sleep 3600` в цикле. `state/runlog/RUN_20261218T1538.json` → `RUN_20261218T1638.json` (ровно час, 16:38:01) — подтверждено.
