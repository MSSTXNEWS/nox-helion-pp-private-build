# -*- coding: utf-8 -*-
"""Персона/сенсориум/инициатива, расширение (канон): UC N03-01, N03-04, R11, N02-06, D26, I70, C10G-QU5F309KKXHT-Q9QOQU, UC N12-02, F-/I-идеи персоны.
Расширяет sensorium.py (не дублирует). Только stdlib."""
import hashlib, json, os, random, time
from common import STATE, hold
# ---- N03-01: паспорт из подтверждённых возможностей ----
def self_model(registry, now=None):
    """registry: [{cap, status:'working'|'planned'|'hold'|'identity', evidence:[], checked}] -> три раздела; без доказательства — не 'работает'."""
    out = dict(identity=[], working=[], planned=[], hold=[]); now = now or time.time()
    for c in registry:
        if c["status"] == "identity": out["identity"].append(c["cap"])
        elif c["status"] == "working" and c.get("evidence") and c.get("checked"): out["working"].append(dict(cap=c["cap"], evidence=c["evidence"], checked=c["checked"]))
        elif c["status"] == "working": out["hold"].append(dict(cap=c["cap"], why="нет доказательства/даты проверки"))
        elif c["status"] == "planned": out["planned"].append(c["cap"])
        else: out["hold"].append(dict(cap=c["cap"], why=c.get("why", "HOLD")))
    return out
# ---- N03-04: ключи по persona_id / profile_revision / session_id ----
class PersonaCache:
    def __init__(s): s.style = {}; s.voice_q = {}; s.paused = set()
    def key(s, pid, rev, sess): return "%s|%s|%s" % (pid, rev, sess)
    def put_style(s, pid, rev, sess, v): s.style[s.key(pid, rev, sess)] = v
    def queue_voice(s, pid, rev, sess, job): s.voice_q.setdefault(s.key(pid, rev, sess), []).append(job)
    def switch(s, pid):
        """смена персонажа инвалидирует ТОЛЬКО его стиль и непроговорённые голосовые задания; чужие и общие подтверждения остаются."""
        ks = [k for k in s.style if k.startswith(pid + "|")]; qs = [k for k in s.voice_q if k.startswith(pid + "|")]; n = sum(len(s.voice_q[k]) for k in qs)
        for k in ks: s.style.pop(k)
        for k in qs: s.voice_q.pop(k)
        return dict(style_dropped=len(ks), voice_dropped=n)
    def pause(s, pid): s.paused.add(pid)
    def deliver(s, pid): return hold("персона на паузе") if pid in s.paused else dict(status="OK")
# ---- R11: непрерывность при рестарте и смене модели ----
class Continuity:
    def __init__(s, path=None): s.p = path or os.path.join(STATE, "continuity.json")
    def snapshot(s, project, profile_rev, persona, boundaries, voice, ctx, model):
        d = dict(project=project, profile_rev=profile_rev, persona=persona, boundaries=boundaries, voice=voice, ctx=ctx, model=model, ts=time.time()); os.makedirs(os.path.dirname(s.p), exist_ok=True)
        with open(s.p, "w") as f: json.dump(d, f, ensure_ascii=False)
        return hashlib.sha1(json.dumps(d, sort_keys=True).encode()).hexdigest()[:10]
    def restore(s, project, new_model=None, profile_rev=None):
        try: d = json.load(open(s.p))
        except Exception: return hold("нет снимка")
        if d["project"] != project: return hold("снимок другого проекта")
        if profile_rev and d["profile_rev"] != profile_rev: return hold("версия профиля не совпала", have=d["profile_rev"])
        d["model_switched"] = bool(new_model and new_model != d["model"]); d["model"] = new_model or d["model"]; return dict(status="OK", **d)
# ---- N02-06: единый контракт подачи ----
def delivery_contract(pace="normal", brevity="short", formality="neutral", softness="medium", explain_doubt=True, persona_prefix=""):
    """Стабильная личность в неизменном префиксе; короткий динамический блок — отдельно (кэш префикса не ломается)."""
    dyn = dict(pace=pace, brevity=brevity, formality=formality, softness=softness, explain_doubt=explain_doubt)
    return dict(prefix=persona_prefix, prefix_sha=hashlib.sha1(persona_prefix.encode()).hexdigest()[:8], dynamic=dyn, voice=dict(rate={"slow": .9, "normal": 1.0, "fast": 1.15}[pace]), visual=dict(density=brevity))
# ---- D26: три раздельных состояния ----
def living_state(affect, capabilities, telemetry):
    """Выражение личности (affect) управляет стилем/музыкой, НЕ фактами и разрешениями."""
    return dict(creative_affect=dict(affect), self_capabilities=capabilities, resource_telemetry=telemetry, truth_source="self_capabilities+telemetry", affect_changes_facts=False)
def apply_affect(facts, permissions, affect): return dict(facts=facts, permissions=permissions, style=dict(tone=affect.get("tone", "calm")))
# ---- I70: редактируемый вкус ----
class Taste:
    def __init__(s): s.t = {}
    def set(s, scope, key, pos, neg, v=1): s.t.setdefault(scope, {})[key] = dict(positive=pos, negative=neg, version=v)
    def change(s, scope, key, pos=None, neg=None): e = s.t[scope][key]; e.update(version=e["version"] + 1, **({"positive": pos} if pos else {}), **({"negative": neg} if neg else {})); return e
    def for_task(s, scope): return {**s.t.get("*", {}), **s.t.get(scope, {})}
# ---- Q9QOQU: смысл/контекст/голос раздельно ----
def fuse_signals(meaning, context, voice):
    """каждый: (label, conf). Несогласованность снижает итоговую уверенность."""
    labs = {meaning[0], context[0], voice[0]}; conf = (meaning[1] * .5 + context[1] * .3 + voice[1] * .2); agree = len(labs) == 1
    return dict(label=meaning[0], confidence=round(conf if agree else conf * .6, 3), disagree=not agree, parts=dict(meaning=meaning, context=context, voice=voice))
class Preference:
    """пара схожих реплик с разной ситуацией; исправление применяется при следующей релевантной."""
    def __init__(s): s.rules = []
    def correct(s, phrase, situation, interpretation): s.rules.append((phrase, situation, interpretation))
    def interpret(s, phrase, situation, default):
        for p, sit, i in s.rules:
            if p == phrase and sit == situation: return i
        return default
# ---- N12-02: цифровой эксперимент очереди ----
def queue_sim(arrival_mean=2.0, service_mean=1.8, servers=1, n=200, seed=0, dist="exp"):
    """Дискретная симуляция G/G/c; распределение — явная гипотеза; сценарий помечен как неоткалиброванный."""
    r = random.Random(seed); t = 0.0; free = [0.0] * servers; waits = []
    for _ in range(n):
        t += r.expovariate(1 / arrival_mean); k = min(range(servers), key=lambda i: free[i]); st = max(t, free[k]); waits.append(st - t); free[k] = st + r.expovariate(1 / service_mean)
    s = sorted(waits); return dict(seed=seed, mean_wait=round(sum(waits) / n, 3), p95=round(s[int(.95 * (n - 1))], 3), hypothesis=dict(arrival=dist, service=dist, calibrated=False))
def queue_experiment(seeds=(0, 1, 2, 3, 4), **kw):
    rs = [queue_sim(seed=s, **kw) for s in seeds]; m = [x["mean_wait"] for x in rs]; return dict(runs=rs, spread=round(max(m) - min(m), 3), label="неоткалибровано: гипотезы распределений явные, данных нет")
