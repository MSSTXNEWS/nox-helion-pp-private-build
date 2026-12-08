# NOX HELION — SuperCode Only, канон v12.13 (08.12.2026)

РЕШЕНИЕ ВЛАДЕЛЬЦА: внутриядерные сообщения не содержат обычный текст, свободные промпты, JSON задач или названия статусов. Только числовой SuperCode, точно соответствующий действующему паспорту.

Важно: человеку и внешним инструментам нужен текст. Его обрабатывают только EDGE-адаптеры и изолированные контент-хранилища. Внутренние ядра передают не текст, а канонические Code64, числовые версии/флаги, идентификаторы объектов и ссылки с ACL. Модельный inference-adapter по авторизованной ссылке получает содержимое для токенизации и генерации. Технический исходный код и документированный паспорт остаются читаемыми вне межмодульного транспорта.

### Единственная каноническая таблица

- `deploy/nox_supercode_v12_contract.json`, immutable Git blob d8c0dce6d8be7173b8767b00b2b96c66a392f725.
- 4 524 зарегистрированных Code64, 74 namespace, 38 оригинальных opcode 4097–4134. У каждого Code64 high_u32=namespace_num и low_u32=FNV1a_32(ASCII stable ID). Проверяется полная уникальность и неизменность реестра.
- Экспериментальные opcode 10–160 из отдельного SuperCode v5 НЕ являются альтернативными штатными командами; только 4097–4134. Новый opcode сначала нужно официально внести в единственный канон с проверкой конфликтов и выпуском.
- ID `NX26-SELF-001…100` — требования в документе, пока НЕ значения runtime Code64 и не новые TaskID.

### Бинарный ABI и безопасность

- Binary envelope (52 bytes, network-order): `!IHHQQQQIII`: magic:u32, version:u16, opcode:u16, registered_code64:u64, object_ref:u64, trace_ref:u64, task_ref:u64, stop_epoch:u32, flags:u32, CRC32:u32.
- CRC32 проверяет повреждения, не является криптографической аутентификацией или ToolGrant.
- Без `OwnerPort`/CAS/fence/ACL никакой opcode не имеет прав на внешний эффект. `task_ref` — только ссылка на исходный TaskID, не новая задача и не разрешение.
- Внутренние сообщения должны быть фиксированными бинарными структурами. Текст/JSON отклонять на уровне кодека; в логи писать только код ошибки, trace_ref, версии и время.
- Удалять произвольное содержимое и секреты нельзя; S03 остаётся единственной авторитетной памятью и хранит разрешённый контент за ссылками.

### Код и пути

- Схема: `deploy/nox_supercode_only_v12_13.json` (SOURCE CANDIDATE).
- Компилятор + строгий кодек: `deploy/nox_supercode_binary_v12_13.py`.
- Выход на K1 при фактической авторизованной компиляции: `/workspace/nox/state/nox_supercode_v12_13/registry.nxb` (только бинарные u64/u16 + digest).
- Предыдущая карта 176: `deploy/nox_passport_integrated_v12_12.json` (unchanged).
- Дополнение SelfMind 100: `deploy/nox_selfmind_100_v12_13.json` (человеко-читаемый реестр требований, НЕ runtime протокол).
- Индекс следующего паспорта `deploy/nox_passport_integrated_v12_13.json` (инварианты, исходные ссылки, ABI).

### Группы SelfMind — канонические opcode, не новые

SM01 | READ_RUNTIME_STATE=4121; RECONCILE_REGISTRY=4133; LOAD_CONTEXT=4101; FINAL_RECHECK=4116
SM02 | WATCH_HEARTBEAT=4132; READ_RUNTIME_STATE=4121; STOP_SCOPE=4120; RESERVE_GPU=4123; YIELD_GPU=4124
SM03 | RECONCILE_REGISTRY=4133; STEP0_DEPS=4099; STEP0_ACCEPTANCE=4100; OPPORTUNITY_SCOUT=4106
SM04 | CODE_STAGE_PATCH=4128; CODE_TEST=4129; CODE_REVIEW=4130; CODE_ROLLBACK=4131
SM05 | STEP0_GOAL=4098; WAVE_DISPATCH=4107; MERGE_CONTRIBUTIONS=4112; SYNTHESIZE=4113; LOAD_CONTEXT=4101
SM06 | ROUTE_MODEL=4122; COMPRESS_CONTEXT=4127; CODE_TEST=4129; CHECK_SOURCE=4103
SM07 | WAVE_DISPATCH=4107; ADVISOR_SUBMIT=4104; WAVE_REVIEW=4110; GET_ACCEPTED_TASK=4134
SM08 | LOAD_CONTEXT=4101; CHECK_SOURCE=4103; COMBANK_ACCEPT=4117; SAVE_S03_MEMORY=4119
SM09 | WEB_RESEARCH=4105; FETCH_SOURCE=4102; CHECK_SOURCE=4103; RELEASE_RESPONSE=4118
SM10 | WATCH_HEARTBEAT=4132; RECONCILE_REGISTRY=4133; FINAL_RECHECK=4116; STOP_SCOPE=4120

### Порядок физической интеграции без остановки NOX

1. Source SHA и независимый CI: все 4 524 Code64 пересчитать по FNV и проверить 38 opcode, бинарный encode/decode и негативные случаи.
2. В K1 один существующий поллер получает pinned слот; только компилирует бинарный реестр (не меняет работающие службы).
3. Единый EDGE адаптер кодирует пользовательский текст/файлы в защищённый `object_ref`; payload внутри ядра запрещён.
4. В песочнице проверить C01–C08 и 32 кластера на бинарном протоколе, затем канареечный тест работающих 15 AUTO.
5. Системы ролей, консилиум, Vibe Coding и MicroSchool обмениваются только числовыми кодами и ссылками. Все внешние ToolEffects — через прежний OwnerPort.
6. Independently accepted TaskID/COMBANK/S03 + p95 ответов + rollback, прежде чем заменять legacy-коммуникации.
7. Планы самозапуска/самодописания не могут изменять OwnerPort, STOP, COMBANK, S03 и канон без разрешённого релиза.

СТАТУС: исходный код опубликован либо подготовлен в репозитории; нативная компиляция на K1, переключение работающего внутреннего транспорта и физические AUTO15 НЕ АТТЕСТОВАНЫ. Нельзя считать 100 идей рабочими сервисами только из-за наличия паспорта.
