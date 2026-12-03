# -*- coding: utf-8 -*-
"""Кино/медиа/фото-логика (канон): F22/I48 медиатека+продолжить, F26 мультиэкран (отправлено != подтверждено), F27/J10 исторический каталог под паузой,
F37 навигация, F40 витрина навыков, I84 интерактивные истории, I45 единый медиапроцесс (ориентация/тон), C10G-1697JT1 фотостудия-хранилище,
C10G-76PT0J наблюдение по области/моменту, C10G-2LEDB5 двойное автономное редактирование + отзыв, C10G-RI475X допуск модулей.
Только stdlib; живые плеер/ComfyUI/ffmpeg = HOLD. Три запрета: common.ban до любой генерации."""
import hashlib, json, math, os, struct, wave, io
from common import ban, hold
# ---- I48/F22: медиатека, устойчивый ID, дорожка, субтитры (датированные редакции), точка просмотра ----
class MediaLibrary:
    def __init__(s): s.m = {}
    def add(s, content_hash, title, tracks=("audio-ru",), subs=None):
        mid = "m-" + content_hash[:10]                                   # ID от содержимого: переименование не меняет
        e = s.m.setdefault(mid, dict(title=title, tracks=list(tracks), subs=[], pos=0.0, track=tracks[0]))
        e["title"] = title
        if subs: e["subs"].append(subs)
        return mid
    def add_subs(s, mid, date, cues): s.m[mid]["subs"].append(dict(date=date, cues=cues))
    def set_pos(s, mid, pos, track=None): s.m[mid]["pos"] = pos; s.m[mid]["track"] = track or s.m[mid]["track"]
    def resume(s, mid):
        e = s.m[mid]; subs = max(e["subs"], key=lambda x: x["date"]) if e["subs"] else None
        return dict(pos=e["pos"], track=e["track"], subs_date=subs and subs["date"], cue=next((c["text"] for c in (subs or {}).get("cues", []) if c["start"] <= e["pos"] < c["end"]), None))
    @staticmethod
    def diff_subs(old, new):
        o = {c["start"]: c["text"] for c in old}; n = {c["start"]: c["text"] for c in new}
        return dict(changed=sorted(k for k in o if k in n and o[k] != n[k]), added=sorted(set(n) - set(o)), removed=sorted(set(o) - set(n)), unchanged=sorted(k for k in o if n.get(k) == o[k]))
# ---- F26: мультиэкран — отправка и подтверждение раздельно ----
class Cast:
    def __init__(s): s.sent = 0.0; s.acks = []
    def send(s, upto): s.sent = max(s.sent, upto)
    def ack(s, frame_pos): s.acks.append(frame_pos)
    def resume_point(s): return dict(pos=max(s.acks) if s.acks else 0.0, sent=s.sent, rule="продолжать с последнего ПОДТВЕРЖДЁННОГО кадра, не отправленного")
# ---- F27/J10: исторический каталог пяти персон — читать можно, выпуск/продвижение на паузе ----
class HistoricCatalog:
    def __init__(s, paused=True): s.paused = paused; s.e = {}
    def add(s, eid, title): s.e[eid] = dict(title=title, status="historical")
    def read(s, eid): return s.e[eid]
    def release(s, eid): return hold("пауза: выпуск и продвижение приостановлены (исторический каталог)") if s.paused else dict(status="OK")
    def promote(s, eid): return s.release(eid)
# ---- F40: витрина реальных навыков — опциональна, только подтверждённые ----
def skills_showcase(skills, enabled=False):
    if not enabled: return dict(shown=[], enabled=False)
    return dict(enabled=True, shown=[k for k, v in skills.items() if v.get("verified")], hidden=[k for k, v in skills.items() if not v.get("verified")])
# ---- F37: кинонавигация — направленная работа (цель -> таймкоды), не украшение ----
def cine_nav(goal, transcript, limit=5):
    toks = [t for t in goal.lower().split() if len(t) > 2]; hits = []
    if not toks: return dict(status="HOLD", reason="нет цели навигации")
    for c in transcript:
        sc = sum(t in c["text"].lower() for t in toks)
        if sc: hits.append(dict(start=c["start"], end=c["end"], text=c["text"], score=sc))
    return dict(status="OK", goal=goal, targets=sorted(hits, key=lambda h: (-h["score"], h["start"]))[:limit])
# ---- I84: интерактивная история ----
class Story:
    def __init__(s, version, scenes): s.v = version; s.sc = scenes; s.cur = next(iter(scenes)); s.path = [s.cur]
    def choose(s, label):
        ch = s.sc[s.cur].get("choices", {})
        if label not in ch: return dict(ok=False, why="нет такой развилки", options=list(ch))
        s.cur = ch[label]; s.path.append(s.cur); return dict(ok=True, scene=s.cur, subtitle=s.sc[s.cur].get("sub"))
    def save(s): return dict(version=s.v, cur=s.cur, path=list(s.path))
    @classmethod
    def load(c, snap, version, scenes):
        st = c(version, scenes)
        if snap["cur"] not in scenes: st.stale = dict(lost=snap["cur"]); return st                 # сцена исчезла из новой версии сценария
        st.cur, st.path = snap["cur"], list(snap["path"]); st.stale = None if snap["version"] == version else dict(from_version=snap["version"]); return st
# ---- I45: единый медиапроцесс ----
def apply_orientation(grid, orient):
    """EXIF: 1 — как есть, 6 — повернуть на 90° по часовой, 3 — 180°, 8 — 90° против."""
    if orient in (None, 1): return [r[:] for r in grid]
    if orient == 3: return [r[::-1] for r in grid[::-1]]
    if orient == 6: return [list(r) for r in zip(*grid[::-1])]
    if orient == 8: return [list(r) for r in zip(*grid)][::-1]
    raise ValueError("ориентация %s" % orient)
def find_marker(grid, v=9):
    for y, r in enumerate(grid):
        for x, p in enumerate(r):
            if p == v: return (x, y)
def goertzel(pcm, sr, f):
    k = 2 * math.cos(2 * math.pi * f / sr); a = b = 0.0
    for x in pcm: a, b = x + k * a - b, a
    return (a * a + b * b - k * a * b) / max(len(pcm), 1) ** 2
def make_wav(freq, sec, sr=16000, amp=.4):
    pcm = [int(32767 * amp * math.sin(2 * math.pi * freq * i / sr)) for i in range(int(sec * sr))]; bio = io.BytesIO()
    with wave.open(bio, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(struct.pack("<%dh" % len(pcm), *pcm))
    return bio.getvalue()
def read_wav(b):
    with wave.open(io.BytesIO(b)) as w: n = w.getnframes(); sr = w.getframerate(); return list(struct.unpack("<%dh" % n, w.readframes(n))), sr
def media_roundtrip(photo_grid, orient, wav_bytes, expect_hz=440, expect_s=2.0):
    """Общий путь импорта->экспорт->повторное открытие для фото и видео-звука; параметры времени и цвета раздельны."""
    ph = apply_orientation(photo_grid, orient); pcm, sr = read_wav(wav_bytes); dur = len(pcm) / sr
    e_on = goertzel(pcm, sr, expect_hz); e_off = goertzel(pcm, sr, expect_hz * 1.7)
    return dict(photo=dict(marker=find_marker(ph), size=(len(ph[0]), len(ph))), audio=dict(dur=round(dur, 3), tone_ok=e_on > 20 * max(e_off, 1e-12) and e_on > 1e-4, dur_ok=abs(dur - expect_s) < .05), color_params=dict(space="sRGB"), time_params=dict(fps=None, sr=sr))
# ---- C10G-1697JT1: фотостудия-хранилище ----
class PhotoStudio:
    def __init__(s, original_grid): s.orig = [r[:] for r in original_grid]; s.sha = hashlib.sha256(json.dumps(original_grid).encode()).hexdigest()[:12]; s.versions = []; s.region = None
    def select(s, x, y, w, h): s.region = (x, y, w, h)
    def variant(s, pos, neg, grid, export=None):
        g = ban(pos)
        if g: return g                                                      # три запрета до генерации/сохранения
        v = dict(v=len(s.versions) + 1, src=s.sha, region=s.region, pos=pos, neg=neg, export=export or dict(fmt="png"), grid=[r[:] for r in grid]); s.versions.append(v); return dict(status="OK", v=v["v"])
    def neighbors_untouched(s, v):
        g = s.versions[v - 1]["grid"]; x0, y0, w, h = s.versions[v - 1]["region"] or (0, 0, 0, 0)
        bad = [(x, y) for y, r in enumerate(s.orig) for x, p in enumerate(r) if not (x0 <= x < x0 + w and y0 <= y < y0 + h) and g[y][x] != p]
        return dict(ok=not bad, changed_outside=bad[:5], count=len(bad))
    def save_ok(s, fail=False):
        if fail: return dict(ok=False, kept=len(s.versions), why="сбой сохранения: предыдущая версия сохранена")
        return dict(ok=True, kept=len(s.versions))
# ---- C10G-76PT0J: наблюдение по области/моменту ----
def observation(file_id, rev, region=None, moment=None, frames_pts=None):
    if (region is None) == (moment is None) and not (region and moment): raise ValueError("нужна область или момент")
    o = dict(file_id=file_id, rev=rev, region=region, moment=moment)
    if moment is not None and frames_pts:
        near = [p for p in frames_pts if abs(p - moment) < 1e-3]; o["boundary"] = bool(near); o["frames"] = [max([p for p in frames_pts if p <= moment], default=None), min([p for p in frames_pts if p >= moment], default=None)]
    return o
def zoom(region, factor): x, y, w, h = region; cx, cy = x + w / 2, y + h / 2; nw, nh = w / factor, h / factor; return (cx - nw / 2, cy - nh / 2, nw, nh)
def measure(px, scale_mm_per_px=None):
    if not scale_mm_per_px: return hold("метрическое измерение требует масштаба", pixels=px)
    return dict(status="OK", mm=round(px * scale_mm_per_px, 3))
def same_start_different_branch(a, b):
    """Две записи с общим началом: различаются по интервалу после развилки, якорь включает файл+интервал."""
    return a["file_id"] != b["file_id"] or a.get("interval") != b.get("interval")
# ---- C10G-2LEDB5: двойное автономное редактирование и отзыв перед внешней записью ----
def merge_edits(base, e1, e2):
    """Поле-ключ -> (lamport, значение); сход в обоих порядках; разные значения одного поля с равным lamport = конфликт."""
    def ap(d, e):
        d = dict(d); conf = []
        for k, (t, v) in e.items():
            if k in d and d[k][0] == t and d[k][1] != v: conf.append(k)
            if k not in d or t > d[k][0] or (t == d[k][0] and str(v) > str(d[k][1])): d[k] = (t, v)
        return d, conf
    d1, c1 = ap(base, e1); d2, c2 = ap(d1, e2)
    return d2, sorted(set(c1) | set(c2))
class ExternalWrite:
    """Отзыв разрешения до внешней записи: сверяются разрешение на момент действия, очередь, фактический файл."""
    def __init__(s): s.journal = []
    def attempt(s, op_id, perm_now, queue_state, file_exists_after_write=None):
        if not perm_now: r = dict(op=op_id, written=False, why="разрешение отозвано до записи")
        elif queue_state in ("cancelled", "revoked"): r = dict(op=op_id, written=False, why="поручение отменено в очереди")
        else: r = dict(op=op_id, written=bool(file_exists_after_write), why=None if file_exists_after_write else "файл не появился: успех не засчитан")
        s.journal.append(r); return r
# ---- C10G-RI475X: допуск модуля ----
def admit_module(m):
    miss = [k for k in ("entry", "state_change", "result", "rollback") if not m.get(k)]
    pol = m.get("experimental")
    if pol and not (pol.get("scope") and pol.get("owner_off")): miss.append("experimental.scope/owner_off")
    return dict(admitted=not miss, missing=miss)
