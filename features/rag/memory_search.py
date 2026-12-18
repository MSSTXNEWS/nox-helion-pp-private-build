"""RAG-модуль поиска памяти: bm25s (лексика) + sqlite-vec (вектора, fastembed/model2vec) + RRF + flashrank (переранжирование).
Всё готовое; тонкий слой. Модель эмбеддингов берётся из config.json (путь к локальной модели) — без загрузки из сети по умолчанию."""
import json, os, sqlite3, struct, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "config.json"))) if os.path.exists(os.path.join(HERE, "config.json")) else {}

def _emb(texts):
    kind = CFG.get("embedder", "http")
    if kind == "http":   # готовый сервис nox_bge_m3_embed (supervisor), POST /embed {"texts":[..]} -> {"vectors":[[..]],"dim":N,"model":"bge-m3"}
        import urllib.request
        rq = urllib.request.Request(CFG.get("embed_url", "http://127.0.0.1:8082/embed"), data=json.dumps({"texts": texts}).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(rq, timeout=60) as r: return json.loads(r.read())["vectors"]
    if kind == "fastembed":
        from fastembed import TextEmbedding
        m = TextEmbedding(model_name=CFG["fastembed_model"], cache_dir=CFG.get("cache_dir"), local_files_only=True)
        return [list(map(float, v)) for v in m.embed(texts)]
    from model2vec import StaticModel
    m = StaticModel.from_pretrained(CFG["model2vec_path"])
    return [list(map(float, v)) for v in m.encode(texts)]

def _pack(v): return struct.pack("%df" % len(v), *v)

class MemoryIndex:
    def __init__(self, db_path):
        import sqlite_vec
        self.db = sqlite3.connect(db_path); self.db.enable_load_extension(True); sqlite_vec.load(self.db); self.db.enable_load_extension(False)
        self.db.execute("CREATE TABLE IF NOT EXISTS docs(id INTEGER PRIMARY KEY, key TEXT UNIQUE, text TEXT, meta TEXT)")
        self.dim = None
    def add(self, items):
        """items: [(text, meta_dict)] — идемпотентно по sha1(text)."""
        texts = [t for t, _ in items]; vecs = _emb(texts)
        if self.dim is None:
            self.dim = len(vecs[0]); self.db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS vec USING vec0(embedding float[%d])" % self.dim)
        for (t, m), v in zip(items, vecs):
            k = hashlib.sha1(t.encode()).hexdigest()
            cur = self.db.execute("INSERT OR IGNORE INTO docs(key,text,meta) VALUES(?,?,?)", (k, t, json.dumps(m, ensure_ascii=False)))
            if cur.rowcount: self.db.execute("INSERT INTO vec(rowid,embedding) VALUES(?,?)", (cur.lastrowid, _pack(v)))
        self.db.commit()
    def search(self, q, k=8, rerank=True):
        import bm25s
        rows = self.db.execute("SELECT id,text,meta FROM docs ORDER BY id").fetchall()
        if not rows: return []
        corpus = [r[1] for r in rows]
        bm = bm25s.BM25(); bm.index(bm25s.tokenize(corpus, show_progress=False), show_progress=False)
        res, sc = bm.retrieve(bm25s.tokenize([q], show_progress=False), k=min(k * 3, len(corpus)), show_progress=False)
        lex = [int(i) for i in res[0]]
        qv = _pack(_emb([q])[0])
        vec = [r[0] - 1 for r in self.db.execute("SELECT rowid FROM vec WHERE embedding MATCH ? AND k=? ORDER BY distance", (qv, k * 3)).fetchall()]
        score = {}
        for lst in (lex, vec):
            for rank, i in enumerate(lst): score[i] = score.get(i, 0) + 1.0 / (60 + rank)   # RRF
        top = sorted(score, key=score.get, reverse=True)[:k * 2]
        cands = [{"id": rows[i][0], "text": rows[i][1], "meta": json.loads(rows[i][2] or "{}"), "rrf": score[i]} for i in top if i < len(rows)]
        if rerank and cands:
            from flashrank import Ranker, RerankRequest
            rk = Ranker(model_name=CFG.get("flashrank_model", "ms-marco-MiniLM-L-12-v2"), cache_dir=CFG.get("cache_dir"))
            out = rk.rerank(RerankRequest(query=q, passages=[{"id": c["id"], "text": c["text"], "meta": c["meta"]} for c in cands]))
            return [{"id": o["id"], "text": o["text"], "meta": o["meta"], "score": float(o["score"])} for o in out[:k]]
        return cands[:k]
