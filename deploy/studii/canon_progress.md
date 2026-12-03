# canon_progress — кодер B (студии), ветка ops-activate

Источник: deploy/canon_tasks/distribution.json (code_studii, %d ID) + tasks.jsonl. Статусы: **DONE** — реализовано и покрыто локальным тестом на синтетике; **PART** — логика+тест есть, живая часть = HOLD(тег); **HOLD** — не реализуемо без внешнего (причина); **REF** — сводная/идейная карточка, закрывается дочерними ID или чужой зоной (не засчитана как выполненная).

Итого: DONE=69, HOLD=5, PART=69, REF=30

Теги HOLD: server-live (ComfyUI/whisper/Piper/веса на сервере), windows-vm, browser, audio-live, corpus (тексты норм), data/human (реальные наборы/слепая проверка), weights/models, external, vendor.

Запуск тестов: `cd deploy/studii && python3 -m unittest discover -s tests`. Обучение не включалось (TRAIN_OK не создаётся; tests/test_guard_gate.py проверяет гейт). Три запрета: common.ban до любой генерации (tests/test_guard_gate.py).

| ID | Приор. | Статус | Где | Тест / HOLD |
|---|---|---|---|---|
| V10E-03-02 | P1 | PART | media_orch.py: ConsiliumState (run_id, версии тезисов, повтор события, проверка доступа/версии) | test_consilium. HOLD:server-live — генерация во время ответа |
| NX10-B15 | P1 | DONE | voice_ext.py: BlockAssembler/compare_blocks/session_break_check | tests/test_voice_ext.py (480/512/переменные/1/разрыв, хвост padded). HOLD:audio-live — измерение бюджета реального перебивания на живом звуке |
| NX10-B15-01 | P1 | DONE | voice_ext.py: BlockAssembler/compare_blocks/session_break_check | tests/test_voice_ext.py (480/512/переменные/1/разрыв, хвост padded). HOLD:audio-live — измерение бюджета реального перебивания на живом звуке |
| NX10-B15-02 | P1 | DONE | voice_ext.py: BlockAssembler/compare_blocks/session_break_check | tests/test_voice_ext.py (480/512/переменные/1/разрыв, хвост padded). HOLD:audio-live — измерение бюджета реального перебивания на живом звуке |
| NX10-B15-03 | P1 | DONE | voice_ext.py: BlockAssembler/compare_blocks/session_break_check | tests/test_voice_ext.py (480/512/переменные/1/разрыв, хвост padded). HOLD:audio-live — измерение бюджета реального перебивания на живом звуке |
| V10E-03-01 | P1 | PART | media_orch.py: PROFILES/MediaJobs (профиль, дедлайн, job_id, sha256, resume), check_wav/check_png | tests/test_media_orch.py. HOLD:server-live — ComfyUI :8500 health+экспорт, живые веса FLUX q4_0/ACE-Step-1.5 |
| V10E-08-01 | P1 | PART | web_atlas.py: inventory (vendor: версии/лицензии/отпечатки), Atlas (уникальные маршруты, DUP/HOLD/EMPTY) | tests/test_web_atlas.py. HOLD:vendor — файлы библиотек в vendor/ (дизайнер); HOLD:browser — офлайн-профиль |
| V10E-08-02 | P1 | PART | web_atlas.py: Reader (позиция/закладки/версии/холст по ID, share_link, статус сервиса) | test_reader. HOLD:browser — перезапуск настоящего браузера |
| V10E-08-03 | P1 | PART | web_atlas.py: page_actions (HOLD-страницы), freshness, Notices, orb_state | test_hold_pages/test_fresh_notices. UI — дизайнер |
| NX10-B04 | P1 | DONE | citation_eval.py: make_fixture(40q/120 фактов/5 отвлекающих)/score/aggregate/swap_to_similar | tests/test_citation_eval.py. HOLD:data+human — реальные 40 вопросов по публичным документам и слепая проверка людьми |
| NX10-B04-01 | P1 | DONE | citation_eval.py: make_fixture(40q/120 фактов/5 отвлекающих)/score/aggregate/swap_to_similar | tests/test_citation_eval.py. HOLD:data+human — реальные 40 вопросов по публичным документам и слепая проверка людьми |
| NX10-B04-02 | P1 | DONE | citation_eval.py: make_fixture(40q/120 фактов/5 отвлекающих)/score/aggregate/swap_to_similar | tests/test_citation_eval.py. HOLD:data+human — реальные 40 вопросов по публичным документам и слепая проверка людьми |
| NX10-B04-03 | P1 | DONE | citation_eval.py: make_fixture(40q/120 фактов/5 отвлекающих)/score/aggregate/swap_to_similar | tests/test_citation_eval.py. HOLD:data+human — реальные 40 вопросов по публичным документам и слепая проверка людьми |
| V10E-06-01 | P1 | DONE | legal_ext.py: DomainRegistry (одна загрузка на две вкладки, аренда при активной задаче, TTL, битый манифест=degraded) | tests/test_legal_ext.py::test_registry |
| V10E-06-02 | P1 | DONE | legal_ext.py: CaseStore (изоляция дел, неизвестное явно, отзыв доступа после очереди, журнал только ID/хеши) | test_cases |
| V10E-06-03 | P1 | DONE | legal_ext.py: NormEngine (редакция на дату+юрисдикцию, «источник не подтверждён», перепечатки, official vs consolidated) | test_norms. HOLD:corpus — сами тексты норм |
| V10E-06-04 | P1 | DONE | legal_ext.py: EvidenceGraph (отрицание/приблизительность, расхождение двумя ссылками, пробел, дубль) | test_evidence |
| V10E-06-05 | P1 | DONE | legal_ext.py: arbitrate/independence (официальное исключение сохраняется, гипотезы критика внутренние) | test_arbiter. HOLD:models — реальные два независимых исполнителя на разных весах |
| V10E-06-06 | P1 | DONE | legal_ext.py: oar_branch (ветвь по дате формализации 11/12.06.2026; без даты — обе ветви + вопрос), case_chronology, country_info | test_oar. HOLD:corpus — текст ст.79(3) Рег. 2024/1348 не в корпусе, ветвь помечена условной |
| V10E-06-07 | P1 | DONE | legal_ext.py: export_check/Exporter/recompute_on_date_change (один результат на версию, p50/p95) | test_export |
| NX10-B07 | P1 | DONE | vibe_code.py: split_corpus/evaluate/synth_tasks (гейт ≥14/20, 0 ложных принятий, 0 регрессий) | tests/test_vibe_code.py::test_b07 (синтетика — измеритель, не результат). HOLD:data — реальные 20 SWE-bench Verified + 20 свежих задач |
| NX10-B07-01 | P1 | DONE | vibe_code.py: split_corpus/evaluate/synth_tasks (гейт ≥14/20, 0 ложных принятий, 0 регрессий) | tests/test_vibe_code.py::test_b07 (синтетика — измеритель, не результат). HOLD:data — реальные 20 SWE-bench Verified + 20 свежих задач |
| NX10-B07-02 | P1 | DONE | vibe_code.py: split_corpus/evaluate/synth_tasks (гейт ≥14/20, 0 ложных принятий, 0 регрессий) | tests/test_vibe_code.py::test_b07 (синтетика — измеритель, не результат). HOLD:data — реальные 20 SWE-bench Verified + 20 свежих задач |
| NX10-B07-03 | P1 | DONE | vibe_code.py: split_corpus/evaluate/synth_tasks (гейт ≥14/20, 0 ложных принятий, 0 регрессий) | tests/test_vibe_code.py::test_b07 (синтетика — измеритель, не результат). HOLD:data — реальные 20 SWE-bench Verified + 20 свежих задач |
| V10E-10-01 | P1 | DONE | vibe_code.py: VoiceEdit (контекст на начало реплики, intent_id только из финала, дубль/поправка, омоним=2 цели) | test_voice_edit. HOLD:live-ide — реальное STT-промежуточное и вкладки редактора |
| V10E-10-02 | P1 | PART | vibe_code.py: accept_window (три фикстуры различаются) + windows_live()=HOLD | test_window. HOLD:windows-vm — снимок окна и UIA на живой Windows |
| V10E-10-03 | P1 | DONE | vibe_code.py: integrate/combined_tree (A+B зелёные по отдельности, вместе красные) | test_integrate |
| V10E-10-04 | P1 | PART | vibe_code.py: bind_element/preview_style/effective_style (экземпляр vs компонент, media, десктоп не меняется) | test_preview. HOLD:browser — реальный предпросмотр на двух ширинах |
| V10E-10-05 | P1 | DONE | vibe_code.py: make_spec/change_goal/clarify (общие spec/code/test ID, устаревшая версия) | test_spec_and_bench |
| V10E-10-06 | P1 | PART | vibe_code.py: Workbench (курсор, идемпотентная квитанция отмены, зависимые правки, миграция) | test_workbench. HOLD:windows-vm — сбой обновления на тестовой Windows |
| V10E-10-07 | P1 | PART | vibe_code.py: cascade_metrics/short_route (p50/p95, первая попытка, отказ при критическом регрессе) | test_spec_and_bench. HOLD:data — замороженные реальные задания |
| C10G-UZJWJ2F2HEQU-1X4Q9N0 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| C10G-ETIWS6RYO5HY-G1LEB | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| RES-LANE-MEMORY | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| UC N03-04 | - | DONE | persona_ext.py: PersonaCache (ключи persona/rev/session, точечная инвалидация, пауза) | test_persona |
| C10G-UZJWJ2F2HEQU-15FNMFD | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| C10G-UZJWJ2F2HEQU-1WZDNA0 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| C10G-UZJWJ2F2HEQU-VZPOHE | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| C10G-UZJWJ2F2HEQU-X5QGEC | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| C10G-ETIWS6RYO5HY-1JPHXSG | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| C10G-ETIWS6RYO5HY-1W9ID | - | REF | сводная/идея: закрывается профильными модулями (см. секции) | — |
| C10G-ETIWS6RYO5HY-RO4ZEX | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| F22 | - | PART | media_ext.py (таймкоды, эпизоды, сцены) + web_atlas.Reader | плеер/субтитры/таймкод: логика+тесты; видеоплеер/фильмы/киноклуб 5 персон — UI дизайнера, HOLD:browser + HOLD:media-files |
| F26 | - | PART | media_ext.py (таймкоды, эпизоды, сцены) + web_atlas.Reader | плеер/субтитры/таймкод: логика+тесты; видеоплеер/фильмы/киноклуб 5 персон — UI дизайнера, HOLD:browser + HOLD:media-files |
| F27 | - | PART | media_ext.py (таймкоды, эпизоды, сцены) + web_atlas.Reader | плеер/субтитры/таймкод: логика+тесты; видеоплеер/фильмы/киноклуб 5 персон — UI дизайнера, HOLD:browser + HOLD:media-files |
| F29 | - | PART | voice_ext+voice.py | RU↔ES голос: перебивание/очередь — логика; перевод/живой голос HOLD:server-live |
| F31 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| F37 | - | PART | media_ext.py (таймкоды, эпизоды, сцены) + web_atlas.Reader | плеер/субтитры/таймкод: логика+тесты; видеоплеер/фильмы/киноклуб 5 персон — UI дизайнера, HOLD:browser + HOLD:media-files |
| F40 | - | PART | media_ext.py (таймкоды, эпизоды, сцены) + web_atlas.Reader | плеер/субтитры/таймкод: логика+тесты; видеоплеер/фильмы/киноклуб 5 персон — UI дизайнера, HOLD:browser + HOLD:media-files |
| J02 | - | PART | voice.py+voice_ext.py | выбор ядра/голос RU/ES/прекращение воспроизведения: Utterance.barge_in; живое HOLD |
| J04 | - | PART | media_ext.py (таймкоды, эпизоды, сцены) + web_atlas.Reader | плеер/субтитры/таймкод: логика+тесты; видеоплеер/фильмы/киноклуб 5 персон — UI дизайнера, HOLD:browser + HOLD:media-files |
| J07 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| J10 | - | PART | media_ext.py (таймкоды, эпизоды, сцены) + web_atlas.Reader | плеер/субтитры/таймкод: логика+тесты; видеоплеер/фильмы/киноклуб 5 персон — UI дизайнера, HOLD:browser + HOLD:media-files |
| L10 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| C10G-2EVI0WAW5P7L-1697JT1 | - | PART | media_orch.py (единый медиапроцесс, идемпотентность) + studio.py | tests/test_media_orch.py; фотостудия оригинал/область/prompt: studio.photo; живая генерация HOLD:server-live |
| C10G-2EVI0WAW5P7L-1CYI6Z1 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| C10G-2EVI0WAW5P7L-1DCYB4Z | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| C10G-2EVI0WAW5P7L-1I03T69 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| C10G-2EVI0WAW5P7L-1U0RFX4 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| C10G-2EVI0WAW5P7L-2YS41T | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| C10G-2EVI0WAW5P7L-A0SDVJ | - | DONE | media_orch.py: StreamMarks (метки, поток с message_id, один результат) | test_marks |
| C10G-2EVI0WAW5P7L-IDIEZQ | - | DONE | media_orch.py: StreamMarks (метки, поток с message_id, один результат) | test_marks |
| C10G-2EVI0WAW5P7L-ODGM2C | - | DONE | voice_ext.py: classify_overlap (угу/ajá=фон, стоп=прерывание, side_talk, tv) | test_overlap |
| C10G-2EVI0WAW5P7L-QIVS6Q | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| C10G-2EVI0WAW5P7L-S7V7AK | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| C10G-2EVI0WAW5P7L-UJM03J | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| RES-LANE-SEARCH | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| RES-LANE-TRANSFER | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| RES-LANE-UPKEEP | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| V10E-03 | - | PART | media_orch.py: ConsiliumState (run_id, версии тезисов, повтор события, проверка доступа/версии) | test_consilium. HOLD:server-live — генерация во время ответа |
| V10E-03-01-T | - | PART | media_orch.py: PROFILES/MediaJobs (профиль, дедлайн, job_id, sha256, resume), check_wav/check_png | tests/test_media_orch.py. HOLD:server-live — ComfyUI :8500 health+экспорт, живые веса FLUX q4_0/ACE-Step-1.5 |
| V10E-03-02-T | - | PART | media_orch.py: ConsiliumState (run_id, версии тезисов, повтор события, проверка доступа/версии) | test_consilium. HOLD:server-live — генерация во время ответа |
| V10E-08 | - | PART | web_atlas.py: page_actions (HOLD-страницы), freshness, Notices, orb_state | test_hold_pages/test_fresh_notices. UI — дизайнер |
| V10E-08-01-T | - | PART | web_atlas.py: inventory (vendor: версии/лицензии/отпечатки), Atlas (уникальные маршруты, DUP/HOLD/EMPTY) | tests/test_web_atlas.py. HOLD:vendor — файлы библиотек в vendor/ (дизайнер); HOLD:browser — офлайн-профиль |
| V10E-08-02-T | - | PART | web_atlas.py: Reader (позиция/закладки/версии/холст по ID, share_link, статус сервиса) | test_reader. HOLD:browser — перезапуск настоящего браузера |
| V10E-08-03-T | - | PART | web_atlas.py: page_actions (HOLD-страницы), freshness, Notices, orb_state | test_hold_pages/test_fresh_notices. UI — дизайнер |
| C10G-10FZ9ZQ58S8K-XOMT0U | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| I17 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| I22 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| I25 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| I37 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| I38 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| I39 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| I42 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| I43 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| I44 | - | DONE | voice_ext.py: classify_overlap (угу/ajá=фон, стоп=прерывание, side_talk, tv) | test_overlap |
| I45 | - | PART | media_orch.py (единый медиапроцесс, идемпотентность) + studio.py | tests/test_media_orch.py; фотостудия оригинал/область/prompt: studio.photo; живая генерация HOLD:server-live |
| I47 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| I48 | - | PART | media_ext.py (таймкоды, эпизоды, сцены) + web_atlas.Reader | плеер/субтитры/таймкод: логика+тесты; видеоплеер/фильмы/киноклуб 5 персон — UI дизайнера, HOLD:browser + HOLD:media-files |
| I50 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| I51 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| I52 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| I55 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| I70 | - | DONE | persona_ext.py: Taste (положит./отрицат. пример, область, версии) | test_persona |
| I81 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| I83 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| I84 | - | PART | media_ext.py (таймкоды, эпизоды, сцены) + web_atlas.Reader | плеер/субтитры/таймкод: логика+тесты; видеоплеер/фильмы/киноклуб 5 персон — UI дизайнера, HOLD:browser + HOLD:media-files |
| C10G-QU5F309KKXHT-2LEDB5 | - | PART | media_ext.py/media_orch.py/vibe_code.py | наблюдение с привязкой к области/моменту: media_ext.episode; двойное автономное редактирование — vibe_code.Workbench; живое HOLD |
| C10G-QU5F309KKXHT-76PT0J | - | PART | media_ext.py/media_orch.py/vibe_code.py | наблюдение с привязкой к области/моменту: media_ext.episode; двойное автономное редактирование — vibe_code.Workbench; живое HOLD |
| C10G-QU5F309KKXHT-IL7XK0 | - | DONE | voice_ext.py: Utterance (generation/utterance/chunk, synth vs played vs heard, поздние пакеты) | test_heard_accounting |
| C10G-QU5F309KKXHT-Q9QOQU | - | DONE | persona_ext.py: fuse_signals/Preference | test_persona |
| C10G-QU5F309KKXHT-RI475X | - | PART | media_ext.py/media_orch.py/vibe_code.py | наблюдение с привязкой к области/моменту: media_ext.episode; двойное автономное редактирование — vibe_code.Workbench; живое HOLD |
| UC AI08 | - | HOLD | — | HOLD:external — внешняя система (Mistral Vibe / Hume EVI): API-ключ/доступ не заводились; шаг разведчика (models) |
| UC AI21 | - | HOLD | — | HOLD:external — внешняя система (Mistral Vibe / Hume EVI): API-ключ/доступ не заводились; шаг разведчика (models) |
| UC AI24 | - | PART | voice_ext.py: normalize_duplex_events (стенд Moshi/PersonaPlex, изолирован) | test_misc. HOLD:models — веса Moshi/PersonaPlex/CSM не развёрнуты |
| UC AI25 | - | PART | voice_ext.py: normalize_duplex_events (стенд Moshi/PersonaPlex, изолирован) | test_misc. HOLD:models — веса Moshi/PersonaPlex/CSM не развёрнуты |
| UC D19 | - | PART | media_ext.py: Radio/crossfade, neuro_music_backend()=HOLD | test_sound_radio. HOLD:neuro-backend |
| UC D22 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| UC D26 | - | DONE | persona_ext.py: living_state/apply_affect | test_persona |
| UC I37 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| UC I44 | - | DONE | voice_ext.py: classify_overlap (угу/ajá=фон, стоп=прерывание, side_talk, tv) | test_overlap |
| UC I45 | - | PART | media_orch.py (единый медиапроцесс, идемпотентность) + studio.py | tests/test_media_orch.py; фотостудия оригинал/область/prompt: studio.photo; живая генерация HOLD:server-live |
| UC I48 | - | PART | media_ext.py (таймкоды, эпизоды, сцены) + web_atlas.Reader | плеер/субтитры/таймкод: логика+тесты; видеоплеер/фильмы/киноклуб 5 персон — UI дизайнера, HOLD:browser + HOLD:media-files |
| UC I70 | - | DONE | persona_ext.py: Taste (положит./отрицат. пример, область, версии) | test_persona |
| UC I84 | - | PART | media_ext.py (таймкоды, эпизоды, сцены) + web_atlas.Reader | плеер/субтитры/таймкод: логика+тесты; видеоплеер/фильмы/киноклуб 5 персон — UI дизайнера, HOLD:browser + HOLD:media-files |
| UC N02-06 | - | DONE | persona_ext.py: delivery_contract | test_persona |
| UC N02-10 | - | DONE | voice_ext.py: voice_text_signal (громкость ≠ злость, шум снижает уверенность) | test_misc |
| UC N03-01 | - | DONE | persona_ext.py: self_model | tests/test_persona_media_ext.py |
| UC N08-08 | - | DONE | media_ext.py: episode/open_anchor | test_video |
| UC N12-02 | - | DONE | persona_ext.py: queue_sim/queue_experiment (seed, явные гипотезы, неоткалибровано) | test_persona |
| UC N12-08 | - | DONE | legal_ext.py: NormEngine (редакция на дату+юрисдикцию, «источник не подтверждён», перепечатки, official vs consolidated) | test_norms. HOLD:corpus — сами тексты норм |
| UC N17-01 | - | PART | voice_ext.py: inventory() | test_inventory. HOLD:server-live — живой тракт |
| UC N17-03 | - | PART | voice_ext.py: audio_processing_plan (нет двойной обработки) | test_misc. HOLD:browser — реальные track settings |
| UC N17-06 | - | DONE | voice_ext.py: Utterance (generation/utterance/chunk, synth vs played vs heard, поздние пакеты) | test_heard_accounting |
| UC N17-07 | - | DONE | voice_ext.py: sentence_chunks/TTSQueue (лимит секунд, cancel, request_id+язык) | test_tts_queue. HOLD:piper-live — реальный Piper |
| UC N17-09 | - | DONE | voice_ext.py: JitterBuffer (seq, поколение, потолок задержки) | test_jitter |
| UC N17-10 | - | PART | voice_ext.py: normalize_duplex_events (стенд Moshi/PersonaPlex, изолирован) | test_misc. HOLD:models — веса Moshi/PersonaPlex/CSM не развёрнуты |
| UC N19-05 | - | DONE | media_ext.py: scene_cuts | tests/test_persona_media_ext.py::test_video |
| UC N19-06 | - | DONE | media_ext.py: align_transcript/what_is_here/seen_so_far/to_media_time | test_video |
| UC N20-03 | - | DONE | media_ext.py: parse_script/breakdown/rebuild_after_edit | test_script_music |
| UC N20-06 | - | DONE | media_ext.py: theme/check_score/midi_bytes | test_script_music. HOLD:synth — звучание требует разрешённого синтезатора |
| UC N20-07 | - | DONE | media_ext.py: mix_scene/wav_stereo (параметрические тоны, происхождение) | test_sound_radio |
| UC R11 | - | DONE | persona_ext.py: Continuity (снимок по проекту/версии, смена модели) | test_persona |
| UC REM09 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| V4-D09 | - | PART | voice.py+voice_ext.py | голос: STT/TTS/VAD/duplex — см. tests/test_all.py, test_voice_ext.py; живое — HOLD:server-live |
| V4-D19 | - | HOLD | — | HOLD:model — биометрия (голос говорящего) требует весов и согласия владельца; не реализовано |
| V4-D27 | - | HOLD | — | HOLD:hardware — проверка аппаратуры только на живом сервере (см. install.sh/discover_flux) |
| V7-Q05 | - | PART | studio.py/legal.py/vibe_code.make_spec | мастер-инструкции студий: контракты есть; тексты инструкций — владелец |
| V7-Q06 | - | PART | voice.py (Piper ru, Kokoro) + voice_ext.TTSQueue | tests/test_all.py; качество RU-голоса = HOLD:weights |
| V7-Q10 | - | HOLD | — | HOLD:hardware — проверка аппаратуры только на живом сервере (см. install.sh/discover_flux) |
| v4 §10 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| v7 §8 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| Глава 1 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| Глава 11 | - | PART | voice.py+voice_ext.py | голос/перебивание/эмоция: tests/test_voice_ext.py, test_all.py; живое HOLD:server-live |
| Глава 12 | - | PART | studio.py+media_orch.py+media_ext.py+vibe_code.py | творчество: логика+тесты; живые ComfyUI/ACE/веса HOLD:server-live |
| Глава 27 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| Закон 5 | - | DONE | common.ban во всех входах генерации: voice.tts, media_orch.submit, studio.* | tests/test_guard_gate.py |
| П3 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| П4 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| Проверка 10 | - | DONE | voice_ext.classify_overlap | test_overlap (одновременные реплики); живой звук HOLD:audio-live |
| Проверка 11 | - | DONE | media_ext.py: align_transcript/what_is_here/seen_so_far/to_media_time | test_video |
| C10G-UDWPSMNX8FK2-1BID624 | - | DONE | агрегат: закрывается V10E-06-01..07; legal.py (Corpus/guard/critic/oar_dossier) + legal_ext.py | tests/test_legal_ext.py, tests/test_all.py. Страновые пакеты/графы цитат — HOLD:corpus |
| C10G-UDWPSMNX8FK2-ACOGN4 | - | DONE | legal_ext.py: oar_branch (ветвь по дате формализации 11/12.06.2026; без даты — обе ветви + вопрос), case_chronology, country_info | test_oar. HOLD:corpus — текст ст.79(3) Рег. 2024/1348 не в корпусе, ветвь помечена условной |
| C10G-UDWPSMNX8FK2-C6R6BZ | - | DONE | legal_ext.py: CaseStore (изоляция дел, неизвестное явно, отзыв доступа после очереди, журнал только ID/хеши) | test_cases |
| V10E-06 | - | DONE | агрегат: закрывается V10E-06-01..07; legal.py (Corpus/guard/critic/oar_dossier) + legal_ext.py | tests/test_legal_ext.py, tests/test_all.py. Страновые пакеты/графы цитат — HOLD:corpus |
| V10E-06-01-T | - | DONE | legal_ext.py: DomainRegistry (одна загрузка на две вкладки, аренда при активной задаче, TTL, битый манифест=degraded) | tests/test_legal_ext.py::test_registry |
| V10E-06-02-T | - | DONE | legal_ext.py: CaseStore (изоляция дел, неизвестное явно, отзыв доступа после очереди, журнал только ID/хеши) | test_cases |
| V10E-06-03-T | - | DONE | legal_ext.py: NormEngine (редакция на дату+юрисдикцию, «источник не подтверждён», перепечатки, official vs consolidated) | test_norms. HOLD:corpus — сами тексты норм |
| V10E-06-04-T | - | DONE | legal_ext.py: EvidenceGraph (отрицание/приблизительность, расхождение двумя ссылками, пробел, дубль) | test_evidence |
| V10E-06-05-T | - | DONE | legal_ext.py: arbitrate/independence (официальное исключение сохраняется, гипотезы критика внутренние) | test_arbiter. HOLD:models — реальные два независимых исполнителя на разных весах |
| V10E-06-06-T | - | DONE | legal_ext.py: oar_branch (ветвь по дате формализации 11/12.06.2026; без даты — обе ветви + вопрос), case_chronology, country_info | test_oar. HOLD:corpus — текст ст.79(3) Рег. 2024/1348 не в корпусе, ветвь помечена условной |
| V10E-06-07-T | - | DONE | legal_ext.py: export_check/Exporter/recompute_on_date_change (один результат на версию, p50/p95) | test_export |
| C10G-KV9Z1XDCQYZQ-1FSE13G | - | DONE | агрегат/сценарии: короткий маршрут литерала (short_route), цитата справа (web_atlas.Reader.quote_target), VoiceEdit | tests/test_vibe_code.py, tests/test_web_atlas.py |
| C10G-KV9Z1XDCQYZQ-HVP1PZ | - | DONE | агрегат/сценарии: короткий маршрут литерала (short_route), цитата справа (web_atlas.Reader.quote_target), VoiceEdit | tests/test_vibe_code.py, tests/test_web_atlas.py |
| C10G-KV9Z1XDCQYZQ-V2N5Z9 | - | DONE | агрегат/сценарии: короткий маршрут литерала (short_route), цитата справа (web_atlas.Reader.quote_target), VoiceEdit | tests/test_vibe_code.py, tests/test_web_atlas.py |
| V10E-10 | - | DONE | агрегат/сценарии: короткий маршрут литерала (short_route), цитата справа (web_atlas.Reader.quote_target), VoiceEdit | tests/test_vibe_code.py, tests/test_web_atlas.py |
| V10E-10-01-T | - | DONE | vibe_code.py: VoiceEdit (контекст на начало реплики, intent_id только из финала, дубль/поправка, омоним=2 цели) | test_voice_edit. HOLD:live-ide — реальное STT-промежуточное и вкладки редактора |
| V10E-10-02-T | - | PART | vibe_code.py: accept_window (три фикстуры различаются) + windows_live()=HOLD | test_window. HOLD:windows-vm — снимок окна и UIA на живой Windows |
| V10E-10-03-T | - | DONE | vibe_code.py: integrate/combined_tree (A+B зелёные по отдельности, вместе красные) | test_integrate |
| V10E-10-04-T | - | PART | vibe_code.py: bind_element/preview_style/effective_style (экземпляр vs компонент, media, десктоп не меняется) | test_preview. HOLD:browser — реальный предпросмотр на двух ширинах |
| V10E-10-05-T | - | DONE | vibe_code.py: make_spec/change_goal/clarify (общие spec/code/test ID, устаревшая версия) | test_spec_and_bench |
| V10E-10-06-T | - | PART | vibe_code.py: Workbench (курсор, идемпотентная квитанция отмены, зависимые правки, миграция) | test_workbench. HOLD:windows-vm — сбой обновления на тестовой Windows |
| V10E-10-07-T | - | PART | vibe_code.py: cascade_metrics/short_route (p50/p95, первая попытка, отказ при критическом регрессе) | test_spec_and_bench. HOLD:data — замороженные реальные задания |
