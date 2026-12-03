#!/bin/bash
# один запуск на сервере: свежий clone + фикс каскада
cd /tmp && rm -rf noxops && git clone --depth 1 -b ops-activate https://github.com/MSSTXNEWS/nox-helion-pp-private-build noxops && bash /tmp/noxops/deploy/fix_cascade.sh
