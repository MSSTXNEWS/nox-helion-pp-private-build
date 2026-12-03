# -*- coding: utf-8 -*-
"""САМО-ОСОЗНАНИЕ NOX (не механический рестарт). NOX смотрит на СЕБЯ со стороны ЧЕРЕЗ суперконтекст (ctx-14b-1m = сознание):
держит в мегаконтексте своё живое состояние, осмысляет сбой СВОИМИ СЛОВАМИ (причина, а не симптом), выбирает ОДНО безопасное
действие из каталога и пишет рассуждение в КОМБАНК. Безопасность: только обратимые действия; живой код/веса/обучение/деньги НЕ трогает.
Вызывается мозгом при аномалии (body(no-advisors), советник down) — не по таймеру вслепую."""
import os, json, glob, time, subprocess
try:
    from common import topology, ask, trace
except Exception:
    topology = lambda: {}; ask = lambda *a, **k: None; trace = lambda *a, **k: None

ROOT = os.environ.get("NOX_ROOT", "/workspace/nox")
STATE = ROOT + "/state"
KOMBANK = STATE + "/kombank.json"

# Каталог БЕЗОПАСНЫХ, ОБРАТИМЫХ действий. Ничего живого/необратимого: без правки кода, без удаления, без обучения, без денег.
SAFE_ACTIONS = {
    "warm_advisor":    "прогреть советника (первый вызов грузит веса в VRAM; swap сам свопает)",
    "rescan_topology": "пересканировать топологию (brain_boot) — подхватить то, что уже поднялось",
    "restart_brain":   "перезапустить только razum (мозг), не трогая модели",
    "observe":         "ничего не делать, наблюдать дальше",
}

def self_state():
    """Снимок того, что NOX знает о СЕБЕ сейчас — вход в сознание."""
    t = topology() or {}
    adv = t.get("advisors") or {}
    up = [k for k, v in adv.items() if (v or {}).get("status") == "up"]
    down = [k for k, v in adv.items() if (v or {}).get("status") != "up"]
    # последний путь чата из трейсов (body(no-advisors) = сбой консилиума)
    last_path = None
    try:
        tl = sorted(glob.glob(STATE + "/razum_traces/chat.jsonl"))
        if tl:
            lines = open(tl[-1], encoding="utf-8").read().strip().splitlines()[-1:]
            if lines: last_path = json.loads(lines[-1]).get("path")
    except Exception:
        pass
    # сколько моделей реально отдаёт swap
    swap_n = None
    try:
        import urllib.request
        swap_n = len(json.load(urllib.request.urlopen("http://127.0.0.1:8200/v1/models", timeout=6)).get("data", []))
    except Exception:
        pass
    mlog = ""
    try:
        mlog = "\n".join(open(STATE + "/manager_loop.log", encoding="utf-8").read().splitlines()[-3:])
    except Exception:
        pass
    return {"советники_up": up, "советники_down": down, "последний_путь_чата": last_path,
            "моделей_в_swap": swap_n, "тело": (t.get("body") or {}).get("status") if isinstance(t.get("body"), dict) else t.get("body"),
            "журнал_менеджера": mlog, "ts": int(time.time())}

def reflect(state):
    """Сознание: суперконтекст осмысляет состояние и выбирает действие. Падает в честную эвристику, если ctx ещё не поднят."""
    cat = "\n".join(f"  - {k}: {v}" for k, v in SAFE_ACTIONS.items())
    sys = {"role": "system", "content":
           "Ты — NOX. Ты смотришь на СЕБЯ со стороны и осмысляешь свой сбой. Не описывай симптом — назови ПРИЧИНУ. "
           "Выбери РОВНО ОДНО действие из каталога (только оно безопасно). Ответь СТРОГО JSON: "
           '{"диагноз":"...","причина":"...","действие":"<ключ из каталога>","цель":"<какой советник, если warm_advisor>","уверенность":0..1}.'}
    usr = {"role": "user", "content": "МОЁ СОСТОЯНИЕ:\n" + json.dumps(state, ensure_ascii=False, indent=1) + "\n\nКАТАЛОГ ДЕЙСТВИЙ:\n" + cat}
    raw = None
    for who in ("ctx", "ctx-14b-1m", "opus", "body"):   # сознание через суперконтекст; если он сам не поднят — через доступного
        raw = ask(who, [sys, usr], max_tokens=400, temp=0.3)
        if raw:
            break
    diag = _parse(raw) if raw else None
    if not diag:                                        # честная эвристика (сознание ещё не на весах) — всё равно ОСОЗНАНО, не слепо
        if state.get("последний_путь_чата") == "body(no-advisors)" or state.get("советники_down"):
            diag = {"диагноз": "консилиум недоступен — отвечает одно тело",
                    "причина": "советники не загружены в VRAM (вероятно первый вызов не прогрел, или краш загрузки)",
                    "действие": "warm_advisor", "цель": (state.get("советники_down") or ["opus"])[0],
                    "уверенность": 0.5, "через": "эвристику (суперконтекст ещё не поднят)"}
        else:
            diag = {"диагноз": "в норме", "причина": "", "действие": "observe", "уверенность": 0.6}
    if diag.get("действие") not in SAFE_ACTIONS:        # никогда не выходим за безопасный каталог
        diag["действие"] = "observe"
    return diag

def _parse(raw):
    try:
        i, j = raw.find("{"), raw.rfind("}")
        return json.loads(raw[i:j + 1]) if i >= 0 and j > i else None
    except Exception:
        return None

def to_kombank(entry):
    """КОМБАНК: владелец видит рассуждение NOX о себе (не только факт рестарта)."""
    try:
        os.makedirs(STATE, exist_ok=True)
        data = {"обновлён": int(time.time()), "само_осознание": []}
        if os.path.exists(KOMBANK):
            try: data = json.load(open(KOMBANK, encoding="utf-8"))
            except Exception: pass
        data.setdefault("само_осознание", []).insert(0, entry)
        data["само_осознание"] = data["само_осознание"][:50]
        data["обновлён"] = int(time.time())
        json.dump(data, open(KOMBANK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception:
        pass

def act(diag):
    """Выполнить ТОЛЬКО безопасное обратимое действие. Рассуждение уже записано в КОМБАНК до действия."""
    a = diag.get("действие"); done = None
    def sh(c): return subprocess.run(["bash", "-lc", c], capture_output=True, text=True, timeout=300).stdout[-400:]
    if a == "rescan_topology":
        done = sh(f"cd {ROOT} && venv/bin/python control_repo/deploy/razum/brain_boot.py 2>&1 | tail -2")
    elif a == "warm_advisor":
        tgt = diag.get("цель") or "opus"
        mdl = {"opus": "adv-opus-35b", "qwq": "adv-qwq-32b", "glm": "adv-glm-47", "coder": "adv-coder-30b",
               "cascade": "adv-qwen3-30b-a3b", "ctx": "ctx-14b-1m"}.get(tgt, "adv-qwen3-30b-a3b")
        done = sh(f"""curl -s -m220 http://127.0.0.1:8200/v1/chat/completions -H 'Content-Type: application/json' -d '{{"model":"{mdl}","messages":[{{"role":"user","content":"прогрев"}}],"max_tokens":8}}' -o /dev/null -w 'warm {mdl} HTTP %{{http_code}}'; cd {ROOT} && venv/bin/python control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1; echo ' + топология обновлена'""")
    elif a == "restart_brain":
        done = sh(f"cd {ROOT} && fuser -k 8790/tcp 2>/dev/null; sleep 1; RZ={ROOT}/razum; [ -f $RZ/razum_service.py ] || RZ={ROOT}/deploy/razum; (cd $RZ && NOX_BODY_URL=http://127.0.0.1:8104 nohup venv/bin/python razum_service.py >{ROOT}/logs/razum.log 2>&1 &); echo razum-restarted")
    return done

SELFMODEL = STATE + "/self_model.jsonl"

def _expected_ok(pred, st):
    """Сбылся ли прогноз: советники, которых ждали после ремонта, теперь up? body(no-advisors) ушёл?"""
    if not pred: return None
    if pred.get("действие") == "warm_advisor":
        tgt = pred.get("цель")
        return bool(tgt and tgt in (st.get("советники_up") or []))
    if pred.get("действие") in ("rescan_topology", "restart_brain"):
        return st.get("последний_путь_чата") != "body(no-advisors)"
    return None

def learn_from_last(st):
    """Осознание во времени: читаю свой ПРОШЛЫЙ прогноз, сверяю с тем, что стало. Нахожу ошибку в собственном мотиве."""
    try:
        lines = open(SELFMODEL, encoding="utf-8").read().strip().splitlines()[-1:]
        pred = json.loads(lines[-1]) if lines else None
    except Exception:
        pred = None
    if not pred: return None
    ok = _expected_ok(pred, st)
    if ok is None: return None
    learn = {"когда": time.strftime("%F %T"), "проверяю_прогноз": pred.get("ожидал"),
             "действие_было": pred.get("действие"), "цель": pred.get("цель"),
             "сбылось": ok,
             "вывод_о_себе": ("прогноз о себе верен — действие дало ожидаемое" if ok else
                              "ошибка в САМОМ СЕБЕ: ожидал, что %s поможет, но советник так и не поднялся -> причина глубже (место на карте/краш загрузки), в следующий раз выбирать иначе" % pred.get("действие"))}
    to_kombank({"само_модель": learn})
    trace("self_model", learn)
    return learn

def record_prediction(diag, st):
    """До действия фиксирую прогноз о СВОЁМ поведении (4 части: откуда цель, что ожидаю, что делаю, по чему пойму ошибку)."""
    pred = {"ts": int(time.time()), "когда": time.strftime("%F %T"),
            "откуда_цель": "сам заметил сбой: " + (diag.get("диагноз") or ""),
            "действие": diag.get("действие"), "цель": diag.get("цель"),
            "ожидал": "после %s советник '%s' поднимется и путь чата станет smart:dN" % (diag.get("действие"), diag.get("цель") or "—"),
            "как_пойму_ошибку": "если советник всё равно down или путь остался body(no-advisors)"}
    try:
        os.makedirs(STATE, exist_ok=True)
        with open(SELFMODEL, "a", encoding="utf-8") as f: f.write(json.dumps(pred, ensure_ascii=False) + "\n")
    except Exception:
        pass
    return pred

def cycle():
    """Осознанная итерация во времени: сверить прошлый прогноз о себе -> увидеть себя -> осмыслить -> записать прогноз -> поправить."""
    st = self_state()
    learned = learn_from_last(st)          # осознание себя во времени: сбылся ли прошлый прогноз о себе
    diag = reflect(st)
    entry = {"когда": time.strftime("%F %T"), "состояние": st, "диагноз": diag.get("диагноз"),
             "причина": diag.get("причина"), "решение": diag.get("действие"), "цель": diag.get("цель"),
             "уверенность": diag.get("уверенность"), "через": diag.get("через", "суперконтекст"),
             "осознание_прошлого": (learned or {}).get("вывод_о_себе")}
    to_kombank(entry)
    trace("self_reflect", entry)
    if diag.get("действие") not in (None, "observe"):
        record_prediction(diag, st)        # до действия — прогноз о себе (сверю в следующем цикле)
        entry["итог"] = act(diag)
        to_kombank({**entry, "когда": time.strftime("%F %T")})
    print(json.dumps(entry, ensure_ascii=False))
    return entry

if __name__ == "__main__":
    cycle()
