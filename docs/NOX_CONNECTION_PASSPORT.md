# NOX · ПАСПОРТ ПОДКЛЮЧЕНИЯ К СЕРВЕРУ

Дата: 2026-12-04 · ветка ops-activate. В документе только пути, адреса, порты, команды и ИМЕНА секретов. Секретных ЗНАЧЕНИЙ здесь нет и быть не должно (токены, ключи, пароли, Drive-creds хранятся локально, не коммитятся). Шаблон имён: `deploy/nox_secrets.env.example`.

## 1. Сервер (SSH)
- Вход: `ssh -p 24445 root@ssh7.vast.ai` (с ПК владельца; хост vast.ai-контейнер).
- Приватный SSH-ключ: файл на ПК владельца в `C:\Users\user1\.ssh\` (имя файла у владельца; в репо не хранится; значение не записывать). Используется флагом `-i <путь к ключу>` в ssh/scp, либо ssh-agent.
- Рабочая директория: `/workspace/nox` (репо-клон управления: `/workspace/nox/control_repo`, venv: `/workspace/nox/venv`, состояние: `/workspace/nox/state`, логи служб: `/workspace/nox/agent/out`).
- supervisor: `supervisorctl status` (список служб), `supervisorctl reread && supervisorctl update` (подхватить конфиги), `supervisorctl restart <имя>`. Конфиги: `/etc/supervisor/conf.d/*.conf`.

## 2. GitHub-канал управления (основной, автономный)
- Репо `MSSTXNEWS/nox-helion-pp-private-build`, ветка `ops-activate`.
- Исполнитель кладёт команду в `control/slotN.cmd` и пушит: `git fetch -q origin ops-activate && git reset --hard -q origin/ops-activate`, правка, `git commit`, `git push origin HEAD:ops-activate` (на reject повторить). В `web-live` не пушить.
- Поллер `deploy/nox_control_poll.py` в supervisor, служба `nox_control_poll`: `while true; do /workspace/nox/venv/bin/python /workspace/nox/ops/nox_control_poll.py; sleep 30; done`. Каждый проход: `git fetch --depth 1 origin ops-activate && git reset --hard origin/ops-activate` в `/workspace/nox/control_repo`; исполняет изменённые (по sha256) `control/slot*.cmd` в числовом порядке из `/workspace/nox`; таймаут слота 900с (env `NOX_SLOT_TIMEOUT`), убивает process-group; слот, начатый >=2 раз без завершения, пропускается; v3: heartbeat `state/poller.hb` и flock `state/poller.lock` (один проход одновременно); `--skip=slotN.cmd` помечает выполненным без запуска.
- Вывод слота: `/workspace/nox/control_reports/slotN.txt`; журнал поллера: `/workspace/nox/control_reports/poller.log`; курсор: `/workspace/nox/state/control_hashes.json`, `control_inflight.json`. Логи службы: `/workspace/nox/agent/out/nox_control_poll.log|.err`.
- Долгие задачи в слоте запускать через `nohup ... &`, иначе упрётся в таймаут 900с.
- Токен GitHub: ИМЯ переменной `GH_TOKEN` (окружение исполнителя; значение не записывать). У исполнителя доступ write (push слотов). На сервере доступ только на чтение (pull); поллер использует URL без токена в коде, учётные данные read-only лежат в git-конфигурации сервера (проверка без раскрытия: `git -C /workspace/nox/control_repo config --get remote.origin.url | sed 's#//[^@]*@#//***@#'`). Никогда не коммитить и не печатать токен.

## 3. PC-мост (отчёты через ПК владельца)
- ПК Windows владельца, папка `C:\Users\user1\NOX\PCLINK\server`. Основная сессия Claude читает её через мост устройства (`mcp__remote-devices__device_list_dir` / `device_stage_files`, корень = connectedFolders).
- PowerShell-петля (scp каждые 30с; `<KEYFILE>` = имя приватного ключа в `.ssh` владельца):

```powershell
$d="C:\Users\user1\NOX\PCLINK\server"; New-Item -ItemType Directory -Force $d | Out-Null; while($true){ scp -P 24445 -i "$env:USERPROFILE\.ssh\<KEYFILE>" -o StrictHostKeyChecking=accept-new -r root@ssh7.vast.ai:/workspace/nox/control_reports/. $d\; scp -P 24445 -i "$env:USERPROFILE\.ssh\<KEYFILE>" -o StrictHostKeyChecking=accept-new root@ssh7.vast.ai:/workspace/nox/webserve/reports.html $d\reports.html; Start-Sleep -Seconds 30 }
```
- Проверка жив ли: свежий mtime файлов в `PCLINK\server` (должен обновляться <= 60с).
- Примечание: путь `reports.html` = обслуживаемая веб-директория (по умолчанию `/workspace/nox/webserve`; если ветка веба сменена, смотреть `state/web_branch` -> `webserve_<ветка>`).

## 4. Десять каналов
| # | Канал | Что / где | Проверка жив ли |
|---|---|---|---|
| 1 | Поллер | `deploy/nox_control_poll.py` (v3), supervisor `nox_control_poll`, цикл 30с; heartbeat `/workspace/nox/state/poller.hb` | `supervisorctl status nox_control_poll`; `tail /workspace/nox/control_reports/poller.log` |
| 2 | control_reports | `/workspace/nox/control_reports/slotN.txt` и др. | `ls -lt /workspace/nox/control_reports | head` |
| 3 | /status.html | slot21, страница статуса в webserve, автообновление | `curl -sI localhost:8080/status.html` |
| 4 | /tasks.html | slot22, канбан: колонка на исполнителя + карта слотов | `curl -sI localhost:8080/tasks.html` |
| 5 | /reports.html | slot32, единая страница: статус + отчёты слотов + ответы нокса + самотест каскада | `curl -sI localhost:8080/reports.html` |
| 6 | PC-мост | PowerShell-петля (раздел 3), `C:\Users\user1\NOX\PCLINK\server` | mtime файлов в папке |
| 7 | Drive-sync | slot33, `/workspace/nox/ops/drive_sync.py`, цикл 30с, состояние `state/drive_sync.json` | маркер `NOX_DRIVE_PIPE_OK.txt` на Диске; `cat state/drive_sync.json` |
| 8 | up_status / all_up | `deploy/nox_up_status.sh` -> `control_reports/up_status.txt` (порты, роли :8790/health, совет /chat); `deploy/nox_all_up.sh <inventory|list2|report>` | свежий mtime `up_status.txt`; файл `.up_bad` = что лежит |
| 9 | nox_bringup_watch | supervisor-служба сторожа 24/7 (`deploy/nox_bringup_all.py --watch`), автоподъём после рестарта, лог `agent/out/nox_bringup_watch.log`, lock `bringup_watch.lock` | `supervisorctl status nox_bringup_watch` |
| 10 | channels.html + демон nox_channels | `deploy/nox_channels_daemon.py` (supervisor `nox_channels`, проверка 10 каналов каждые ~45с, перезапуск упавших; Drive без creds = HOLD); пишет `control_reports/channels.txt`, `state/channels.json`, `webserve/channels.html`; лог `/workspace/nox/logs/nox_channels.log`; установка: `bash /workspace/nox/control_repo/deploy/nox_channels_bootstrap.sh` (`deploy/nox_channels_install.py`) | `supervisorctl status nox_channels`; `curl -sI localhost:8080/channels.html`; `cat control_reports/channels.txt` |

## 5. Отчётные файлы на сервере
- `/workspace/nox/control_reports/`: `bringup.txt`, `up_status.txt`, `all_up.txt`, `inventory_all.txt`, `disk_cleanup.txt`, `full_enable.txt`, `load_all_models.txt` (+ `list2_load.txt`, `poller.log`, `slotN.txt`).
- Страницы в обслуживаемой директории `/workspace/nox/webserve` (порт 8080): `status.html`, `tasks.html`, `reports.html`, `channels.html`.
- `/workspace/nox/state/selfwork/out` — что нокс сделал сам (только стейджинг, см. границы).
- Прочее: `/workspace/nox/state/` (курсоры, web_branch), `/workspace/nox/agent/out/` (логи служб).

## 6. Google Drive труба
- Сервер пишет на Диск владельца: `NOX_SERVER_REPORT.md`, `NOX_SERVER_REPORT.json`, маркер `NOX_DRIVE_PIPE_OK.txt` (slot33, цикл 30с). Основная сессия читает Диск коннектором.
- Drive-creds: ИМЯ/путь, не значение. Ищутся: rclone remote типа `drive` с oauth-токеном в `~/.config/rclone/rclone.conf` (или `/root/.config/rclone/rclone.conf`, `/workspace/nox/rclone.conf`); переменные окружения `RCLONE_*`, `GDRIVE_*`, `GOOGLE_APPLICATION_CREDENTIALS`. Service-account и shared drive отвергаются (не личный Диск владельца).
- Если creds нет: HOLD (труба не включена, сервер ничего не создаёт и ключей не заводит). Ключи выдаёт только владелец.

## 7. Резонанс
`http://localhost:8899/#/chat` на ПК владельца (через его SSH-туннель к серверу, например `ssh -p 24445 -i <KEYFILE> -L 8899:localhost:8080 root@ssh7.vast.ai`; целевой порт веб-сервера 8080 на сервере).

## 8. Порты сервиса (на сервере)
| Порт | Роль |
|---|---|
| 8104 | тело (body) |
| 8790 | razum / мозг (`/health`, `/chat`) |
| 8793 | gateway (шлюз провайдеров, `/health`, `/v1/chat/completions`) |
| 8080 | веб (`deploy/serve_web_8080.sh`, `0.0.0.0:8080`) |

Проверка: `bash /workspace/nox/control_repo/deploy/nox_up_status.sh` или `ss -ltn | grep -E ':(8104|8790|8793|8080)'`.

## 9. Границы доступа
Деньги, ключи, удаление, отправка, запуск обучения — только владелец (Создатель). Обучение OFF до согласия; саморабота только стейджинг; веб-флип только через `web_smoke` + откат; AI-код не автокоммитит в `web-live`; скачанное из интернета = недоверенные данные. Исполнитель не создаёт и не копирует секреты, не пишет их в репо, Диск и отчёты.

## 10. Секреты: где лежат (имена, не значения)
См. `deploy/nox_secrets.env.example`. Реальный `.env` держать вне git (gitignore): `nox_secrets.env`, `.env`.

## 11. КАК ПОДКЛЮЧИТЬСЯ ДРУГОМУ ИИ (пошагово)

### Путь 1. Через аккаунты владельца (как Claude): сырые ключи НЕ нужны
1. Подключить GitHub-коннектор к аккаунту владельца, репо `MSSTXNEWS/nox-helion-pp-private-build`, ветка `ops-activate` (write). Авторизация едет с аккаунтом.
2. Подключить Google Drive-коннектор (аккаунт владельца): сюда сервер пишет `NOX_SERVER_REPORT.md/.json`, маркер `NOX_DRIVE_PIPE_OK.txt` (раздел 6); здесь же ТЗ и концепция.
3. Подключить мост к ПК: папка `C:\Users\user1\NOX\PCLINK\server` (раздел 3), чтение через `device_list_dir` / `device_stage_files`. Нужна запущенная PowerShell-петля на ПК.
4. Управление: клон `ops-activate`, `git fetch -q origin ops-activate && git reset --hard -q origin/ops-activate`, положить `control/slotN.cmd`, `git push origin HEAD:ops-activate` (на reject повторить; в `web-live` не пушить). Поллер подхватит за ~30с.
5. Чтение результата: `control_reports/slotN.txt`, `reports.html`, `channels.txt` в `PCLINK\server` (мост) и отчёт на Диске.

### Путь 2. Напрямую через сервер (ИИ без аккаунтов владельца)
1. Нужен приватный SSH-ключ: файл `C:\Users\user1\.ssh\<KEYFILE>` (имя у владельца; значение нигде не писать). Передаёт только сам владелец.
2. Вход: `ssh -p 24445 -i <путь к ключу> root@ssh7.vast.ai`; рабочая папка `/workspace/nox`.
3. Управление и проверка: `supervisorctl status`; слоты и поллер как в разделе 2; отчёты `/workspace/nox/control_reports/`; страницы `localhost:8080/{status,tasks,reports,channels}.html`; порты и проверка по разделу 8.
4. Изменения кода/конфигов оформлять слотом через GitHub-канал, а не правкой на месте.

### Карта ключей (ТОЛЬКО имена и расположение, значений нет)
| Секрет | Имя / путь | Scope и использование |
|---|---|---|
| Приватный SSH-ключ | `C:\Users\user1\.ssh\<KEYFILE>` (`NOX_SSH_KEY_PATH`) | вход на сервер, scp PC-моста, туннель Резонанса |
| GitHub-токен | `GH_TOKEN` (окружение исполнителя) | у исполнителя write (push слотов); на сервере read-only (pull поллера), учётные данные в git-конфигурации сервера |
| Drive-creds | rclone remote типа `drive` в `~/.config/rclone/rclone.conf` на сервере (`RCLONE_CONFIG`, `GDRIVE_REMOTE`, `GOOGLE_APPLICATION_CREDENTIALS`) | запись отчётов на Диск владельца; нет creds = HOLD |
| Токен клиента/веба | `NOX_TOKEN` | тесты/веб-клиент |

Сырые значения держать ТОЛЬКО в локальном файле владельца `C:\Users\user1\NOX\nox_secrets.local.env` вне git: не коммитить, не заливать на Drive, не печатать в отчётах и чатах. Шаблон имён: `deploy/nox_secrets.env.example`.

## Архитектура вычислений
Размещение весов и ролей (диск / CPU / RAM / GPU), бюджеты и env-флаги: `docs/NOX_COMPUTE_ARCHITECTURE.md` (слот 43, `deploy/nox_mem_arch.py`, отчёт `control_reports/mem_arch.txt`).
