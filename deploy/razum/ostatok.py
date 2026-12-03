# -*- coding: utf-8 -*-
"""#12 ОСТАТОК КОДА NOX (функции со статусом «код» в function_registry): калибровка уверенности + хранитель голоса."""
import re, math

HEDGE = ["возможно", "наверное", "кажется", "не уверен", "может быть", "вероятно", "примерно", "скорее всего", "не знаю"]
OVERSURE = ["точно", "гарантирую", "100%", "несомненно", "абсолютно"]
def calibrate(text, logprobs=None):
    """Уверенность 0..1. Если есть logprobs токенов — exp(mean) (ECE-калибровка поверх накопится из трасс); иначе лексика. Метод указан."""
    if logprobs:
        m = sum(logprobs) / len(logprobs)
        return {"p": round(math.exp(m), 3), "method": "logprob"}
    t = (text or "").lower()
    p = 0.7 - 0.08 * sum(t.count(h) for h in HEDGE) - 0.03 * sum(t.count(h) for h in OVERSURE)
    return {"p": round(max(0.05, min(0.95, p)), 2), "method": "lexical(HOLD:ece)"}

CLICHE = [r"как (языковая модель|ии|искусственный интеллект)[^.]*\.?", r"(безусловно|конечно же),?\s", r"я рад(а)? помочь[^.]*\.?",
          r"надеюсь, это (было )?полезно[^.]*\.?", r"не стесняйтесь обращаться[^.]*\.?", r"отличный вопрос[!.]?\s*"]
class VoiceKeeper:
    """Анти-клише/анти-лесть: чистит штампы, <think>-хвосты, англ.рассуждения-префиксы."""
    def clean(self, t):
        if not t: return t
        t = re.sub(r"<think>.*?</think>", "", t, flags=re.S | re.I)
        t = re.sub(r"^.*?</think>", "", t, flags=re.S) if "</think>" in t else t
        for rx in CLICHE:
            t = re.sub(rx, "", t, flags=re.I)
        return re.sub(r"\n{3,}", "\n\n", t).strip()
