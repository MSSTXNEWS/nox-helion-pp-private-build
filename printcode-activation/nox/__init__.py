"""NOX activation printcode (REFERENCE-ONLY).

Статус: T0/HOLD_NATIVE_EVIDENCE. Код НЕ запускался на K1, не деплоится и не ставится на сервер.
Любой побочный эффект (процесс, сеть, запись вне state/, установка пакетов) закрыт
nox.safety.refonly.require_exec_permission() и требует явного флага владельца.
Секретов в коде нет: только имена переменных окружения и пути.
"""
__version__ = "0.3.0-reference-wave4"
REFERENCE_ONLY = True
