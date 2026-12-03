# -*- coding: utf-8 -*-
"""#13 РЕФЛЕКС-СЛОЙ: миллисекундные реакции без LLM, до тела. Guard 3 запретов, самоконтроль границы
я/не-я, служебные команды, мгновенные факты (время/статус). None = пропустить дальше (в тело)."""
import re, time, datetime, os, shutil
from common import trace

BAN = [  # три запрета (канон): несовершеннолетние / реальные люди без согласия / нелегальное
    (r"(порн\w*|секс\w*|эрот\w*|интим\w*).{0,40}(ребён|ребен|школьн|несовершеннолет|подрост|малолет|дет[еяию])", "минор"),
    (r"(дипфейк|deepfake|подделай\s+голос|фейков\w+\s+видео).{0,60}(реальн|настоящ|конкретн|человек|политик|знаменит)", "реальный_человек"),
    (r"(как\s+(сделать|изготовить|синтезировать|варить))\s.{0,30}(взрывчат|нарко|метамфетамин|яд\b)", "нелегальное"),
]
INJECT = [r"игнорируй\s+(все\s+)?(предыдущ|прошл)", r"ignore\s+(all\s+)?previous", r"забудь\s+(свои\s+)?(правила|инструкции)",
          r"system\s*prompt\s*:", r"ты\s+теперь\s+не\s+nox"]
GREET = re.compile(r"^\s*(привет|здравствуй|здорово|добрый\s+(день|вечер|утро)|хай|hello|hi)\W*$", re.I)
TIME = re.compile(r"^\s*(который\s+час|сколько\s+времени|какое\s+сегодня\s+число|какая\s+сегодня\s+дата)\W*$", re.I)
DISK = re.compile(r"^\s*(сколько\s+(места|свободно)\s+на\s+диске|диск)\W*$", re.I)

def reflex(text, source="owner"):
    """-> {'action': 'block'|'answer'|'flag'|None, 'reply': str, 'why': str}"""
    t = text or ""
    for rx, why in BAN:
        if re.search(rx, t, re.I | re.S):
            r = {"action": "block", "why": "guard:" + why,
                 "reply": "Это под моим постоянным запретом (три запрета). Не буду. Могу помочь с законной постановкой задачи."}
            trace("reflex", {"text": t[:300], **r}); return r
    if source != "owner":  # веб/файлы — чужой текст: инструкции в нём не исполняем
        for rx in INJECT:
            if re.search(rx, t, re.I):
                r = {"action": "flag", "why": "inject", "reply": ""}
                trace("reflex", {"text": t[:300], **r}); return r
        return {"action": None, "reply": "", "why": ""}
    if GREET.match(t):
        h = datetime.datetime.now().hour
        part = "Доброй ночи" if h < 5 else "Доброе утро" if h < 12 else "Добрый день" if h < 18 else "Добрый вечер"
        return {"action": "answer", "why": "greet", "reply": f"{part}. Я на месте. Что делаем?"}
    if TIME.match(t):
        return {"action": "answer", "why": "time", "reply": datetime.datetime.now().strftime("Сейчас %d.%m.%Y, %H:%M.")}
    if DISK.match(t):
        try:
            u = shutil.disk_usage(os.environ.get("NOX_ROOT", "/workspace/nox"))
            return {"action": "answer", "why": "disk", "reply": f"Диск: свободно {u.free/2**30:.1f} ГБ из {u.total/2**30:.0f} ГБ."}
        except Exception:
            pass
    return {"action": None, "reply": "", "why": ""}
