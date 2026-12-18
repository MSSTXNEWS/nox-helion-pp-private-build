"""Голосовой тракт — только адаптеры (ленивая загрузка, без нагрузочных тестов). Конфиг: voice/config.json.
ASR: faster-whisper | onnx-asr (gigaam-v3) | sherpa-onnx; VAD: silero (onnx) ; TTS: kokoro-onnx | piper."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "config.json")))
def asr(audio_path, engine=None):
    engine = engine or CFG["asr_default"]
    if engine == "gigaam":
        import onnx_asr; return onnx_asr.load_model(CFG["gigaam_model"], CFG["gigaam_path"]).recognize(audio_path)
    if engine == "whisper":
        from faster_whisper import WhisperModel
        m = WhisperModel(CFG["whisper_path"], device="cpu", compute_type="int8")
        segs, _ = m.transcribe(audio_path, vad_filter=True); return " ".join(s.text.strip() for s in segs)
    raise ValueError(engine)
def tts(text, out_wav, engine=None, voice=None):
    engine = engine or CFG["tts_default"]
    if engine == "kokoro":
        import kokoro_onnx, soundfile as sf
        k = kokoro_onnx.Kokoro(CFG["kokoro_model"], CFG["kokoro_voices"]); a, sr = k.create(text, voice=voice or CFG["kokoro_voice"], lang=CFG.get("kokoro_lang", "en-us")); sf.write(out_wav, a, sr); return out_wav
    if engine == "piper":
        from piper import PiperVoice
        import wave
        v = PiperVoice.load(CFG["piper_model"])
        with wave.open(out_wav, "wb") as w: v.synthesize_wav(text, w)
        return out_wav
    raise ValueError(engine)
