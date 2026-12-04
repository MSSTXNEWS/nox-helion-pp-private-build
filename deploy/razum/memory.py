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
        self.c.execute("""CREATE TABLE IF NOT EXISTS m(id INTEGER PRIMARY KEY, lvl INT, ts REAL, text TEXT,
            tags TEXT, w REAL DEFAULT 1, src TEXT, hits INT DEFAULT 0)""")
        self.c.execute("CREATE INDEX IF NOT EXISTS ix ON m(lvl,ts)")
        self.c.commit()

    def add(self, lvl, text, tags="", w=1.0, src=""):
        assert 0 <= lvl <= 7
        text = text.strip()
        if not text: return None
        r = self.c.execute("SELECT id FROM m WHERE lvl=? AND text=?", (lvl, text)).fetchone()
        if r:
            self.c.execute("UPDATE m SET hits=hits+1, w=w+0.2, ts=? WHERE id=?", (time.time(), r[0])); self.c.commit(); return r[0]
        cur = self.c.execute("INSERT INTO m(lvl,ts,text,tags,w,src) VALUES(?,?,?,?,?,?)", (lvl, time.time(), text, tags, w, src))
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
        for _, id_, *_ in out[:k]:
            self.c.execute("UPDATE m SET hits=hits+1 WHERE id=?", (id_,))
        self.c.commit()
        return [{"id": i, "lvl": l, "text": t} for _, i, l, t in out[:k]]

    def add_correction(self, text, src="owner"):
        """Подтверждённая поправка владельца: высокий приоритет (lvl3, tag=correction, w=10), не затухает."""
        return self.add(3, text, tags="correction", w=10.0, src=src)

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
    def sleep(self, summarize=None, export=True):
        """summarize(list[str])->str (опц., LLM). Без него — конкатенация. Возвращает отчёт."""
        now = time.time(); rep = {"expired": 0, "promoted": 0, "facts": 0, "dedup": 0, "exported": 0}
        # 1) M0 старше TTL -> эпизод (если важное w>=1.5) иначе забыть
        for id_, text, w in self.c.execute("SELECT id,text,w FROM m WHERE lvl=0 AND ts<?", (now - TTL[0],)).fetchall():
            if w >= 1.5: self.add(2, text, w=w, src="sleep:M0"); rep["promoted"] += 1
            self.c.execute("DELETE FROM m WHERE id=?", (id_,)); rep["expired"] += 1
        # 2) M1 старше TTL -> одна сводка эпизода
        old = self.c.execute("SELECT id,text FROM m WHERE lvl=1 AND ts<?", (now - TTL[1],)).fetchall()
        if old:
            txt = [t for _, t in old]
            s = (summarize(txt) if summarize else None) or " | ".join(t[:160] for t in txt)[:1500]
            self.add(2, "[сессия] " + s, src="sleep:M1"); rep["promoted"] += 1
            self.c.executemany("DELETE FROM m WHERE id=?", [(i,) for i, _ in old])
        # 3) M2 повторяющееся (hits>=3) -> M3 факт
        for id_, text, w in self.c.execute("SELECT id,text,w FROM m WHERE lvl=2 AND hits>=3").fetchall():
            self.add(3, text, w=w, src="sleep:M2"); rep["facts"] += 1
        # 4) затухание M2 по TTL (но не поднятых)
        rep["expired"] += self.c.execute("DELETE FROM m WHERE lvl=2 AND ts<? AND hits<3 AND w<2", (now - TTL[2],)).rowcount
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
