# Контракт /live (OPUS-01, CAN-OPUS-003, CAN-CASC-013/014) — совпадает с build/web/src/lib/live.js (liveStore) и nox-cascade/nox-cores
Транспорт: GET /live/signals (плоский снимок), GET /live/stream (SSE, события БЕЗ `event:` -> onmessage, период 2 с, при STOP финальное `event: hold`), POST /live/action {action, turn_id}, POST /owner/{idle,active,typing,signal}, GET /live/envelopes (секции с status/reason/source — для отладки).
Правило: поля нет -> ключа нет (UI «н/д»/скрыто); причины — в `_status[секция] = {status: LIVE|HOLD|NA, reason, source}`. Имена моделей не отдаются (ВО-45): роли r1/r2/srch/critic/assembler.
| ключ | поля |
|---|---|
| presence | state: listen/think/speak/dream, mode |
| cascade | turn_id, run, prov_sha, stages[{id: A,B,C,D,V,E, name, ms, state: run/done}], directions[{text}], remarks[{text}], conflicts[{topic, voices[{role: propose/search, said}], resolved, resolution?}], sources[{id: S#/W#, kind: S03/url, label, url?, sha, ts?}], confidence 0..1 (эвристика, не вероятность; нет при отсутствии опоры), voices[{role: propose/search/critic/assembler, contribution}], actions[deeper/rebuild/recheck] (more_advisor не объявляется: HOLD) |
| cores | long/working/task: {recall 0..1} (доля подтверждённых опор ответа из соответствующего представления S03) |
| context | fill 0..1, limit, reserve (бюджет генерации, CAN-TASK-187); контекст 1M — HOLD |
| advisors | r1/r2/srch/r4: {state: hot/warm/warming/down, active}, critic/assembler/draft: {state}, level (simple/medium/hard), advisors_n (2..4), mode, hot_advisors. Неактивные советники пула — warm (диск), COLD нет (CAN-CASC-012/017) |
| idle | since, active, idle_s |
| load | ram_free, vram_free, temp_c, chat_busy (только наблюдаемые метрики) |
| ledger_tail | [{ts, kind, hash}] без текста |
| away / sleep / continuity / preemption / owner | реальные данные или ключа нет |

## Адаптивный консилиум (CAN-CASC-015/016/018)
- `/api/turn` meta: `complexity{level,advisors,score,needs_search,capped_by_pool}`, `instant`, `warming`; кадр `ack` (мгновенный подсказчик при возврате); done: `advisors_n`, `complexity`, `quality_gate`, `documents`.
- Число советников — в провенансе (`prov_obj.complexity`, тот же `prov_sha`). Источники `kind: "doc"` несут `source/doc_date/received_date/version`.
