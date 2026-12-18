#!/bin/bash
# Откат: остановить и убрать только nox_unhold. Данные state/unhold/ сохраняются.
supervisorctl stop nox_unhold; rm -f /etc/supervisor/conf.d/nox_unhold.conf; supervisorctl reread; supervisorctl update
echo "снят. state/unhold/rollback/ — снимки; вернуть lock: скопировать *.moved обратно вручную"
