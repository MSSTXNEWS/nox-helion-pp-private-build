# -*- coding: utf-8 -*-
# Новые ID единого формата <СЕМЕЙСТВО>-<NNN> (3 цифры, латиница). Поля: id, тип, название, документ, строка, связи, путь/порт, гейт, приоритет, факт, доказательство
F='ФАКТ_НА_СЕРВЕРЕ'; N='НЕТ_НА_СЕРВЕРЕ'; U='НЕ_ПРОВЕРЕНО'
def r(id,typ,name,doc,line,links,path,gate,prio,fact,ev): return dict(id=id,typ=typ,name=name,doc=doc,line=line,links=links,path=path,gate=gate,prio=prio,fact=fact,ev=ev)
NEW=[]
A=NEW.append
# ---- K1P: порты/роли
P=[('8104','mind/BODY Inkling-2-Mini-Prime v1.1 Q4_K_M + mmproj Q8',F,'res_lane-c1 (HTTP 200; процесс --port 8104 --alias nox, 22:39Z 18.12); res_lane-live9 up (01:00Z 19.12)','EL-11,HYP-014,MODEL-001'),
('8110','think/S0 T-pro-it-2.1 Q5_K_M',F,'res_lane-c1 (200; alias nox-s0)','MODEL_SLOTS_TRUTH'),
('8111','analyze/A1 Nemotron-Cascade-2-30B-A3B (ik_llama)',F,'res_lane-c1 (200; alias nox-a1, pid 1875338); res_lane-live9 top cpu','A-07,INVA-007'),
('8112','reflex/A2 Bolt-E4B',F,'res_lane-c1 (200; alias nox-a2)','MODEL_SLOTS_TRUTH'),
('8115','translate Hy-MT3-7B Q8',F,'res_lane-c1 (200; alias nox-tr). Оговорка: res_lane-chk9 — translator «unspecific error: up», res_lane-sp7 — finish_reason=length','E-003'),
('8120','guard Llama-Guard-3-1B (роль nox_role_guard)',F,'res_lane-c1 (200; pid 1806177 --alias guard)','SAF-*,P-в'),
('8121','nox_guard_q3 (Qwen3Guard)',F,'res_lane-px2 (nox_guard_q3 RUNNING, q3_url=8121); res_lane-c1 (200)','INVB-005'),
('8200','LiteLLM-прокси (11 алиасов)',U,'КОНФЛИКТ: res_lane-c1 8200=000 (22:39Z 18.12) vs res_lane-live9 8200:up (01:00Z 19.12); в одном снимке не подтверждено','EL-09,KEY-001'),
('8290','llama-swap v284 (порт)',F,'res_lane-live9 (8290:up). Политика свопа/YIELD≤2с НЕ доказана (см. EL-11)','EL-11,INVA-008'),
('8091','порт 8091 (назначение в каноне не раскрыто)',F,'res_lane-live9 (8091:up); назначение — НЕ_ПРОВЕРЕНО','—'),
('18091','порт 18091 (назначение в каноне не раскрыто)',F,'res_lane-live9 (18091:up); назначение — НЕ_ПРОВЕРЕНО','—'),
('8500','Ателье :8500 (студия фото)',N,'res_lane-live9 (8500:down)','EL-16,INVA-001'),
('8081','Резонанс D02 через caddy',U,'нет res-линии','EL-18,INVB-023'),
('8790','razum_service (паспорт) / web_research STOPPED (канон)',U,'КОНФЛИКТ занятости порта паспорт↔канон; на K1 не снимался','CONF-026'),
('8097','ROUTE-001 «маршрут main» (E-004: исправить на :8104)',U,'нет res-линии','E-004'),
('8300','CLIProxyAPI (Олимп, HOLD по P-г)',U,'нет res-линии; по каноне HOLD','EL-09,INVA-031'),
('8210','nox_megactx',U,'нет res-линии','LV-*,W-01'),
('9109','nox_metrics',U,'нет res-линии','W-08'),
]
for i,(p,n,f,e,l) in enumerate(P,1):
    A(r(f'K1P-{i:03d}','порт/роль K1',f':{p} — {n}','Часть O1/Q-G1 канона; pp_facts','O1',l,f'127.0.0.1:{p}','AUTO (read-only проверка)','P0' if p in('8104','8200','8290','8500') else 'P1',f,e))
# ---- K1S: службы
S=[('supervisor: всего 64, RUNNING 60, EXITED 2, STOPPED 2',F,'res_lane-live9 (01:00Z), res_lane-ca1 (sup_total 64, sup_running 60)','supervisorctl status'),
('nox_swarm_247 (engine) RUNNING, версия SWARM_247_V9, pid 2390848',F,'res_lane-swa9, res_lane-aud2','supervisorctl; state/swarm/swarm_247_status.json'),
('swarm_100ch RUNNING: каналов 100/100 активны, очередь 4449 = done 4449',F,'res_lane-swa9 (channels_total 100, active 100, queue 4449, done 4449)','state/swarm/channels_100_status.json'),
('swarm_247: wave_done 172, ok 136, fail 36',F,'res_lane-swa9','state/swarm/swarm_247_status.json'),
('Пулы nox_pod_0…nox_pod_9 RUNNING',F,'res_lane-swa9','/etc/supervisor/conf.d/nox_pod_{0..9}.conf'),
('Proposal promoter: promoted_total 4560, pid 2713134',F,'res_lane-promon1 (00:35Z); res_lane-promoff (4557)','state/proposals/'),
('Proposal promoter: «остановлен владельцем 19.12» (meas1) vs перезапущен в 00:35Z (promon1)',U,'КОНФЛИКТ res-линий; текущее состояние не установлено','ps | grep promoter'),
('nox_sleep_daemon RUNNING pid 2295124',F,'res_lane-aud2; res_lane-swa9','supervisorctl'),
('nox_247_watchdog RUNNING pid 2391221',F,'res_lane-aud2','supervisorctl'),
('gem_bridge RUNNING pid 2321219',F,'res_lane-aud2','supervisorctl'),
('nox_svc_selfheal и nox_svc_selfimprove RUNNING',F,'res_lane-swa9','/workspace/nox/services/nox_svc'),
('nox_selfheal (дубль) STOPPED, nox_model_manager STOPPED',F,'res_lane-live9; res_lane-swa9 (Dec 18 03:07 PM)','supervisorctl'),
('jupyter EXITED, pyworker EXITED (17.12 21:54)',F,'res_lane-live9, res_lane-ca1, res_lane-inv4','supervisorctl'),
('nox_subagents/scaler (task_admin.py, scaler.py в top cpu)',F,'res_lane-c1','ps'),
('Heartbeat-сервисы: hb OK 66, NOT_IMPLEMENTED 34 (из 100)',F,'res_lane-meas1 (T10)','state/selfheal/hb_*.json'),
('CRON nox_seed_backup: синтаксис OK, строка «17 1 * * *»',F,'res_lane-cron1; res_lane-prom1','/etc/cron.d/'),
('nox_drive_channel / nox_control_poll (поллер канала, EL-01)',U,'нет res-линии именно по этим службам','supervisorctl status nox_drive_channel nox_control_poll'),
('nox_unhold (режим diagnose на 18.12 14:19Z; текущий режим не снят)',U,'Часть Q-G1/O2-3 (res_sv-unhold-4, 18.12); свежей линии нет','state/unhold/'),
('nox_runtime_optimizer (MODEL_CENSUS устарел: MODEL-001=Qwen3.6)',U,'Часть Q-H2 (18.12); свежей линии нет','supervisorctl'),
]
for i,(n,f,e,p) in enumerate(S,1):
    A(r(f'K1S-{i:03d}','служба/процесс K1',n,'Часть O1/Q-G1 канона; pp_facts','O1','EL-01,EL-02,EL-05',p,'AUTO (read-only проверка)','P1',f,e))
# ---- K1M: модели/каталоги
M=[('models/cascade17: 103G, подкаталоги A1,A2,EXTRA,S0_S1_S2,SEARCH,TRANSLATOR…',F,'res_lane-inv4','/workspace/nox/models/cascade17','EL-11'),
('models/flux: ПУСТО (0)',N,'res_lane-inv4 (0 models/flux)','/workspace/nox/models/flux','INVA-001,INVA-002'),
('models/trained_synergy 17G, memory 11G, guard 11G (каталоги есть; состав не вскрыт)',F,'res_lane-inv4 (models top) — наличие каталогов; содержимое НЕ_ПРОВЕРЕНО','/workspace/nox/models/','INVB-024'),
('Flint v1.1 Q4_K_M — запущена ли',U,'в res-линиях нет ни одного упоминания Flint',':8290 профиль flint','INVB-001,EL-11'),
('T-Search Q5_K_M — переключение R0/R1',U,'нет res-линии (каталог SEARCH существует)','models/cascade17/SEARCH','INVB-002'),
('Qwen3.8-27B UD-Q4_K_M «уже на K1»',U,'канон J2 заявляет; в models/ в замере задания не найден; res-линии нет','models/','INVA-027,EL-20'),
('Свод на весах PairRM/gen_fuser_3b/skywork-reward (models/judge, svod)',U,'нет res-линии','models/judge, models/svod','INVB-004,EL-10'),
('REGISTRY.json: 20 записей',F,'res_lane-inv4 (features REGISTRY 20)','/workspace/nox/features/REGISTRY.json','EL-03,INVB-009'),
('swap-конфиги llama-swap-canon-v6.yaml и llama-swap-v6-warm.yaml — файлы есть; warm = candidate, not running',F,'res_lane-inv4; res_lane-swa9 (G-V6-03)','/workspace/nox/config/','EL-11'),
]
for i,(n,f,e,p,l) in enumerate(M,1):
    A(r(f'K1M-{i:03d}','модель/каталог K1',n,'Часть O/Q-G канона; pp_facts; инвентарь','O1',l,p,'AUTO (read-only проверка)','P0' if 'Flint' in n or 'flux' in n else 'P1',f,e))
# ---- K1R: реестры/состояния
R=[('TaskAdmin: 25 320 записей (done 15175, obsolete 4690, needs_contract 4473, open 719, review_failed 172, needs_advisor 56, foreground_closed 34, foreground_open 1)',F,'res_lane-ta7; res_lane-ca1','/workspace/nox/state/task_admin/registry.json','EL-08,F1-06'),
('Канон→реестр: canon_ids 1227, registry_tokens 6598, covered 26, gap_cards 1201',F,'res_lane-cg3','state/proposals/canon_gap/cards.jsonl','W-16,W-15'),
('OWNER_QUEUE: BLK-K1-02/08/12/14/18, owner_dec_n 19',F,'res_lane-ca1','state/unhold/OWNER_QUEUE.md','EL-21'),
('Канарейка и «Семя»: canary_20261219_0025.tgz, seed_20261219_0025.tgz',F,'res_lane-el04','/workspace/nox/state/omni/backups/','EL-04'),
('Замеры T1/T2/T8/T10 OK; T5 НЕ пройден (brier 0.244 > baseline 0.2085, resolved 27)',F,'res_lane-meas1; res_lane-cal8','state/mind/measure_sv_1.json; v8_3_receipt.json','LV-*,W-13'),
('Ресурсы: SSD свободно ≈104 GiB; RAM 125 ГБ; GPU used 23881/24536 MiB (строка live9)',F,'res_lane-el04; res_lane-live9. РАСХОЖДЕНИЕ с каноном (49152 MiB) — см. CONF-025','nvidia-smi; df -h /workspace; free -g','OM-001..010'),
('omni_v3_receipt.json (EL-05)',N,'res_lane-ca1 (omni_v3_receipt: MISSING)','state/omni/omni_v3_receipt.json','EL-05'),
('governor_live.json (EL-06)',N,'res_lane-ca1 (governor_live: MISSING)','state/governor/governor_live.json','EL-06'),
('swarm_10k_status.json (EL-07)',N,'res_lane-ca1 (swarm_10k: MISSING)','state/omni/swarm_10k_status.json','EL-07'),
('state/quarantine (MCP-карантин, EL-15): EMPTY/MISSING',N,'res_lane-ca1 (el15: EMPTY/MISSING)','/workspace/nox/tools/mcp_quarantine/','EL-15'),
('Лексикон /v7/lexicon (EL-17): порт 000, lexicon пуст',N,'res_lane-ca1 (el17: lexicon "", v7_lexicon_port "000")',':8115 / lexicon.sqlite','EL-17'),
('soul_memfs (daily,lessons) и сон (sleep_report_latest.md, sleep_schedule.json, organism_sleep.json) — частично',F,'res_lane-ca1 (el13). Критерий EL-13 «Сон дня + git diff + T7» НЕ доказан','/workspace/nox/soul_memfs/','EL-13'),
('Квитанция v8_3 / измерения T1–T10 по полному списку',U,'читались только фрагменты (meas1)','state/mind/','LV-*'),
]
for i,(n,f,e,p,l) in enumerate(R,1):
    A(r(f'K1R-{i:03d}','реестр/состояние K1',n,'Часть O/Q-G канона; pp_facts','O1',l,p,'AUTO (read-only проверка)','P0' if f!=F or 'MISSING' in e else 'P1',f,e))
