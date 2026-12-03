# -*- coding: utf-8 -*-
"""Медиа-расширение (канон): UC N19-05/06, N20-03/06/07, N08-08, D19 (radio), UC I45/I48/I84 (кино/медиатека), F22/F26/J04 (плеер, субтитры, таймкод).
Логика без весов: сцены по разности кадров, таймкоды, сценарий, партитура/MIDI, звуковая сцена (параметрические тоны), radio-буфер."""
import array, hashlib, json, math, re, struct, wave, io
from common import ban, hold
# ---- N19-05: сцены ----
def scene_cuts(frames, thr=0.35, period=None):
    """frames: [(pts, vector)] уменьшенных кадров. Порог по средней абсолютной разнице; периодическая выборка покрывает длинные планы; карта покрытия."""
    cuts = [frames[0][0]] if frames else []; last_key = frames[0][0] if frames else 0
    for (p0, a), (p1, b) in zip(frames, frames[1:]):
        d = sum(abs(x - y) for x, y in zip(a, b)) / max(len(a), 1)
        if d >= thr: cuts.append(p1); last_key = p1
        elif period and p1 - last_key >= period: cuts.append(p1); last_key = p1
    end = frames[-1][0] if frames else 0; spans = list(zip(cuts, cuts[1:] + [end]))
    return dict(keyframes=cuts, coverage=[dict(start=a, end=b, covered=True) for a, b in spans], gaps=[(a, b) for a, b in spans if b - a > (period or 1e9)])
# ---- N19-06: единая ось времени ----
def to_media_time(frame_idx, pts_table): return pts_table[frame_idx]            # переменный FPS: PTS-таблица, а не idx/fps
def align_transcript(segments, audio_offset=0.0, trim_start=0.0):
    return [dict(s, start=round(s["start"] + audio_offset - trim_start, 3), end=round(s["end"] + audio_offset - trim_start, 3)) for s in segments]
def what_is_here(player_pos, transcript, frames_pts, window=3.0):
    """«Что здесь происходит»: интервал вокруг положения плеера, только реально показанное (не будущее)."""
    lo, hi = max(0.0, player_pos - window), player_pos
    return dict(interval=(lo, hi), speech=[s["text"] for s in transcript if s["end"] > lo and s["start"] <= hi], frames=[p for p in frames_pts if lo <= p <= hi])
def seen_so_far(pos, transcript): return [s["text"] for s in transcript if s["start"] < pos]    # проверка 11: ответ только по уже увиденному
# ---- N08-08: эпизод с якорями ----
def episode(eid, text, anchors):
    ok = []
    for a in anchors:
        if not a.get("file_id") or a.get("revision") is None: raise ValueError("якорь без file_id/revision")
        ok.append({k: a[k] for k in ("file_id", "revision", "page", "region", "interval") if k in a})
    return dict(episode_id=eid, text=text, anchors=ok, binary_stored=False)
def open_anchor(ep, i=0): return dict(open=ep["anchors"][i])
# ---- N20-03: киносценарий и разбивка ----
SLUG = re.compile(r"^(INT|EXT|ИНТ|НАТ)\.?\s+(.+?)\s*[-–—]\s*(.+)$", re.I)
def parse_script(text):
    scenes = []; cur = None
    for ln in text.splitlines():
        s = ln.strip()
        if not s: continue
        m = SLUG.match(s)
        if m: cur = dict(scene_id="sc-" + hashlib.sha1((m.group(2) + m.group(3)).lower().encode()).hexdigest()[:6], slug=s, place=m.group(2), time=m.group(3), action=[], dialogue=[]); scenes.append(cur)
        elif cur is None: continue
        elif re.match(r"^[A-ZА-ЯЁ][A-ZА-ЯЁ ]{1,24}:", s): n, t = s.split(":", 1); cur["dialogue"].append((n.strip(), t.strip()))
        else: cur["action"].append(s)
    return scenes
def breakdown(scenes, wpm=130, action_s_per_line=3):
    """Длительность — оценка по правилу (реплики по словам/wpm + действие), не выдаётся за текстовую точность."""
    out = []
    for s in scenes:
        w = sum(len(t.split()) for _, t in s["dialogue"]); est = round(w / wpm * 60 + len(s["action"]) * action_s_per_line, 1)
        out.append(dict(scene_id=s["scene_id"], place=s["place"], cast=sorted({n for n, _ in s["dialogue"]}), est_seconds=est, estimate=True, rule="%dwpm+%ds/action" % (wpm, action_s_per_line)))
    return out
def rebuild_after_edit(old_scenes, new_text): n = parse_script(new_text); return dict(scenes=n, kept_ids=[s["scene_id"] for s in n if s["scene_id"] in {o["scene_id"] for o in old_scenes}], breakdown=breakdown(n))
# ---- N20-06: партитура ----
RANGES = dict(flute=(60, 96), bass=(28, 60), piano=(21, 108), voice=(48, 84))
def theme(motif_degrees=(0, 2, 4, 2), root=60, bar_beats=4, bars=4, instrument="piano", scale=(0, 2, 4, 5, 7, 9, 11)):
    notes = []; t = 0.0; i = 0
    while t < bar_beats * bars:
        d = 1.0 if (t + 1.0) <= bar_beats * bars else bar_beats * bars - t
        deg = motif_degrees[i % len(motif_degrees)]; p = root + scale[deg % 7] + 12 * (deg // 7)
        notes.append(dict(pitch=p, start=t, dur=d, instr=instrument)); t += d; i += 1
    notes[-1]["pitch"] = root                                                     # завершённость: возврат к тонике
    return notes
def check_score(notes, bar_beats=4, bars=None):
    errs = []
    for n in notes:
        lo, hi = RANGES.get(n["instr"], (0, 127))
        if not lo <= n["pitch"] <= hi: errs.append("вне диапазона %s: %d" % (n["instr"], n["pitch"]))
    end = max(n["start"] + n["dur"] for n in notes)
    if abs(end / bar_beats - round(end / bar_beats)) > 1e-6: errs.append("длина не кратна такту")
    if bars and round(end / bar_beats) != bars: errs.append("тактов %s != %s" % (round(end / bar_beats), bars))
    return dict(ok=not errs, errors=errs, ends_on=notes[-1]["pitch"])
def variation(notes, shift=2): return [dict(n, pitch=n["pitch"] + shift) for n in notes]
def midi_bytes(notes, tpq=480):
    ev = []
    for n in notes: ev += [(int(n["start"] * tpq), 1, n["pitch"]), (int((n["start"] + n["dur"]) * tpq), 0, n["pitch"])]
    ev.sort(); tr = b""; last = 0
    def vlq(v):
        b = [v & 0x7F]; v >>= 7
        while v: b.append(0x80 | (v & 0x7F)); v >>= 7
        return bytes(reversed(b))
    for t, on, p in ev: tr += vlq(t - last) + bytes([0x90 if on else 0x80, p, 80 if on else 0]); last = t
    tr += b"\x00\xff\x2f\x00"; return b"MThd" + struct.pack(">IHHH", 6, 0, 1, tpq) + b"MTrk" + struct.pack(">I", len(tr)) + tr
def parse_midi_notes(b):
    assert b[:4] == b"MThd"; i = b.index(b"MTrk") + 8; n = 0
    while i < len(b) - 3:
        while b[i] & 0x80: i += 1
        i += 1
        if b[i] == 0xFF: break
        n += b[i] == 0x90; i += 3
    return n
# ---- N20-07: звуковая сцена ----
def tone(freq, sec, sr=16000, amp=.3, fade=.01):
    n = int(sec * sr); f = int(fade * sr); out = []
    for i in range(n):
        g = min(1, i / f if f else 1, (n - i) / f if f else 1); out.append(amp * g * math.sin(2 * math.pi * freq * i / sr))
    return out
def mix_scene(events, sr=16000, target_peak=.8):
    """events: [{t, freq, dur, gain, pan(-1..1)}] -> (stereo pcm16 bytes, provenance, peak). Нормализация по измеренному пику; происхождение каждого семпла хранится."""
    total = int(max(e["t"] + e["dur"] for e in events) * sr) + 1; L = [0.0] * total; R = [0.0] * total; prov = []
    for k, e in enumerate(events):
        s = tone(e["freq"], e["dur"], sr, e.get("gain", 1)); a = int(e["t"] * sr); pl = (1 - e.get("pan", 0)) / 2; pr = (1 + e.get("pan", 0)) / 2
        for i, x in enumerate(s): L[a + i] += x * pl; R[a + i] += x * pr
        prov.append(dict(event=k, source="parametric_sine", freq=e["freq"], t=e["t"], license="own/synthetic"))
    pk = max(max(map(abs, L)), max(map(abs, R)), 1e-9); g = target_peak / pk
    pcm = array.array("h"); 
    for l, r in zip(L, R): pcm.append(int(l * g * 32767)); pcm.append(int(r * g * 32767))
    return pcm.tobytes(), prov, round(pk * g, 3)
def wav_stereo(pcm, sr=16000):
    b = io.BytesIO()
    with wave.open(b, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm)
    return b.getvalue()
# ---- D19: Radio ----
class Radio:
    """Ограниченный буфер, crossfade, история seed, ручной mood, ducking при TTS, hard off с освобождением ресурсов. Нейромузыка — отдельный backend позже (HOLD)."""
    def __init__(s, max_buf=8): s.buf = []; s.max = max_buf; s.seeds = []; s.mood = "auto"; s.on = True; s.duck = False; s.res = dict(gpu=False, handles=1)
    def push(s, stem):
        if not s.on: return False
        if len(s.buf) >= s.max: s.buf.pop(0)
        s.buf.append(stem); s.seeds.append(stem.get("seed")); return True
    def set_mood(s, m): s.mood = m
    def tts_on(s, v): s.duck = v
    def gain(s): return .25 if s.duck else 1.0
    def hard_off(s): s.on = False; s.buf.clear(); s.res = dict(gpu=False, handles=0); return s.res
def crossfade(a, b, n):
    n = min(n, len(a), len(b)); return a[:-n] + [x * (1 - i / n) + y * (i / n) for i, (x, y) in enumerate(zip(a[-n:], b[:n]))] + b[n:] if n else a + b
def neuro_music_backend(): return hold("HOLD:neuro-backend — нейромузыка подключается отдельным backend позже (канон UC D19)")
