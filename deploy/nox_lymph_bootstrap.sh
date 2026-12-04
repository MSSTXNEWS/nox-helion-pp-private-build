#!/bin/bash
# «ЛИМФА»: подтянуть ops-activate, поставить демон nox_lymph в supervisor (DRY-RUN по умолчанию), зарегистрировать канал №11. Запуск на сервере: bash nox_lymph_bootstrap.sh
cd /workspace/nox/control_repo && git fetch -q --depth 1 origin ops-activate && git reset -q --hard origin/ops-activate && python3 -I deploy/nox_lymph_install.py
