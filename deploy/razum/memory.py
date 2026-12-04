# -*- coding: utf-8 -*-
"""#15 ПАМЯТЬ M0-M7 + СОН. SQLite (state/razum_memory.db), stdlib.
ДОПУЩЕНИЕ (канон М-уровней на Диске не сверялся — сверить и поправить имена при расхождении):
 M0 сенсорный буфер (сырые реплики/события, живёт минуты-часы)   M1 рабочая (текущая сессия/задача)
 M2 эпизодическая (что произошло, когда)                          M3 семантическая (факты, предпочтения)
 M4 процедурная (рабочие приёмы/шаблоны)                          M5 ядро Создателя ("Я", ключевые моменты; не затухает)
 M6 проверенные claims (с источником/уверенностью)                M7 архив-дистиллят (датасет для адаптера; обучение под гейтом TRAIN_OK)
СОН: M0->M1/M2 (сжатие), M2->M3 (повторяющиеся -> факты), затухание, дедуп, выгрузка M7 в jsonl. Обучение НЕ запускается."""
import sqlite3, time, json, os, re, math
from common import STATE, trace

LEVELS = {0: "sensory", 1: "working", 2: "episodic", 3: "semantic", 4: "procedural", 5: "core", 6: "claims", 7: "archive"}
TTL = {0: 6 * 3600, 1: 3 * 86400, 2: 90 * 86400, 3: None, 4: None, 5: None, 6: None, 7: None}
DB = STATE + "/razum_memory.db"

class Memory:
    def __init__(self, path=None):
        self.path = path or DB
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self.c = sqlite3.connect(self.path, check_same_thread=False)
        # ts = ВРЕМЯ СОБЫТИЯ (когда произошло; не меняется перезаписью). Разделены три времени и происхождение/подтверждение:
        self.c.execute("""CREATE TABLE IF NOT EXISTS m(id INTEGER PRIMARY KEY, lvl INT, ts REAL, text TEXT,
            tags TEXT, w REAL DEFAULT 1, src TEXT, hits INT DEFAULT 0)""")
        for col, ddl in (("ts_learned", "ts_learned REAL"),   # когда знание получено (не меняется)
                         ("ts_access", "ts_access REAL"),     # последнее обращение (меняется при recall/перезаписи)
                         ("confirmed", "confirmed INT DEFAULT 0"),  # подтверждение/происхождение (владелец/источник), НЕ частота
                         ("origin", "origin TEXT DEFAULT ''")):
            try: self.c.execute("ALTER TABLE m ADD COLUMN " + ddl)
            except Exception: pass                              # колонка уже есть
        # бэкофилл для существующих строк: три времени из старого ts
        self.c.execute("UPDATE m SET ts_learned=ts WHERE ts_learned IS NULL")
        self.c.execute("UPDATE m SET ts_access=ts WHERE ts_access IS NULL")
        self.c.execute("UPDATE m SET confirmed=1 WHERE confirmed IS NULL OR confirmed=0 AND tags='correction'")  # прежние поправки — подтверждённые
        self.c.execute("CREATE INDEX IF NOT EXISTS ix ON m(lvl,ts)")
        self.c.commit()

    def add(self, lvl, text, tags="", w=1.0, src="", confirmed=0, origin="", event_ts=None):
        """event_ts — время СОБЫТИЯ (по умолч. сейчас); confirmed/origin — ПРОИСХОЖДЕНИЕ/ПОДТВЕРЖДЕНИЕ (отдельно от частоты).
        Перезапись той же записи НЕ меняет время события (ts) и время получения (ts_learned): обновляются только
        частота (hits), важность (w) и время последнего обращения (ts_access)."""
        assert 0 <= lvl <= 7
        text = text.strip()
        if not text: return None
        now = time.time()
        r = self.c.execute("SELECT id FROM m WHERE lvl=? AND text=?", (lvl, text)).fetchone()
        if r:
            # частота/важность растут; время события и получения неприкосновенны; подтверждение можно только повысить
            self.c.execute("UPDATE m SET hits=hits+1, w=w+0.2, ts_access=?, confirmed=MAX(confirmed,?) WHERE id=?", (now, int(confirmed), r[0]))
            self.c.commit(); return r[0]
        ev = event_ts if event_ts is not None else now
        cur = self.c.execute("INSERT INTO m(lvl,ts,text,tags,w,src,confirmed,origin,ts_learned,ts_access) VALUES(?,?,?,?,?,?,?,?,?,?)",
                             (lvl, ev, text, tags, w, src, int(confirmed), origin or src, now, now))
        self.c.commit(); return cur.lastrowid

    @staticmethod
    def _tok(s): return set(re.findall(r"\w{3,}", s.lower()))

    def recall(self, q, k=6, levels=(1, 2, 3, 4, 5, 6)):
        """Поиск по перекрытию слов × вес × свежесть (эмбеддинги bge-m3 подключаются поверх — HOLD до сервиса)."""
        qt = self._tok(q); now = time.time(); out = []
        for id_, lvl, ts, text, w, hits in self.c.execute(
                f"SELECT id,lvl,ts,text,w,hits FROM m WHERE lvl IN ({','.join('?'*len(levels))})", levels):
            ov = len(qt & self._tok(text)) / max(1, len(qt))
            if not ov: continue
            rec = math.exp(-(now - ts) / (30 * 86400)) if lvl < 5 else 1.0
            out.append((ov * w * (0.5 + rec) * (1 + 0.1 * hits), id_, lvl, text))
        out.sort(reverse=True)
        now2 = time.time()
        for _, id_, *_ in out[:k]:   # обращение: растёт частота и ВРЕМЯ ПОСЛЕДНЕГО ОБРАЩЕНИЯ, но НЕ время события
            self.c.execute("UPDATE m SET hits=hits+1, ts_access=? WHERE id=?", (now2, id_))
        self.c.commit()
        return [{"id": i, "lvl": l, "text": t} for _, i, l, t in out[:k]]

    def add_correction(self, text, src="owner"):
        """Подтверждённая поправка владельца: высокий приоритет (lvl3, tag=correction, w=10, confirmed=1), не затухает.
        Меняет следующий ответ сразу — context()/corrections_for отдают поправки первыми."""
        return self.add(3, text, tags="correction", w=10.0, src=src, confirmed=1, origin=src)

    @staticmethod
    def _stem(s): return {w[:5] for w in re.findall(r"\w{4,}", s.lower())}

    def corrections_for(self, q, k=4):
        """Поправки, пересекающиеся с запросом по основам слов (обложка/обложку), свежие первыми."""
        qs = self._stem(q); out = []
        for id_, ts, text in self.c.execute("SELECT id,ts,text FROM m WHERE tags='correction' ORDER BY ts DESC"):
            if qs & self._stem(text): out.append({"id": id_, "lvl": 3, "text": text})
        return out[:k]

    def context(self, q, k=6):
        core = [r[0] for r in self.c.execute("SELECT text FROM m WHERE lvl=5 ORDER BY w DESC LIMIT 5")]
        cor = self.corrections_for(q); rec = self.recall(q, k)
        ids = {c["id"] for c in cor}
        return {"core": core, "recall": cor + [r for r in rec if r["id"] not in ids][:k], "corrections": cor}

    # --- сон -------------------------------------------------------------
    def _archive_originals(self, rows):
        """Сохранить исходные эпизоды в восстанавливаемый журнал ДО удаления/сжатия (append-only jsonl). -> число записанных."""
        if not rows: return 0
        try:
            os.makedirs(STATE + "/distill", exist_ok=True)
            with open(STATE + "/distill/memory_originals.jsonl", "a", encoding="utf-8") as f:
                for r in rows:
                    r = dict(r); r["archived_ts"] = time.time()
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            return len(rows)
        except Exception: return 0   # архив — страховка; её сбой не должен срывать сон

    def sleep(self, summarize=None, export=True):
        """summarize(list[str])->str (опц., LLM). Без него — конкатенация. Возвращает отчёт."""
        now = time.time(); rep = {"expired": 0, "promoted": 0, "facts": 0, "dedup": 0, "exported": 0, "archived": 0}
        # 1) M0 старше TTL -> эпизод (если важное w>=1.5) иначе забыть; время СОБЫТИЯ эпизода сохраняется (event_ts=ts)
        for id_, ts0, text, w in self.c.execute("SELECT id,ts,text,w FROM m WHERE lvl=0 AND ts<?", (now - TTL[0],)).fetchall():
            if w >= 1.5: self.add(2, text, w=w, src="sleep:M0", event_ts=ts0); rep["promoted"] += 1
            self.c.execute("DELETE FROM m WHERE id=?", (id_,)); rep["expired"] += 1
        # 2) M1 старше TTL -> одна сводка эпизода. ВАЖНО: summary — восстанавливаемая производная; оригиналы НЕ теряем:
        #    архивируем в memory_originals.jsonl ДО удаления (в т.ч. при fallback-конкатенации без LLM).
        old = self.c.execute("SELECT id,ts,text,tags,w,src FROM m WHERE lvl=1 AND ts<?", (now - TTL[1],)).fetchall()
        if old:
            txt = [t for _, _, t, _, _, _ in old]
            rep["archived"] += self._archive_originals([{"lvl": 1, "ts": ts1, "text": t, "tags": tg, "w": wv, "src": sv} for _, ts1, t, tg, wv, sv in old])
            s = (summarize(txt) if summarize else None) or " | ".join(t[:160] for t in txt)[:1500]
            # время события сводки — самый ранний эпизод сессии (не «сейчас»)
            self.add(2, "[сессия] " + s, src="sleep:M1", origin="derived:summary", event_ts=min(ts1 for _, ts1, *_ in old)); rep["promoted"] += 1
            self.c.executemany("DELETE FROM m WHERE id=?", [(i,) for i, *_ in old])
        # 3) M2 -> M3 факт ТОЛЬКО по ПОДТВЕРЖДЕНИЮ/происхождению (confirmed=1), НЕ по частоте обращения.
        #    Часто вспоминаемый, но неподтверждённый эпизод остаётся эпизодом (растёт лишь важность w) — он не «факт».
        for id_, ts2, text, w in self.c.execute("SELECT id,ts,text,w FROM m WHERE lvl=2 AND confirmed=1").fetchall():
            self.add(3, text, w=w, src="sleep:M2", confirmed=1, origin="confirmed", event_ts=ts2); rep["facts"] += 1
        boosted = self.c.execute("UPDATE m SET w=w+0.3 WHERE lvl=2 AND hits>=3 AND confirmed=0 AND w<5").rowcount
        rep["salient"] = boosted   # частота -> выше заметность в recall, НО не статус факта
        # 4) затухание M2 по TTL (но не поднятых и НЕ подтверждённых); оригиналы архивируем до удаления
        dec = self.c.execute("SELECT id,ts,text,tags,w,src FROM m WHERE lvl=2 AND ts<? AND hits<3 AND w<2 AND confirmed=0", (now - TTL[2],)).fetchall()
        if dec:
            rep["archived"] += self._archive_originals([{"lvl": 2, "ts": t2, "text": tx, "tags": tg, "w": wv, "src": sv} for _, t2, tx, tg, wv, sv in dec])
            self.c.executemany("DELETE FROM m WHERE id=?", [(i,) for i, *_ in dec]); rep["expired"] += len(dec)
        # 5) дедуп (одинаковый lvl+text)
        rep["dedup"] = self.c.execute("DELETE FROM m WHERE id NOT IN (SELECT MIN(id) FROM m GROUP BY lvl,text)").rowcount
        self.c.commit()
        # 6) M7: выгрузка пар для будущей дистилляции (только файл; обучения нет)
        if export:
            os.makedirs(STATE + "/distill", exist_ok=True)
            fn = STATE + "/distill/memory_m7.jsonl"
            seen = set()
            try: seen = {l.rstrip("\n") for l in open(fn, encoding="utf-8")}
            except Exception: pass
            with open(fn, "a", encoding="utf-8") as f:
                for id_, lvl, text in self.c.execute("SELECT id,lvl,text FROM m WHERE lvl IN (3,5,6)").fetchall():
                    line = json.dumps({"lvl": lvl, "text": text}, ensure_ascii=False)
                    if line in seen: continue   # не дублируем прошлые выгрузки
                    f.write(line + "\n"); rep["exported"] += 1
            try:
                import selfimprove; selfimprove.manifest_all()   # MANIFEST(sha) для distill/ и train_corpus/
            except Exception: pass
            self.add(7, f"sleep {time.strftime('%F %T')} exported={rep['exported']}", src="sleep")
        trace("sleep", rep)
        return rep
