# -*- coding: utf-8 -*-
"""Smart Turn (CPU, onnxruntime): закончил ли говорящий мысль. КАНДИДАТ: Silero VAD остаётся первичным, пока HOLD не снят
живой проверкой на человеческих голосах. Без модели/зависимостей — честно возвращает None (решение не принимается)."""
import os
os.environ["CUDA_VISIBLE_DEVICES"] = ""
MODEL = os.environ.get("NOX_SMART_TURN", "/dev/shm/nox_func/smart-turn/model.onnx")
SR = 16000; MAX_S = 8   # smart-turn смотрит до 8 с хвоста речи
_sess = None

def _load():
    global _sess
    if _sess is None and os.path.exists(MODEL):
        import onnxruntime as ort
        so = ort.SessionOptions(); so.intra_op_num_threads = 1
        _sess = ort.InferenceSession(MODEL, so, providers=["CPUExecutionProvider"])
    return _sess

def _features(audio):
    """Лог-мел признаки (Whisper-стиль) — нужен transformers WhisperFeatureExtractor; нет его -> None."""
    import numpy as np
    a = np.asarray(audio, dtype="float32")[-SR * MAX_S:]
    try:
        from transformers import WhisperFeatureExtractor
        fe = WhisperFeatureExtractor(chunk_length=MAX_S)
        return fe(a, sampling_rate=SR, return_tensors="np", padding="max_length", max_length=SR * MAX_S).input_features.astype("float32")
    except Exception:
        return None

def turn_complete(audio, threshold=0.5):
    """audio: float PCM 16 кГц (хвост речи). Возвращает {"complete":bool,"p":float} или None если не можем судить."""
    s = _load()
    if s is None: return None
    f = _features(audio)
    if f is None: return None
    p = float(s.run(None, {s.get_inputs()[0].name: f})[0].reshape(-1)[0])
    return {"complete": p >= threshold, "p": p}

def should_yield_playback(user_speaking_vad):
    """Перебивание: пока VAD (Silero, первичный) слышит пользователя — остановить проигрывание ответа."""
    return bool(user_speaking_vad)

def decide(audio, vad_speaking, threshold=0.5):
    """'wait' пока говорит/не закончил, 'respond' когда закончил, 'vad_only' если Smart Turn недоступен (fallback = Silero)."""
    if vad_speaking: return "wait"
    r = turn_complete(audio, threshold)
    return "vad_only" if r is None else ("respond" if r["complete"] else "wait")
