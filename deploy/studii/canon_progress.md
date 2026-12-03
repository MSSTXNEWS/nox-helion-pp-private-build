# canon_progress — кодер B (студии), ветка ops-activate

Источник: deploy/canon_tasks/distribution.json (code_studii, 173 ID) + tasks.jsonl. Статусы: **DONE** — реализовано и покрыто локальным тестом на синтетике; **PART** — логика+тест есть, живая часть = HOLD(тег); **HOLD** — не реализуемо без внешнего (причина); **REF** — сводная/идейная карточка, закрывается дочерними ID или чужой зоной (не засчитана как выполненная).

Итого (строк): DONE=101, HOLD=5, PART=37, REF=30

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
| F22 | - | DONE | cinema_ext.py: MediaLibrary (resume, дорожка, субтитры датированные, diff_subs) | test_library. HOLD:browser — видеоплеер |
| F26 | - | DONE | cinema_ext.py: Cast (отправлено != подтверждено; возобновление с подтверждённого кадра 12 с) | tests/test_cinema_ext.py::test_cast. HOLD:browser — реальный ТВ/Windows |
| F27 | - | DONE | cinema_ext.py: HistoricCatalog (чтение да; выпуск/продвижение=HOLD пауза) | test_catalog_showcase_nav |
| F29 | - | PART | voice_ext+voice.py | RU↔ES голос: перебивание/очередь — логика; перевод/живой голос HOLD:server-live |
| F31 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| F37 | - | DONE | cinema_ext.py: cine_nav (цель->таймкоды, без цели HOLD) | test_catalog_showcase_nav |
| F40 | - | DONE | cinema_ext.py: skills_showcase (опционально, только verified) | test_catalog_showcase_nav |
| J02 | - | PART | voice.py+voice_ext.py | выбор ядра/голос RU/ES/прекращение воспроизведения: Utterance.barge_in; живое HOLD |
| J04 | - | PART | media_ext.py (таймкоды, эпизоды, сцены) + web_atlas.Reader | плеер/субтитры/таймкод: логика+тесты; видеоплеер/фильмы/киноклуб 5 персон — UI дизайнера, HOLD:browser + HOLD:media-files |
| J07 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| J10 | - | DONE | cinema_ext.py: HistoricCatalog (чтение да; выпуск/продвижение=HOLD пауза) | test_catalog_showcase_nav |
| L10 | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| C10G-2EVI0WAW5P7L-1697JT1 | - | DONE | cinema_ext.py: PhotoStudio (оригинал, область, +/- описание, варианты, экспорт, neighbors_untouched, ban) | test_photo. HOLD:server-live — визуальный советник/FLUX |
| C10G-2EVI0WAW5P7L-1CYI6Z1 | - | DONE | workspace_ext.py: WorkBoard (карточки, перезагрузка, конфликт версий, результат+файл) | test_work. HOLD:browser — drag-and-drop в живом UI; канбан/Гант-вид — дизайнер |
| C10G-2EVI0WAW5P7L-1DCYB4Z | - | DONE | workspace_ext.py: reading_order/cell_headers/tab_order_check | test_reading. HOLD:browser+audio-live — реальный экранный диктор |
| C10G-2EVI0WAW5P7L-1I03T69 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| C10G-2EVI0WAW5P7L-1U0RFX4 | - | DONE | workspace_ext.py: Resonance (переход сохраняет вопрос, возврат) | test_resonance |
| C10G-2EVI0WAW5P7L-2YS41T | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| C10G-2EVI0WAW5P7L-A0SDVJ | - | DONE | media_orch.py: StreamMarks (метки, поток с message_id, один результат) | test_marks |
| C10G-2EVI0WAW5P7L-IDIEZQ | - | DONE | media_orch.py: StreamMarks (метки, поток с message_id, один результат) | test_marks |
| C10G-2EVI0WAW5P7L-ODGM2C | - | DONE | voice_ext.py: classify_overlap (угу/ajá=фон, стоп=прерывание, side_talk, tv) | test_overlap |
| C10G-2EVI0WAW5P7L-QIVS6Q | - | PART | web_atlas.py (Atlas/Reader/Notices) + vibe_code.make_spec | экранные/WORK/PPTX/читалка-идеи: серверная логика; экраны и PPTX/PDF-экспорт — дизайнер (web), HOLD:browser |
| C10G-2EVI0WAW5P7L-S7V7AK | - | DONE | workspace_ext.py: tutor_step/tutor_apply (вопрос при первом фильтре, правка таблицы только с согласием) | test_tutor |
| C10G-2EVI0WAW5P7L-UJM03J | - | PART | workspace_ext.py: render_plan/hit_targets (MAX/ECO/reduced motion, 44 px) | test_visual. HOLD:browser — реальный сценарий кадра |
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
| I37 | - | DONE | workspace_ext.py: CommandBus (страница публикует команды+выбранный объект; доступность=обработчик; Ctrl+K palette) | tests/test_workspace_ext.py::test_commands. HOLD:browser — живая страница |
| I38 | - | DONE | workspace_ext.py: WorldBoard (постоянные o-N/l-N, без переиспользования, дамп/загрузка) | test_world |
| I39 | - | DONE | workspace_ext.py: EventEffect (только событие с ts; нет данных/устарело = без анимации) | test_event_effect |
| I42 | - | DONE | workspace_ext.py: ThemeControl (5 тем, общие color/density/motion, reduced-motion) | test_themes |
| I43 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| I44 | - | DONE | voice_ext.py: classify_overlap (угу/ajá=фон, стоп=прерывание, side_talk, tv) | test_overlap |
| I45 | - | DONE | cinema_ext.py: apply_orientation/media_roundtrip (EXIF 90°, тон 440 Гц, 2 с, раздельные time/color) | test_media_roundtrip. HOLD:server-live — ffmpeg/ComfyUI |
| I47 | - | DONE | workspace_ext.py: ResearchSpace (вопрос, источники, дословные выдержки, гипотезы supported/contested/unsupported) | test_research |
| I48 | - | DONE | cinema_ext.py: MediaLibrary (ID от содержимого, дорожка, субтитры, точка) | test_library |
| I50 | - | DONE | workspace_ext.py: Objects (тип+содержание+история+операции; команда по ID, версия) | test_objects |
| I51 | - | DONE | workspace_ext.py: Objects (тип+содержание+история+операции; команда по ID, версия) | test_objects |
| I52 | - | DONE | workspace_ext.py: sketch_to_requirements (области->требования с координатами/подписями, уточнения, перекрытия) | test_sketch |
| I55 | - | DONE | workspace_ext.py: book_answer (издание+место, без спойлеров по главам, дословно vs толкование) | test_book. HOLD:corpus — реальное издание |
| I70 | - | DONE | persona_ext.py: Taste (положит./отрицат. пример, область, версии) | test_persona |
| I81 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| I83 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| I84 | - | DONE | cinema_ext.py: Story (сцена, развилки, субтитры, версия сценария, stale) | test_story |
| C10G-QU5F309KKXHT-2LEDB5 | - | DONE | cinema_ext.py: merge_edits (сход в обоих порядках, конфликт), ExternalWrite (отзыв до записи, журнал) | test_dual_edit/test_external |
| C10G-QU5F309KKXHT-76PT0J | - | DONE | cinema_ext.py: observation/zoom/measure/same_start_different_branch | test_observation. HOLD:data — реальный контрольный набор |
| C10G-QU5F309KKXHT-IL7XK0 | - | DONE | voice_ext.py: Utterance (generation/utterance/chunk, synth vs played vs heard, поздние пакеты) | test_heard_accounting |
| C10G-QU5F309KKXHT-Q9QOQU | - | DONE | persona_ext.py: fuse_signals/Preference | test_persona |
| C10G-QU5F309KKXHT-RI475X | - | DONE | cinema_ext.py: admit_module (вход, состояние, результат, откат, экспер. политика с выключателем) | test_admit |
| UC AI08 | - | HOLD | — | HOLD:external — внешняя система (Mistral Vibe / Hume EVI): API-ключ/доступ не заводились; шаг разведчика (models) |
| UC AI21 | - | HOLD | — | HOLD:external — внешняя система (Mistral Vibe / Hume EVI): API-ключ/доступ не заводились; шаг разведчика (models) |
| UC AI24 | - | PART | voice_ext.py: normalize_duplex_events (стенд Moshi/PersonaPlex, изолирован) | test_misc. HOLD:models — веса Moshi/PersonaPlex/CSM не развёрнуты |
| UC AI25 | - | PART | voice_ext.py: normalize_duplex_events (стенд Moshi/PersonaPlex, изолирован) | test_misc. HOLD:models — веса Moshi/PersonaPlex/CSM не развёрнуты |
| UC D19 | - | PART | media_ext.py: Radio/crossfade, neuro_music_backend()=HOLD | test_sound_radio. HOLD:neuro-backend |
| UC D22 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| UC D26 | - | DONE | persona_ext.py: living_state/apply_affect | test_persona |
| UC I37 | - | DONE | workspace_ext.py: CommandBus (страница публикует команды+выбранный объект; доступность=обработчик; Ctrl+K palette) | tests/test_workspace_ext.py::test_commands. HOLD:browser — живая страница |
| UC I44 | - | DONE | voice_ext.py: classify_overlap (угу/ajá=фон, стоп=прерывание, side_talk, tv) | test_overlap |
| UC I45 | - | DONE | cinema_ext.py: apply_orientation/media_roundtrip (EXIF 90°, тон 440 Гц, 2 с, раздельные time/color) | test_media_roundtrip. HOLD:server-live — ffmpeg/ComfyUI |
| UC I48 | - | DONE | cinema_ext.py: MediaLibrary (ID от содержимого, дорожка, субтитры, точка) | test_library |
| UC I70 | - | DONE | persona_ext.py: Taste (положит./отрицат. пример, область, версии) | test_persona |
| UC I84 | - | DONE | cinema_ext.py: Story (сцена, развилки, субтитры, версия сценария, stale) | test_story |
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
| V4-D09 | - | DONE | voice_eval.py: wer/cer/asr_report/tts_report/voice_compare (раздельно, без общей оценки) | tests/test_voice_eval.py. HOLD:server-live — живые Whisper/Piper |
| V4-D19 | - | HOLD | — | HOLD:model — биометрия (голос говорящего) требует весов и согласия владельца; не реализовано |
| V4-D27 | - | HOLD | — | HOLD:hardware — проверка аппаратуры только на живом сервере (см. install.sh/discover_flux) |
| V7-Q05 | - | DONE | voice_eval.py: role_contract (вход/выход, метка rules/weights/prompt = фактическая) | test_role. Тексты инструкций — владелец |
| V7-Q06 | - | PART | voice.py (Piper ru, Kokoro) + voice_ext.TTSQueue | tests/test_all.py; качество RU-голоса = HOLD:weights |
| V7-Q10 | - | HOLD | — | HOLD:hardware — проверка аппаратуры только на живом сервере (см. install.sh/discover_flux) |
| v4 §10 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| v7 §8 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| Глава 1 | - | REF | сводная/разведка/вне кода студий: закрывается дочерними ID, зоной razum/models/NOX-selfwork либо разведчиком | нет отдельного кода; см. примечание ниже |
| Глава 11 | - | PART | voice.py+voice_ext.py+voice_eval.py: barge_in (RU «Стоп…»/ES «Espera…», эхо != пользователь) | test_barge. HOLD:audio-live — штатные вход/выход звука |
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


## Заход 2 (кодер B)
Новые модули: workspace_ext.py, cinema_ext.py, voice_eval.py (+ tests/test_workspace_ext.py, test_cinema_ext.py, test_voice_eval.py). Переведено PART->DONE: 32 строк (уникальных ID: 28); PART с уточнённым покрытием: UJM03J, Глава 11. Новых ID сверх distribution.json нет (все 173 уже в таблице). Остаются PART/HOLD — только по живому (browser/server-live/audio-live/windows-vm/data/weights/corpus/vendor).


## Заход 3 (кодер B): единая служба studii_service.py (:8791)
Служба собрана поверх готовых модулей (без их изменения): `studii_service.py` (+ `studii_bringup.sh`, install.sh, slot7/slot8, tests/test_service.py — 8 интеграционных тестов на фейк-серверах). Три запрета (`common.ban`) проверяются по ВСЕМ текстовым полям тела ДО любого обработчика/генератора; нет весов/ComfyUI/сервера -> HOLD в JSON (служба не падает). /health: flux/GigaAM/piper/whisper/ComfyUI ready|HOLD, юр-корпус (ru/es), обучение GATED.

Ручки -> модуль -> ID, которые служба замыкает как рабочую точку входа (живая часть остаётся HOLD с тем же тегом):
| Ручка | Модуль | ID / что закрывает |
|---|---|---|
| /voice/stt /voice/tts /voice/vad /voice/respond | voice.py | #16 голос (STT GigaAM/whisper, Piper ru, VAD, диалог); HOLD:audio-live/server-live |
| /studio/photo /studio/video /studio/write | studio.py | #17 студии (flux/ComfyUI/писатель); HOLD:server-live, weights |
| /legal/search /legal/case /legal/oar /legal/guard | legal.py (Corpus/asylum_check/oar_dossier/guard) | #18 юр-студия РФ+ES (V10E-06-* как доступный сервис); HOLD:corpus |
| /sensorium /persona /persona/initiative | sensorium.py | #20 сенсориум/персона (PAD, инициатива, тихие часы) |
| /media/submit /media/get /media/profiles | media_orch.py | V10E-03, V10E-03-01 (идемпотентность request_id, проект-изоляция, дедлайн/resume); HOLD:server-live (:8500) |
| /health | все | статус студий; обучение GATED (TRAIN_OK не создаётся) |
Новых DONE-статусов в таблице не добавлено (служба — обвязка; живые части по-прежнему HOLD).
Найдено и обойдено в обёртке (модуль не менялся): `legal.guard` вычисляет `status` до подстановки пометок — служба выравнивает на FLAGGED при `unverified`.
