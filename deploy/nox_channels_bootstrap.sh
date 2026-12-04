#!/bin/bash
# «каналы навсегда»: подтянуть ops-activate, поставить демон+поллер в supervisor, запустить мегаподъём. Запуск на сервере: bash nox_channels_bootstrap.sh
cd /workspace/nox/control_repo && git fetch -q --depth 1 origin ops-activate && git reset -q --hard origin/ops-activate && python3 -I deploy/nox_channels_install.py
