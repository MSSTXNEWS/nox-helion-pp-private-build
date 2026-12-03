# -*- coding: utf-8 -*-
"""#16 Голос: STT (whisper.cpp) + VAD (silero onnx / энергетический) + TTS (kokoro onnx), full-duplex с barge-in.
Движки подключаются лениво; нет движка -> HOLD с причиной. Вся логика дуплекса — чистый конечный автомат (тестируется без звука).
Аудио: PCM16 mono 16 кГц фреймами 30 мс."""
import array, io, json, math, os, urllib.request, uuid, wave
from common import ROOT, port, hold, have, trace, ask, sys_msg, ban
import cascade
SR = 16000; FRAME = int(SR * 0.03)

class EnergyVAD:
    """Фолбэк без моделей: порог по RMS с адаптивным шумовым полом."""
    def __init__(s, k=3.0, floor=200.0): s.floor = floor; s.k = k
    def is_speech(s, pcm):
        a = array.array("h"); a.frombytes(pcm)
        if not a: return False
        rms = math.sqrt(sum(x * x for x in a) / len(a))
        sp = rms > s.floor * s.k
        if not sp: s.floor = 0.95 * s.floor + 0.05 * max(rms, 20.0)
        return sp
class SileroStream:
    """One 16 kHz mono recording. Preserve block remainder and recurrent model context."""

    def __init__(self, session, with_context):
        import numpy as np
        from voice_ext import BlockAssembler

        self.session = session
        self.blocks = BlockAssembler()
        self.context_size = 64 if with_context else 0
        self.np = np
        self.sample_rate = np.asarray(SR, dtype="int64")
        self.reset()

    def reset(self):
        self.blocks.reset()
        self.state = self.np.zeros((2, 1, 128), dtype="float32")
        self.context = self.np.zeros(self.context_size, dtype="float32")
        self.last_speech = False

    def feed_scores(self, pcm):
        np = self.np
        result = []
        for block in self.blocks.feed(pcm):
            frame = np.frombuffer(block["pcm"], dtype="<i2").astype("float32") / 32768.0
            samples = np.concatenate((self.context, frame)) if self.context_size else frame
            out, self.state = self.session.run(None, {
                "input": samples[None, :], "state": self.state, "sr": self.sample_rate})
            if self.context_size:
                self.context = frame[-self.context_size:].copy()
            score = float(out[0, 0])
            result.append(score)
            self.last_speech = score > 0.5
        return result

    def is_speech(self, pcm):
        scores = self.feed_scores(pcm)
        return any(value > 0.5 for value in scores) if scores else self.last_speech


def make_vad():
    """Use the pinned CPU model when installed or the existing local Silero/energy option."""
    import glob
    import hashlib
    from pathlib import Path

    pinned_name = "silero_vad_16k_op15.onnx"
    folder = Path(os.environ.get("NOX_MICRO_DIR", Path(ROOT) / "models/micro/signals"))
    configured = os.environ.get("NOX_VAD_MODEL")
    try:
        import onnxruntime as ort
        if configured:
            model = Path(configured)
        elif (folder / pinned_name).is_file():
            model = folder / pinned_name
        else:
            model = next((Path(path) for path in sorted(glob.glob(ROOT + "/models/**/silero*vad*.onnx", recursive=True))), None)
        if model is not None:
            with_context = model.name == pinned_name
            if with_context:
                manifest_path = Path(__file__).resolve().parents[1] / "razum/micro_models.json"
                info = json.loads(manifest_path.read_text(encoding="utf-8"))["vad"]["files"][0]
                if model.stat().st_size != info["bytes"]:
                    raise ValueError("Vad size mismatch")
                source = model.read_bytes()
                if info["name"] != pinned_name or hashlib.sha256(source).hexdigest() != info["sha256"]:
                    raise ValueError("Vad checksum mismatch")
            else:
                source = str(model)
            options = ort.SessionOptions()
            options.intra_op_num_threads = options.inter_op_num_threads = 1
            session = ort.InferenceSession(source, options, providers=["CPUExecutionProvider"])
            if {item.name for item in session.get_inputs()} == {"input", "state", "sr"}:
                return SileroStream(session, with_context), "silero"
    except (ImportError, OSError, ValueError, KeyError, RuntimeError):
        pass
    except Exception as exc:
        # ONNX Runtime raises provider-specific exceptions for incompatible older files.
        trace("voice", {"vad_load_error": type(exc).__name__})
    return EnergyVAD(), "energy"

def wav_bytes(pcm, sr=SR):
    b = io.BytesIO()
    with wave.open(b, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm)
    return b.getvalue()
def device():
    """NOX_VOICE_DEVICE=cpu|gpu. cpu (по умолч.) — аренда GPU не нужна; gpu — TTS/STT идут через cascade.gpu('sound') (приоритет над советниками, выгрузка после)."""
    return cascade.device("sound")
# ---- GigaAM-v3 (RU ASR, приоритет над whisper для ru) ----
_GIGA = {"m": None, "tried": False}
def gigaam_dir():
    import glob
    d = os.environ.get("NOX_GIGAAM_DIR")
    if d and os.path.isdir(d): return d
    c = sorted(glob.glob(ROOT + "/models/**/GigaAM-v3", recursive=True)); return c[0] if c else None
def _gigaam_model():
    """Ленивая загрузка (transformers trust_remote_code из локальной папки, офлайн) или pip gigaam. None если нет весов/библиотек."""
    if _GIGA["m"] is not None or _GIGA["tried"]: return _GIGA["m"]
    _GIGA["tried"] = True; d = gigaam_dir()
    if not d: return None
    try:
        from transformers import AutoModel
        m = AutoModel.from_pretrained(d, revision=os.environ.get("NOX_GIGAAM_REV") or None, trust_remote_code=True, local_files_only=True)
        if device() == "gpu":
            try: m = m.to("cuda")
            except Exception: pass
        _GIGA["m"] = m
    except Exception as e:
        trace("voice", dict(gigaam_load_fail=str(e)[:160]))
    return _GIGA["m"]
def gigaam_status():
    d = gigaam_dir()
    if not d: return hold("GigaAM-v3 не найден в models/")
    try: import transformers  # noqa
    except Exception: return hold("GigaAM-v3 на диске (%s), но нет python-пакета transformers/torch (pip install transformers torch torchaudio)" % d)
    return dict(status="OK", dir=d, loaded=_GIGA["m"] is not None)
def _stt_gigaam(pcm):
    """-> текст | None. Модель принимает путь к wav (до ~25 с; длиннее режем и склеиваем)."""
    m = _gigaam_model()
    if m is None: return None
    import tempfile
    try:
        seg = SR * 25 * 2; parts = []
        for i in range(0, max(len(pcm), 1), seg):
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f: f.write(wav_bytes(pcm[i:i + seg]))
            try:
                r = m.transcribe(f.name); parts.append((r if isinstance(r, str) else getattr(r, "text", "") or str(r)).strip())
            finally: os.unlink(f.name)
        return " ".join(p for p in parts if p)
    except Exception as e:
        trace("voice", dict(gigaam_fail=str(e)[:160])); return None
def stt(pcm, lang="ru"):
    """STT: ru -> GigaAM-v3 (если на диске и грузится), иначе whisper.cpp. gpu-режим — под арендой sound; None если нет ни одного движка."""
    if lang == "ru":
        t = _stt_gigaam(pcm)
        if t is not None: return t
    if device() == "gpu":
        with cascade.gpu("sound", "stt") as g:
            return _stt(pcm, lang) if g.get("status") == "OK" else None
    return _stt(pcm, lang)
def _stt(pcm, lang="ru"):
    """whisper.cpp server (/inference). None+HOLD если сервер не поднят."""
    p = port("whisper")
    bd = uuid.uuid4().hex; wav = wav_bytes(pcm)
    body = (f"--{bd}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"a.wav\"\r\nContent-Type: audio/wav\r\n\r\n").encode() + wav + \
           (f"\r\n--{bd}\r\nContent-Disposition: form-data; name=\"language\"\r\n\r\n{lang}\r\n--{bd}\r\nContent-Disposition: form-data; name=\"response_format\"\r\n\r\njson\r\n--{bd}--\r\n").encode()
    try:
        rq = urllib.request.Request(f"http://127.0.0.1:{p}/inference", data=body, headers={"Content-Type": "multipart/form-data; boundary=" + bd})
        return json.load(urllib.request.urlopen(rq, timeout=60)).get("text", "").strip()
    except Exception as e:
        return None
def tts_piper(text):
    """RU-голос: Piper (бинарь piper + модель ru_RU *.onnx в models/tts). Kokoro-82M русского не поддерживает."""
    import glob, subprocess
    m = glob.glob(ROOT + "/models/**/ru_RU*.onnx", recursive=True)
    if not (have("piper") and m): return hold("RU-TTS: нет piper или модели ru_RU*.onnx (Kokoro без русского) — HOLD, не выдумываем")
    r = subprocess.run(["piper", "-m", m[0], "--output-raw"], input=text.encode(), capture_output=True, timeout=120)
    return (r.stdout, 22050) if r.stdout else hold("piper пусто")
def tts(text, lang="ru"):
    """guard 3 запретов -> (gpu: аренда sound, выгрузка после) -> синтез. cpu: как раньше, без аренды."""
    b = ban(text)
    if b: return b
    if device() == "gpu":
        with cascade.gpu("sound") as g:
            return g if g.get("status") != "OK" else _tts(text, lang)
    return _tts(text, lang)
def _tts(text, lang="ru"):
    if lang == "ru": return tts_piper(text)
    """kokoro-onnx (pip kokoro-onnx) -> (pcm16, sr) или hold. Голос ru: у Kokoro нет сильного ru — честно HOLD по качеству, см. NOTES."""
    try:
        import glob; from kokoro_onnx import Kokoro
        m = glob.glob(ROOT + "/models/**/kokoro*.onnx", recursive=True); v = glob.glob(ROOT + "/models/**/voices*.bin", recursive=True)
        if not (m and v): return hold("нет файлов kokoro .onnx/voices")
        k = Kokoro(m[0], v[0]); samples, sr = k.create(text, voice=os.environ.get("NOX_VOICE", "af_sarah"), speed=1.0, lang=os.environ.get("NOX_TTS_LANG", "en-us"))
        pcm = array.array("h", [max(-32768, min(32767, int(x * 32767))) for x in samples]).tobytes()
        return pcm, sr
    except Exception as e:
        return hold("kokoro недоступен: %s" % str(e)[:80])

class Duplex:
    """Full-duplex автомат. feed(frame) -> события. Состояния: idle -> listening -> thinking -> speaking.
    Barge-in: речь пользователя во время speaking немедленно останавливает TTS (событие 'barge_in').
    on_utterance(pcm)->текст ответа (по умолчанию STT->LLM); speak(text) запускается снаружи по событию 'say'."""
    def __init__(s, vad, start_frames=3, end_frames=14, min_utt=8):
        s.vad = vad; s.state = "idle"; s.buf = []; s.hit = 0; s.sil = 0
        s.sf, s.ef, s.mu = start_frames, end_frames, min_utt
    def feed(s, frame):
        ev = []; sp = s.vad.is_speech(frame)
        if s.state == "speaking":
            s.hit = s.hit + 1 if sp else 0
            if s.hit >= s.sf:
                s.state = "listening"; s.buf = [frame]; s.sil = 0; ev.append(("barge_in", None))
            return ev
        if s.state in ("idle",):
            s.hit = s.hit + 1 if sp else 0
            if sp: s.buf.append(frame)
            else: s.buf = []
            if s.hit >= s.sf: s.state = "listening"; s.sil = 0; ev.append(("speech_start", None))
        elif s.state == "listening":
            s.buf.append(frame); s.sil = 0 if sp else s.sil + 1
            if s.sil >= s.ef:
                pcm = b"".join(s.buf[:-s.ef] or s.buf); n = len(s.buf) - s.ef
                s.buf = []; s.hit = 0
                if n >= s.mu: s.state = "thinking"; ev.append(("utterance", pcm))
                else: s.state = "idle"
        return ev
    def thinking_done(s, speak=True): s.state = "speaking" if speak else "idle"; s.hit = 0
    def speaking_done(s):
        if s.state == "speaking": s.state = "idle"

def respond(pcm, history=None):
    """STT -> тело NOX (порт body) -> текст. Трасса пишется для будущей дистилляции."""
    t = stt(pcm)
    if t is None: return hold("STT: GigaAM-v3 не загрузился и whisper-сервер не отвечает (порт %d)" % port("whisper"))
    if not t: return dict(status="OK", text="", reply="")
    msgs = [sys_msg("Голосовой диалог: отвечай коротко, разговорно, 1–3 фразы.")] + (history or []) + [{"role": "user", "content": t}]
    r = ask("body", msgs, max_tokens=300)
    if r is None: return hold("LLM body недоступен", text=t)
    trace("voice", dict(user=t, reply=r)); return dict(status="OK", text=t, reply=r)

if __name__ == "__main__":
    v, name = make_vad()
    print("VAD:", name, "| whisper-порт:", port("whisper"), "| tts:", tts("test"))
