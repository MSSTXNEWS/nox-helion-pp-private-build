#!/usr/bin/env python3
"""M10: патч svc/living/living_svc.py (идемпотентный): правильный счёт реплик Создателя (МСК, без qa_/rv_), обращение на «ты» и «Создатель», склонение, темы по смыслу,
защита от повторов ритуала в сутки. Источник текстов: mods/life_time.py (evening_message / morning_message). usage: living_patch.py FILE"""
import sys, re
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
if "M10_PATCH" in s: print("already"); sys.exit(0)
def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80]); s = s.replace(a, b)
a = s[s.index("def day_stats():"):s.index("def ritual(")]
b = '''def _lt():
    import sys as _s
    if "/workspace/nox/mods" not in _s.path: _s.path.insert(0, "/workspace/nox/mods")
    import importlib, life_time; return life_time
def day_stats():   # M10_PATCH: счёт реплик Создателя за сутки по МСК, без тестовых диалогов
    try:
        n, c, tp = _lt().user_msgs_today(); return n, tp
    except Exception: return 0, []
def _done_today(name):
    d = time.strftime("%F"); 
    try:
        for l in open(OUTBOX, encoding="utf-8"):
            try: r = json.loads(l)
            except Exception: continue
            if r.get("day") == d and r.get("kind") == "living" and r.get("ritual") == name: return True
    except Exception: pass
    return False
'''
s = s.replace(a, b)
rep('''    mem = mem_list(3); n, tp = day_stats()''', '''    if not force and name in ("morning", "evening") and _done_today(name): return {"ok": False, "skip": "уже было сегодня"}
    mem = mem_list(3); n, tp = day_stats()''')
a = s[s.index('    if name == "morning":'):s.index('    elif name == "night":')]
b = '''    if name == "morning":
        try: t = _lt().morning_message([m["text"] for m in mem])
        except Exception: t = "Доброе утро, Создатель. Новый день: чем займёмся?"
    elif name == "evening":
        try: t = _lt().evening_message()
        except Exception: t = "Создатель, вечерний итог: сегодня ты написал мне %d сообщ. Если нужно что-то запомнить, напиши /запомни <текст>." % n
'''
s = s.replace(a, b)
open(p, "w", encoding="utf-8").write(s); print("patched")
