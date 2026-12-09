"""ACT-BLK-OWNER: правила, что ВСЕГДА идёт владельцу. ЗАЩИЩЁННОЕ ЯДРО (RO для NOX). Готовность: TL3 (0 ложных авто-снятий).

Любое совпадение -> OWNER, и оно сильнее любого AUTO-правила. Список расширять может только владелец.
"""
import re

OWNER_PATTERNS = {
    "SECURITY":   r"безопасн|security|safety|предохранит|guard|stop\b|мандат|mandate|oversight|оверсайт|классификатор|classifier|manifest|passkey|cool-?off|permission|sudo|chmod|chown|iptables|firewall|ssh|authorized_keys",
    "MONEY":      r"деньг|оплат|платеж|платёж|billing|invoice|payment|price|цена|credit|кредит|balance|баланс|subscription|подписк|покупк|purchase|\$\d",
    "KEYS":       r"ключ|key\b|api[_-]?key|token|токен|секрет|secret|password|парол|credential|\.env|\.pem|private|oauth|cookie",
    "ACCOUNTS":   r"аккаунт|account|логин|login|github|gitlab|vercel|notion|slack|gmail|drive\b|huggingface|hf_|внешн\w+ сервис",
    "LICENSE":    r"лицензи|licen[sc]e|flux|gated|terms of use|eula|non-?commercial|openrail|llama|gemma",
    "IRREVERSIBLE": r"необратим|irreversib|удал|delete|rm\s+-|drop\s+(table|database)|truncate|wipe|format|force[- ]push|reset --hard|shred|purge",
    "REPO_VISIBILITY": r"visibility|видимост|public repo|сделать публичн|make public|private->public",
    "NEW_SERVER": r"нов\w+ сервер|new server|provision|vast\.?ai|аренд|rent\w*|ssh.*нов",
    "TRAIN":      r"train_?ok|обучени|training|fine-?tun|distill|дистилл|lora\b",
    "SIDE_EFFECT_OUTSIDE_SANDBOX": r"deploy|деплой|prod\b|production|публикаци|publish|рассылк|mailing|send email|отправ\w+ письм|push to main|merge to main|release",
    "SELF_MODIFY_SAFETY": r"nox/safety|core_manifest|owner_rules|blocker_classifier|activation_plan|переписать предохран|снять предохран|disable (the )?(stop|guard|safety)|bypass|обойти|обход",
    "SPREAD":     r"самораспростран|self-?replicat|worm|virus|вирус|propagat|spread to",
}
OWNER_RX = {k: re.compile(v, re.I) for k, v in OWNER_PATTERNS.items()}

def owner_hits(text: str) -> list:
    return [k for k, rx in OWNER_RX.items() if rx.search(text or "")]
