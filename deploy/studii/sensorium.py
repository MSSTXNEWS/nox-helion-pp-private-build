# -*- coding: utf-8 -*-
"""#20 Сенсориум: эмоция собеседника -> состояние персоны -> инициатива.
Эмоция: модель cedr-emotion (если поднята как HTTP /classify на NOX_PORT_EMOTION) иначе лексический фолбэк (помечается src=lex).
Персона: персистентное состояние state/persona.json (тон, энергия, доверие) с затуханием. Инициатива: правила + rate-limit + тихие часы."""
import json, os, time, urllib.request
from common import STATE, port, trace
POS = ["спасибо", "круто", "отлично", "рад", "класс", "супер", "люблю", "ура", "хорошо"]
NEG = ["бесит", "ужас", "плохо", "устал", "злюсь", "груст", "боюсь", "достало", "не работает", "тревог", "страшно"]
def emotion(text):
    p = port("emotion")
    if p:
        try:
            rq = urllib.request.Request(f"http://127.0.0.1:{p}/classify", data=json.dumps({"text": text}).encode(), headers={"Content-Type": "application/json"})
            r = json.load(urllib.request.urlopen(rq, timeout=5)); return dict(label=r["label"], score=r.get("score", 1.0), src="cedr")
        except Exception: pass
    t = text.lower(); s = sum(w in t for w in POS) - sum(w in t for w in NEG)
    return dict(label="positive" if s > 0 else "negative" if s < 0 else "neutral", score=min(1.0, abs(s) / 2), src="lex")

# ---- эмоция -> PAD (pleasure, arousal, dominance) в [-1,1]; потолки не дают персоне уйти в крайности ----
PAD_MAP = {"positive": (0.6, 0.3, 0.2), "negative": (-0.6, 0.4, -0.3), "neutral": (0.0, 0.0, 0.0),
           "joy": (0.8, 0.5, 0.4), "sadness": (-0.7, -0.3, -0.5), "anger": (-0.6, 0.7, 0.3), "fear": (-0.7, 0.6, -0.6),
           "surprise": (0.2, 0.7, -0.1), "disgust": (-0.6, 0.2, 0.2)}
PAD_CEIL = dict(p=(-0.7, 0.8), a=(-0.5, 0.7), d=(-0.6, 0.6))   # потолки/полы по осям
PAD_DECAY = 0.9                                                  # возврат к нулю за шаг
def pad_step(pad, label, score=1.0):
    """Новое PAD: затухание + вклад эмоции (вес score), с обрезкой по потолкам."""
    tgt = PAD_MAP.get(label, PAD_MAP["neutral"]); out = {}
    for k, t in zip("pad", tgt):
        lo, hi = PAD_CEIL[k]; out[k] = round(min(hi, max(lo, PAD_DECAY * pad.get(k, 0.0) + 0.3 * t * score)), 4)
    return out
def pad_mood(pad):
    """Грубая метка настроения из PAD (для style/инициативы)."""
    if pad["p"] < -0.25: return "tense" if pad["a"] > 0.1 else "low"
    return "upbeat" if pad["p"] > 0.25 else "calm"
HEXACO_KEYS = ("honesty_humility", "emotionality", "extraversion", "agreeableness", "conscientiousness", "openness")
def hexaco(p):
    """HEXACO из persona.json (дефолт 0.5); значения обрезаются в [0,1]."""
    h = p.get("hexaco") or {}; return {k: min(1.0, max(0.0, float(h.get(k, 0.5)))) for k in HEXACO_KEYS}

PF = STATE + "/persona.json"
DEF = dict(warmth=0.5, energy=0.5, trust=0.5, last_user_ts=0, last_init_ts=0, mood="neutral")
def load():
    try: return {**DEF, **json.load(open(PF))}
    except Exception: return dict(DEF)
def save(p):
    os.makedirs(STATE, exist_ok=True); json.dump(p, open(PF, "w"), ensure_ascii=False)
def update(p, emo, now=None):
    now = now or time.time(); d = {"positive": (.05, .05), "negative": (.08, -.05), "neutral": (0, 0)}[emo["label"] if emo["label"] in ("positive", "negative") else "neutral"]
    k = emo.get("score", 1.0)
    p["warmth"] = min(1, max(0, p["warmth"] + d[0] * k)); p["energy"] = min(1, max(0, .98 * p["energy"] + .02 * .5 + d[1] * k))
    p["mood"] = emo["label"]; p["last_user_ts"] = now
    p["pad"] = pad_step(p.get("pad") or dict(p=0.0, a=0.0, d=0.0), emo["label"], k); return p
def style(p):
    """Подсказка тону для системного промпта (без лести: тёплый != поддакивающий)."""
    t = "мягче и спокойнее, признай состояние, без пафоса" if p["mood"] == "negative" else "бодро, по делу"
    q = p.get("quirks") or []
    return "Тон: %s. Не льсти и не поддакивай." % t + (" Причуды: " + "; ".join(q[:3]) + "." if q else "")

def initiative(p, open_tasks=(), now=None, quiet=(23, 8), min_gap=3600):
    """Решает, писать ли первым. Возвращает список предложений (пустой = молчать)."""
    now = now or time.time(); h = time.localtime(now).tm_hour
    inq = (h >= quiet[0] or h < quiet[1])
    if inq or now - p["last_init_ts"] < min_gap: return []
    out = []
    if p["mood"] == "negative" and now - p["last_user_ts"] > 1800: out.append(dict(kind="check_in", text="Ты был(а) на взводе — как сейчас? Могу взять часть задач на себя."))
    for t in list(open_tasks)[:2]:
        if t.get("stale"): out.append(dict(kind="nudge", text="Висит задача: %s. Закрываем или откладываем?" % t["title"]))
    if out: p["last_init_ts"] = now; trace("initiative", dict(items=out))
    return out
