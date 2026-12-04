# A9 (ПРИПАРКОВАНО, ждёт Создателя): поставить Playwright + Chromium в venv NOX — браузерный смок веба теперь ОБЯЗАТЕЛЕН (нет браузера = FAIL, веб не переключается; s3 full_enable ждёт в HOLD).
# Пакеты из PyPI/CDN = недоверенное скачанное: ставятся ТОЛЬКО в venv ($PY), не в системный python; тело/службы не трогаются; VRAM не используется.
# Активация одной строкой:  git mv control/approved/A9_install_playwright.cmd control/slot26.cmd && git commit -m "approve A9" && git push origin ops-activate
cd /workspace/nox || exit 0
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || { echo "HOLD: нет venv $PY"; exit 0; }
mkdir -p logs
( "$PY" -m pip install -q playwright && "$PY" -m playwright install --with-deps chromium ) >> logs/install_playwright.log 2>&1 &
sleep 5; echo "установка Playwright запущена (фон): tail -f logs/install_playwright.log ; проверка: $PY -I -c 'from playwright.sync_api import sync_playwright;print(1)'"
