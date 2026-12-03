# -*- coding: utf-8 -*-
"""Голос, расширение (канон): NX10-B15*, UC N17-03/06/07/09/10, C10G-QU5F309KKXHT-IL7XK0, C10G-2EVI0WAW5P7L-ODGM2C, UC N02-10.
Чистая логика на stdlib, PCM16 mono; живых весов не требует."""
import array, hashlib, itertools, time
BLOCK = 512
class BlockAssembler:
    """NX10-B15-01: любые сетевые кадры -> одни и те же 512-сэмпловые блоки детектора (без потери/дублей сэмплов).
    Блок = dict(idx, start (сэмпл), pcm, padded). Хвост < 512 держится в остатке; flush() добивает тишиной с пометкой padded."""
    def __init__(s, block=BLOCK): s.block = block; s.buf = array.array("h"); s.pos = 0; s.idx = 0; s.total_in = 0
    def feed(s, pcm):
        a = array.array("h"); a.frombytes(pcm[:len(pcm) // 2 * 2]); s.total_in += len(a); s.buf.extend(a); out = []
        while len(s.buf) >= s.block:
            out.append(dict(idx=s.idx, start=s.pos, pcm=s.buf[:s.block].tobytes(), padded=0)); del s.buf[:s.block]; s.pos += s.block; s.idx += 1
        return out
    def flush(s):
        """Конец потока: остаток добить нулями; padded = число добавленных сэмплов (отдельная пометка)."""
        if not s.buf: return []
        pad = s.block - len(s.buf); b = s.buf.tobytes() + b"\0" * 2 * pad
        r = dict(idx=s.idx, start=s.pos, pcm=b, padded=pad); s.pos += len(s.buf); s.buf = array.array("h"); s.idx += 1; return [r]
    def remainder(s): return len(s.buf)
    def reset(s):
        """NX10-B15-03: разрыв сеанса — остаток старого НЕ переходит в новый. Возвращает число отброшенных сэмплов."""
        n = len(s.buf); s.__init__(s.block); return n
def offline_blocks(pcm, block=BLOCK):
    a = BlockAssembler(block); return a.feed(pcm) + a.flush()
def split_frames(pcm, sizes):
    """Нарезка PCM на кадры циклом размеров (в сэмплах), напр. [480], [512], [480,512,333,1]."""
    out, i = [], 0
    for n in itertools.cycle(sizes):
        if i >= len(pcm): break
        out.append(pcm[i:i + 2 * n]); i += 2 * n
    return out
def run_stream(frames, block=BLOCK):
    a = BlockAssembler(block); bl = []
    for f in frames: bl += a.feed(f)
    return bl + a.flush(), a
def compare_blocks(pcm, sizes_list=([480], [512], [480, 512, 333, 1, 1024], [1])):
    """NX10-B15-02: байтовое сравнение с офлайн-эталоном. -> отчёт; ok только если все последовательности совпали и каждый сэмпл учтён 1 раз."""
    ref = offline_blocks(pcm); rh = hashlib.sha256(b"".join(b["pcm"] for b in ref)).hexdigest(); rep = []
    for sz in sizes_list:
        bl, a = run_stream(split_frames(pcm, sz))
        same = [(b["idx"], b["start"], b["pcm"], b["padded"]) for b in bl] == [(b["idx"], b["start"], b["pcm"], b["padded"]) for b in ref]
        covered = sum(BLOCK - b["padded"] for b in bl)
        rep.append(dict(frames=sz, blocks=len(bl), same_as_offline=same, samples_in=a.total_in, samples_covered=covered, tail_padded=bl[-1]["padded"] if bl else 0,
                        sha=hashlib.sha256(b"".join(b["pcm"] for b in bl)).hexdigest()))
    return dict(ok=all(r["same_as_offline"] and r["samples_in"] == r["samples_covered"] for r in rep), offline_sha=rh, runs=rep)
def session_break_check(pcm_old, pcm_new, cut_samples):
    """NX10-B15-03: поток 1 обрывается cut_samples, затем reset и новый поток; новые блоки должны совпасть с офлайном нового и не содержать байт старого."""
    a = BlockAssembler(); a.feed(pcm_old[:2 * cut_samples]); dropped = a.reset()
    bl = a.feed(pcm_new) + a.flush(); ref = offline_blocks(pcm_new)
    return dict(ok=[b["pcm"] for b in bl] == [b["pcm"] for b in ref], dropped_old_samples=dropped, old_leak=False if dropped >= 0 and [b["pcm"] for b in bl] == [b["pcm"] for b in ref] else True)

# ---- N17-06 / IL7XK0: cancel_token, учёт услышанного ----
class Utterance:
    """generation_id/utterance_id/chunk_id; по каждому чанку: recognized/synthesized/played раздельно. barge_in() отменяет всё, поздние пакеты старого generation отбрасываются."""
    def __init__(s, generation_id): s.gen = generation_id; s.cancelled = False; s.chunks = {}; s.played_ms = 0
    def synth(s, chunk_id, text, ms): s.chunks[chunk_id] = dict(text=text, ms=ms, synth=True, played=0)
    def played(s, chunk_id, ms, gen=None):
        if s.cancelled or (gen is not None and gen != s.gen): return False      # запоздалый пакет — в мусор
        c = s.chunks.get(chunk_id)
        if not c: return False
        c["played"] = min(c["ms"], c["played"] + ms); return True
    def barge_in(s): s.cancelled = True; return s.heard()
    def heard(s):
        """Сохраняется только реально услышанное: полностью сыгранные чанки + пропорциональная часть прерванного."""
        out = []
        for cid, c in s.chunks.items():
            if c["played"] <= 0: continue
            if c["played"] >= c["ms"]: out.append(c["text"])
            else: w = c["text"].split(); k = int(len(w) * c["played"] / c["ms"]); out.append(" ".join(w[:k]) + (" …" if k < len(w) else ""))
        return " ".join(out).strip()
    def accounting(s): return dict(synthesized_ms=sum(c["ms"] for c in s.chunks.values()), played_ms=sum(c["played"] for c in s.chunks.values()), heard=s.heard(), cancelled=s.cancelled)

# ---- N17-07: смысловые отрезки для Piper с ограниченной очередью ----
import re
def sentence_chunks(text, max_chars=160):
    parts = re.split(r"(?<=[.!?…;:])\s+", text.strip()); out = []
    for p in parts:
        while len(p) > max_chars:
            cut = p.rfind(",", 0, max_chars); cut = cut if cut > 20 else p.rfind(" ", 0, max_chars); cut = cut if cut > 0 else max_chars
            out.append(p[:cut + (1 if p[cut:cut + 1] == "," else 0)].strip()); p = p[cut + 1:].strip() if p[cut:cut + 1] in (",", " ") else p[cut:]
        if p: out.append(p)
    return out
class TTSQueue:
    """Ограничение подготовленных секунд; cancel очищает; request_id и язык сохраняются."""
    def __init__(s, request_id, lang="ru", max_sec=6.0, cps=14.0): s.rid = request_id; s.lang = lang; s.max = max_sec; s.cps = cps; s.q = []; s.cancelled = False
    def est(s, t): return len(t) / s.cps
    def prepared_sec(s): return sum(s.est(t) for t in s.q)
    def offer(s, text):
        if s.cancelled: return False
        if s.q and s.prepared_sec() + s.est(text) > s.max: return False       # backpressure: не ждём и не растим очередь
        s.q.append(text); return True
    def pop(s): return s.q.pop(0) if s.q and not s.cancelled else None
    def cancel(s): n = len(s.q); s.q.clear(); s.cancelled = True; return n

# ---- N17-09: jitter buffer ----
class JitterBuffer:
    def __init__(s, gen=1, min_depth=2, max_depth=8, max_delay_ms=400):
        s.gen = gen; s.pk = {}; s.next = 0; s.depth = min_depth; s.lo, s.hi = min_depth, max_depth; s.maxd = max_delay_ms; s.arr = []; s.dropped = dict(stale_gen=0, late=0, dup=0)
    def push(s, seq, gen, ms, now_ms):
        if gen != s.gen: s.dropped["stale_gen"] += 1; return False
        if seq < s.next: s.dropped["late"] += 1; return False
        if seq in s.pk: s.dropped["dup"] += 1; return False
        s.pk[seq] = (ms, now_ms)
        if s.arr: j = abs((now_ms - s.arr[-1]) - ms); s.depth = max(s.lo, min(s.hi, int(round(s.depth * .8 + (1 + j / max(ms, 1)) * .2 * 2))))
        s.arr.append(now_ms); return True
    def pop(s, now_ms):
        if s.next in s.pk and (len(s.pk) >= s.depth or now_ms - s.pk[s.next][1] >= s.maxd): s.pk.pop(s.next); s.next += 1; return s.next - 1
        if s.next not in s.pk and s.pk and now_ms - min(v[1] for v in s.pk.values()) >= s.maxd: s.next += 1; return None   # потеря: ждём не дольше потолка
        return None
    def new_generation(s, gen): s.gen = gen; s.pk.clear(); s.next = 0

# ---- ODGM2C: четыре вида перекрывающейся речи ----
BACKCH = {"ru": {"угу", "ага", "ясно", "понятно", "да", "ну"}, "es": {"ajá", "aja", "ya", "claro", "vale", "mhm", "ok"}}
STOPS = {"ru": {"стоп", "хватит", "подожди", "замолчи", "остановись"}, "es": {"para", "basta", "espera", "alto", "silencio"}}
def classify_overlap(text, lang="ru", addressed_to_nox=True, source="mic_user"):
    """-> backchannel (продолжаем) | stop (прерываем озвучку) | side_talk | tv (фон; не прерывает)."""
    w = re.findall(r"[\wñáéíóúü]+", (text or "").lower())
    if source == "tv" or source == "media": return dict(kind="tv", interrupt=False)
    if not addressed_to_nox: return dict(kind="side_talk", interrupt=False)
    if w and w[0] in STOPS.get(lang, ()) or (len(w) <= 3 and any(x in STOPS.get(lang, ()) for x in w)): return dict(kind="stop", interrupt=True)
    if w and len(w) <= 2 and all(x in BACKCH.get(lang, ()) for x in w): return dict(kind="backchannel", interrupt=False)
    return dict(kind="stop" if len(w) > 2 else "backchannel", interrupt=len(w) > 2, note="content_speech")

# ---- N17-03: настройки трека, без двойной обработки ----
def audio_processing_plan(track_settings, server_rnnoise=False):
    ec, ns = track_settings.get("echoCancellation"), track_settings.get("noiseSuppression")
    return dict(browser_aec=bool(ec), browser_ns=bool(ns), server_rnnoise=bool(server_rnnoise and not ns),
                double_processing=bool(server_rnnoise and ns), note="RNNoise включается только если браузерный NS выключен" if server_rnnoise and ns else "")

# ---- N02-10: слабые сигналы голоса не равны «злости» ----
def voice_text_signal(text_label, text_score, loud=None, pause=None, rate=None, noise_high=False):
    """Громкость сама по себе — не эмоция; при шуме/сомнении голос снижает уверенность, а не меняет метку."""
    conf = text_score; flags = []
    if loud and text_label not in ("negative", "anger"): flags.append("громкость без текстового подтверждения — не злость"); conf *= .8
    if noise_high: flags.append("шум: голосовые признаки не учтены")
    return dict(label=text_label, confidence=round(conf, 3), voice_used=not noise_high, flags=flags)

# ---- N17-10: нормализация событий двусторонней речи (стенд, не подмена основного тракта) ----
def normalize_duplex_events(events, system):
    """events: [(t_ms, 'in'|'out', 'start'|'end'|'interrupt')] -> метрики: перекрытия, очередность, latency прерывания."""
    ev = sorted(events); out_open = None; overlaps = 0; lat = []; turns = []
    for t, d, k in ev:
        if d == "out" and k == "start": out_open = t; turns.append("out")
        elif d == "out" and k in ("end", "interrupt"): out_open = None
        elif d == "in" and k == "start":
            turns.append("in")
            if out_open is not None: overlaps += 1; lat.append(t)
        if k == "interrupt" and lat: lat[-1] = t - lat[-1]
    return dict(system=system, isolated=True, overlaps=overlaps, interrupt_latency_ms=[x for x in lat if x < 10**6], turns=turns)

def inventory(ports=None, models_root=None):
    """UC N17-01: инвентаризация имеющегося голосового тракта (бинарники, порты, веса). Отчёт канона не доказательство: порты проверяются сокетом."""
    import glob, os, shutil, socket
    from common import port, ROOT
    r = dict(binaries={b: bool(shutil.which(b)) for b in ("piper", "whisper-server", "ffmpeg")}, ports={}, models={}, voice_service_py=os.path.exists(os.path.join(ROOT, "voice_service.py")))
    for n in (ports or ("whisper", "body")):
        p = port(n); s = socket.socket(); s.settimeout(.3)
        try: r["ports"][n] = dict(port=p, listening=(s.connect_ex(("127.0.0.1", p)) == 0))
        finally: s.close()
    root = models_root or os.path.join(ROOT, "models")
    for k, pat in dict(silero="**/silero*vad*.onnx", piper_ru="**/ru_RU*.onnx", gigaam="**/GigaAM-v3", kokoro="**/kokoro*.onnx").items(): r["models"][k] = bool(glob.glob(os.path.join(root, pat), recursive=True))
    r["live"] = all(v["listening"] for v in r["ports"].values()) and r["binaries"]["piper"]
    r["verdict"] = "OK" if r["live"] else "HOLD:server-live — тракт не доказан живым; отчёт канона о голосе не считается доказательством"
    return r
