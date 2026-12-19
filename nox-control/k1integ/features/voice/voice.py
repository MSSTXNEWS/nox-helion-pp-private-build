#!/usr/bin/env python3
"""features/voice/voice.py — голосовой тракт NOX: STT (GigaAM-v3, запасной faster-whisper) и TTS (Kokoro en/es; ru — только если задан движок).
Каждая функция сначала проверяет наличие библиотеки и весов; нет — возвращает/бросает VoiceHold с причиной (без имитации звука/текста).
Предобработка текста для TTS: lexicon_core.preprocess (числа словами + spoken-замены). Подсказка Whisper: lexicon bias (<=223 токена).
Конфиг (необязателен) $ROOT/config/voice.json:
  {"stt":{"gigaam_model":"v3_e2e_rnnt","whisper_model_dir":"/workspace/nox/models/mx/faster-whisper-..."},
   "tts":{"kokoro_voice":{"en":"af_heart","es":"ef_dora"},"ru":{"argv":["piper","--model","/path/ru.onnx","--output_file","{out}"]}}}
Запуск: voice.py check | stt <wav> [--lang ru] | tts "<текст>" --lang en|es|ru --out out.wav | selftest
"""
import importlib.util, json, math, os, pathlib, shutil, subprocess, sys, tempfile, wave

ROOT = pathlib.Path(os.environ.get("NOX_ROOT", "/workspace/nox"))
sys.path.insert(0, str(ROOT / "organs/lexicon")); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "organs/lexicon"))
CFG = pathlib.Path(os.environ.get("NOX_VOICE_CFG", str(ROOT / "config/voice.json")))
MAX_CHUNK_S = 24.0  # GigaAM: до ~25 с без longform (longform требует pyannote/HF-токен — не используем)
KOKORO_LANG = {"en": "a", "es": "e"}
KOKORO_VOICE = {"en": "af_heart", "es": "ef_dora"}


class VoiceHold(Exception):
    pass


def cfg():
    try: return json.loads(CFG.read_text())
    except FileNotFoundError: return {}


def has(mod):
    try: return importlib.util.find_spec(mod) is not None
    except (ImportError, ValueError): return False


def find_weights(*subs):
    hits = []
    for top in ("models",):
        base = ROOT / top
        if not base.is_dir(): continue
        for dp, dns, _ in os.walk(base):
            if dp[len(str(base)):].count(os.sep) >= 3: dns[:] = []
            for d in list(dns):
                if any(s in d.lower() for s in subs): hits.append(os.path.join(dp, d))
    return hits[:5]


def check():
    c = cfg()
    out = {"ffmpeg": bool(shutil.which("ffmpeg")), "lexicon_db": (ROOT / "state/lexicon.sqlite").exists(),
           "stt_gigaam": {"lib": has("gigaam"), "weights_dir": find_weights("gigaam")},
           "stt_whisper": {"lib": has("faster_whisper"), "weights_dir": find_weights("faster-whisper", "whisper")},
           "tts_kokoro": {"lib": has("kokoro"), "weights_dir": find_weights("kokoro"), "langs": list(KOKORO_LANG)},
           "tts_ru": {"configured": bool((c.get("tts") or {}).get("ru")), "note": "Kokoro не поддерживает русский; нужен свой движок в config/voice.json"}}
    g = out["stt_gigaam"]; w = out["stt_whisper"]; k = out["tts_kokoro"]
    out["verdict"] = {"stt": "OK" if g["lib"] else "FALLBACK_WHISPER" if w["lib"] else "HOLD:no_stt_lib",
                      "tts_en_es": "OK" if k["lib"] else "HOLD:no_kokoro_lib", "tts_ru": "OK" if out["tts_ru"]["configured"] else "HOLD:no_ru_engine"}
    return out


def read_wav16(path):
    """-> (list int16 bytes, rate). Требуется 16 кГц моно PCM16; иначе конвертируем ffmpeg'ом во временный файл."""
    def ok(w): return w.getnchannels() == 1 and w.getframerate() == 16000 and w.getsampwidth() == 2
    try:
        with wave.open(path) as w:
            if ok(w): return path, None
    except (wave.Error, EOFError): pass
    if not shutil.which("ffmpeg"): raise VoiceHold("wav не 16k mono PCM16 и нет ffmpeg для конвертации")
    tmp = tempfile.mkstemp(suffix=".wav")[1]
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", "16000", "-sample_fmt", "s16", tmp], capture_output=True)
    if r.returncode: raise VoiceHold("ffmpeg: " + r.stderr.decode(errors="replace")[:150])
    return tmp, tmp


def split_chunks(path, max_s=MAX_CHUNK_S, win_s=0.2):
    """Режет 16k mono wav на куски <= max_s по самому тихому окну в последних 4 с куска. -> [(tmp_path, start_s)]"""
    import array
    with wave.open(path) as w:
        n, rate = w.getnframes(), w.getframerate(); raw = w.readframes(n)
    a = array.array("h"); a.frombytes(raw)
    if n <= max_s * rate: return [(path, 0.0)]
    win = int(win_s * rate); maxn = int(max_s * rate); cuts = []; s = 0
    while len(a) - s > maxn:
        lo, hi = s + maxn - int(4 * rate), s + maxn; best, bi = None, hi
        for i in range(lo, hi - win, win):
            e = sum(abs(x) for x in a[i:i + win]) / win
            if best is None or e < best: best, bi = e, i + win // 2
        cuts.append((s, bi)); s = bi
    cuts.append((s, len(a))); out = []
    for s, e in cuts:
        p = tempfile.mkstemp(suffix=".wav")[1]
        with wave.open(p, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(a[s:e].tobytes())
        out.append((p, s / rate))
    return out


def stt(path, lang="ru"):
    """-> {text, engine, chunks}. GigaAM (ru) -> faster-whisper (любой язык, с lexicon-bias). Нет движка — VoiceHold."""
    wav, tmp = read_wav16(path); chunks = split_chunks(wav); texts = []; engine = None
    try:
        if has("gigaam") and lang == "ru":
            import gigaam
            model = gigaam.load_model(cfg().get("stt", {}).get("gigaam_model", "v3_e2e_rnnt")); engine = "gigaam"
            for p, _ in chunks:
                r = model.transcribe(p); texts.append((r if isinstance(r, str) else getattr(r, "text", str(r))).strip())
        elif has("faster_whisper"):
            from faster_whisper import WhisperModel
            md = cfg().get("stt", {}).get("whisper_model_dir") or "small"; engine = "faster-whisper"
            m = WhisperModel(md, device="auto", compute_type="auto"); prompt = None
            try:
                import lexicon_core as L
                if (ROOT / "state/lexicon.sqlite").exists(): prompt = L.bias_prompt(L.connect(), lang)["prompt"] or None
            except Exception: prompt = None
            for p, _ in chunks:
                segs, _i = m.transcribe(p, language=lang, initial_prompt=prompt); texts.append(" ".join(s.text.strip() for s in segs))
        else:
            raise VoiceHold("нет STT-движка: gigaam (ru) или faster_whisper не установлены")
    finally:
        for p, _ in chunks:
            if p != wav and os.path.exists(p): os.unlink(p)
        if tmp and os.path.exists(tmp): os.unlink(tmp)
    return {"text": " ".join(t for t in texts if t), "engine": engine, "chunks": len(chunks)}


def tts(text, lang, out_path):
    """-> {path, engine, seconds}. en/es: Kokoro; ru: внешний движок из config/voice.json (argv с {out}); иначе VoiceHold."""
    try:
        import lexicon_core as L
        db = ROOT / "state/lexicon.sqlite"; text = L.preprocess(text, lang, L.connect() if db.exists() else None)
    except ImportError: pass
    if lang in KOKORO_LANG:
        if not has("kokoro"): raise VoiceHold("kokoro не установлен")
        import numpy as np
        from kokoro import KPipeline
        voice = (cfg().get("tts", {}).get("kokoro_voice") or {}).get(lang, KOKORO_VOICE[lang]); pipe = KPipeline(lang_code=KOKORO_LANG[lang]); parts = []
        for _gs, _ps, audio in pipe(text, voice=voice):
            if audio is not None: parts.append(np.asarray(audio, dtype="float32"))
        if not parts: raise VoiceHold("kokoro не вернул аудио")
        pcm = (np.clip(np.concatenate(parts), -1, 1) * 32767).astype("<i2")
        with wave.open(out_path, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm.tobytes())
        return {"path": out_path, "engine": "kokoro:" + voice, "seconds": round(len(pcm) / 24000, 2)}
    if lang == "ru":
        argv = (cfg().get("tts") or {}).get("ru", {}).get("argv")
        if not argv: raise VoiceHold("RU TTS не настроен: Kokoro не поддерживает русский; задайте tts.ru.argv в config/voice.json")
        if not shutil.which(argv[0]) and not os.path.exists(argv[0]): raise VoiceHold("RU TTS бинарь не найден: " + argv[0])
        r = subprocess.run([x.replace("{out}", out_path) for x in argv], input=text.encode(), capture_output=True, timeout=300)
        if r.returncode or not os.path.exists(out_path): raise VoiceHold("RU TTS rc=%s %s" % (r.returncode, r.stderr.decode(errors="replace")[:150]))
        with wave.open(out_path) as w: sec = w.getnframes() / w.getframerate()
        return {"path": out_path, "engine": "external:" + argv[0], "seconds": round(sec, 2)}
    raise VoiceHold("язык не поддержан: %s" % lang)


def selftest():
    import array, struct
    p = tempfile.mkstemp(suffix=".wav")[1]; rate = 16000
    sig = array.array("h", [int(8000 * math.sin(i / 20)) if (i // 8000) % 2 == 0 or i % 100 else 0 for i in range(rate * 60)])
    with wave.open(p, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(sig.tobytes())
    ch = split_chunks(p); assert len(ch) >= 3 and all(os.path.getsize(c[0]) <= MAX_CHUNK_S * rate * 2 + 100 for c in ch)
    assert abs(sum(os.path.getsize(c[0]) - 44 for c in ch) - len(sig) * 2) < 100
    for c, _ in ch: os.unlink(c)
    os.unlink(p); return {"selftest": "ok", "chunks": len(ch)}


if __name__ == "__main__":
    a = sys.argv[1:] or ["check"]
    try:
        if a[0] == "check": print(json.dumps(check(), ensure_ascii=False, indent=1))
        elif a[0] == "stt": print(json.dumps(stt(a[1], a[a.index("--lang") + 1] if "--lang" in a else "ru"), ensure_ascii=False))
        elif a[0] == "tts": print(json.dumps(tts(a[1], a[a.index("--lang") + 1], a[a.index("--out") + 1]), ensure_ascii=False))
        elif a[0] == "selftest": print(json.dumps(selftest()))
        else: sys.exit("usage: check | stt WAV [--lang L] | tts TEXT --lang L --out F | selftest")
    except VoiceHold as e:
        print(json.dumps({"status": "HOLD", "why": str(e)}, ensure_ascii=False)); sys.exit(3)
