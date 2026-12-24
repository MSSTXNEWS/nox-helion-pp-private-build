#!/bin/bash
# Запускает только лидер K1 на сервере: bash /workspace/nox/staging/install_citadel_test.sh
# Кладёт копию в НОВУЮ папку web/site/citadel-test. Главную и службы не меняет, ничего не перезапускает.
[ "$NOX_ROLE" = leader ] || { echo 'только лидер K1'; exit 1; }
for f in /run/nox/STOP /workspace/nox/STOP /workspace/nox/channel/STOP /workspace/nox/state/STOP; do [ -e "$f" ] && { echo "STOP: $f"; exit 1; }; done
cd /workspace/nox/staging && sha256sum -c citadel-test.tgz.sha256 || exit 1
D=/workspace/nox/web/site/citadel-test
mkdir "$D" || { echo "папка уже есть, ничего не меняю"; exit 1; }
tar xzf citadel-test.tgz -C "$D" --no-same-owner || exit 1
for p in index.html noxbus.js x/h01-bus.js; do curl -s -o /dev/null -w "$p %{http_code}\n" "http://127.0.0.1:8091/web/citadel-test/$p"; done
