# -*- coding: utf-8 -*-
"""Голос/роли (канон): V4-D09 раздельная оценка ASR и TTS (WER/CER, метрики синтеза), V7-Q05 контракт роли + честная метка реализации,
Глава 11 стоп-фразы RU/ES поверх озвучивания + отличие эха от пользователя. Живые Whisper/Piper/звук = HOLD. Только stdlib."""
import re
from common import hold
from voice_ext import classify_overlap
def _tok(t): return re.findall(r"[\wñáéíóúü]+", (t or "").lower())
def _lev(a, b):
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        c = [i]
        for j, y in enumerate(b, 1): c.append(min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (x != y)))
        p = c
    return p[-1]
def wer(ref, hyp): r = _tok(ref); return _lev(r, _tok(hyp)) / max(len(r), 1)
def cer(ref, hyp): r = list("".join(_tok(ref))); return _lev(r, list("".join(_tok(hyp)))) / max(len(r), 1)
def asr_report(pairs): w = [wer(r, h) for r, h in pairs]; return dict(kind="asr", n=len(w), wer_mean=round(sum(w) / max(len(w), 1), 4), worst=round(max(w, default=0), 4), cer_mean=round(sum(cer(r, h) for r, h in pairs) / max(len(pairs), 1), 4))
def tts_report(items):
    """items: [{text, dur_s, nonzero, sr}] -> скорость речи (симв/с), пустые/нулевые дорожки. Не смешивается с ASR."""
    bad = [i for i, x in enumerate(items) if not x.get("nonzero") or x.get("dur_s", 0) <= 0]
    rates = [len(x["text"]) / x["dur_s"] for x in items if x.get("dur_s", 0) > 0]
    return dict(kind="tts", n=len(items), silent=bad, chars_per_s=round(sum(rates) / max(len(rates), 1), 2), quality=hold("HOLD:weights — субъективное качество RU/ES-голоса оценивают люди на живых весах"))
def voice_compare(asr_pairs, tts_items): return dict(asr=asr_report(asr_pairs), tts=tts_report(tts_items), merged_score=None)     # единой оценки нет намеренно
IMPLS = ("rules", "weights", "prompt")
def role_contract(role, inputs, outputs, declared_impl, actual_impl):
    miss = [k for k, v in (("inputs", inputs), ("outputs", outputs)) if not v]
    if declared_impl not in IMPLS or actual_impl not in IMPLS: miss.append("impl")
    return dict(role=role, ok=not miss and declared_impl == actual_impl, missing=miss, impl=actual_impl, mislabel=declared_impl != actual_impl and not miss and "заявлено %s, фактически %s" % (declared_impl, actual_impl))
def is_echo(heard, playing, thr=.7):
    h, p = _tok(heard), _tok(playing)
    if not h: return False
    return sum(w in p for w in h) / len(h) >= thr
def barge_in(heard, lang, nox_playing_text):
    if is_echo(heard, nox_playing_text): return dict(kind="echo", interrupt=False)
    return classify_overlap(heard, lang)
