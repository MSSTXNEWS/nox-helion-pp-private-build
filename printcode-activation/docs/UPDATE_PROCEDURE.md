# Процедура обновления NOX (STOP -> удаление старого -> загрузка нового -> полный запуск)

Источник: nox/orch/update_procedure.py (checklist). reference-only: исполнение на K1 — владелец.

| ID | Фаза | Что | Предохранитель | Свидетельство |
|---|---|---|---|---|
| UPD-00 | PRE | readiness --phase pre = READY; бэкап (архив кода и веса не трогаем) | read-only | readiness JSON |
| UPD-01 | A | STOP: stop.engage(reason) | fail-closed | state/STOP |
| UPD-02 | A | остановить службы bridge->web->cascade->brain->body (+workers/taskadmin) и дождаться не-запущенности | refonly | update_quiesced.json |
| UPD-03 | A | владелец проверяет quiesced и снимает STOP | OWNER | STOP отсутствует |
| UPD-04 | B | retention.plan: что удалить (COLD с источником), что держать (HOT+WARM+pinned), что HOLD | plan чистый | отчёт плана |
| UPD-05 | B | retention.apply: поштучно, журнал, только после quiesced | refonly+guard+quiesced | журнал DELETE_FILE |
| UPD-06 | C | download_plan HOT/WARM (pinned revision, лицензия AUTO_OK) и загрузка runner-ом | refonly+guard | манифест SHA |
| UPD-07 | C | residency.validate: 3 советника назначены, источник проверен; promote до HOT (VRAM+RAM) | guard | observed_hot=3 |
| UPD-08 | C | 3 ядра памяти (LONG/WORKING/TASK) доступны; чтение LONG после рестарта | read | verify_complete.cores |
| UPD-09 | D | ordered_bringup body->brain->cascade->web->bridge; health-хуки; откат при сбое | refonly+guard | journal BRINGUP_LAYER_OK |
| UPD-10 | D | verify_complete: все службы/роли/ядра/советники/Шаг0/осознанность на месте | read | complete=True |
| UPD-11 | D | readiness --phase post = READY; авто-цикл НЕ стартует, пока владелец не поставит STEP_CAP и не запустит loop | OWNER | readiness post |

## Действия ВЛАДЕЛЬЦА (код их не делает и не может)
- 1. подписать мандат (tools/owner_tool) и выставить NOX_OWNER_MAC_KEY_FILE
- 2. создать state/EXEC_ENABLED_BY_OWNER (после PREFLIGHT, readiness --phase pre = READY)
- 3. после фазы A и проверки «службы остановлены» — снять STOP (только владелец; код снять не может)
- 4. state/STEP_CAP=1, затем 3/6/10/15 по результатам замеров (лестница 1->15)
- 5. назначить 3 советника суперконтекста и подписать матрицу HOT/WARM/COLD (CAN-BLK-018/RULE-410)

## Порядок запуска (канон)
body -> brain -> cascade -> web -> bridge (+ taskadmin, workers); откат уже поднятых при сбое слоя (обратный порядок).

## Чего код НЕ делает
- не удаляет без проверенного источника (repo+SHA40+открытая лицензия), не трогает HOT/WARM/pinned-советников/PROTECTED_NO_PURGE/единственные копии/архив кода;
- не снимает STOP, не запускает автономный цикл, не поднимает ступень выше STEP_CAP владельца.
