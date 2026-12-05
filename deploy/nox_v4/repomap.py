# -*- coding: utf-8 -*-
"""SRV-CASCADE-004-V4-02: карта репозитория и дельты контекста вместо files[:4] + read(12000). stdlib.

Пакет контекста = релевантные сигнатуры + call sites + интерфейсы + актуальный diff + ТОЛЬКО нужные полные файлы/участки, в бюджете токенов,
с явными признаками усечения. Полный нужный участок выдаётся по запросу (get_span) вместе с blob SHA.
Ключ индекса: repo/base/tree + версия парсера + embedding checkpoint. Ключ prompt cache дополнительно: модель, template, adapter, версия контракта;
новые поправки идут в свежем хвосте (fresh_tail), а не в закреплённый префикс. Редактирование файла меняет tree digest -> старые bundle/cache не отдаются.
Это встроенная лёгкая реализация (ast + regex), без второго постоянного агента. Измеренный выигрыш на K1 НЕ заявляется: метрики считает bundle.metrics,
повторный prefill считается подтверждённым только по telemetry бэкенда (record_telemetry).
"""
import ast, hashlib, math, os, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v4common as V

PARSER_VERSION = "repomap-2"
CONTRACT_VERSION = "ctx-bundle-2"
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".mypy_cache", "models", "state"}
TEXT_EXT = {".py", ".sh", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".c", ".h", ".cpp", ".json", ".md", ".yaml", ".yml", ".toml", ".sql", ".cmd"}
MAX_FILE_BYTES = 1_500_000
RX = {  # объявления для не-Python файлов
    ".js": r"^\s*(?:export\s+)?(?:async\s+)?(?:function\s*\*?\s*(\w+)\s*\(([^)]*)\)|class\s+(\w+)|(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\(([^)]*)\)\s*=>)",
    ".go": r"^\s*(?:func\s+(?:\([^)]*\)\s*)?(\w+)\s*\(([^)]*)\)|type\s+(\w+)\s+(?:struct|interface))",
    ".rs": r"^\s*(?:pub\s+)?(?:async\s+)?(?:fn\s+(\w+)\s*\(([^)]*)\)|struct\s+(\w+)|trait\s+(\w+)|impl\s+(\w+))",
    ".sh": r"^\s*(?:function\s+)?(\w+)\s*\(\)\s*\{?",
    ".java": r"^\s*(?:public|private|protected)?\s*(?:static\s+)?(?:class|interface)\s+(\w+)|^\s*(?:public|private|protected)\s+[\w<>\[\]]+\s+(\w+)\s*\(([^)]*)\)",
}
RX[".ts"] = RX[".tsx"] = RX[".jsx"] = RX[".js"]


def est_tokens(s):
    """Оценка (НЕ измерение): ~3.2 символа на токен для смешанного RU/код."""
    return int(math.ceil(len(s) / 3.2))


def git_blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _py_symbols(src):
    out = []
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return out
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if isinstance(n, ast.ClassDef):
                sig = "class %s(%s)" % (n.name, ", ".join(ast.unparse(b) for b in n.bases))
            else:
                try:
                    sig = "%sdef %s(%s)%s" % ("async " if isinstance(n, ast.AsyncFunctionDef) else "", n.name, ast.unparse(n.args), (" -> " + ast.unparse(n.returns)) if n.returns else "")
                except Exception:
                    sig = "def %s(...)" % n.name
            doc = (ast.get_docstring(n) or "").strip().split("\n")[0][:100]
            out.append(dict(name=n.name, kind="class" if isinstance(n, ast.ClassDef) else "def", sig=sig, line=n.lineno, end=getattr(n, "end_lineno", n.lineno), doc=doc))
    return sorted(out, key=lambda s: s["line"])


def _rx_symbols(src, ext):
    rx = re.compile(RX[ext]) if ext in RX else None
    out = []
    if not rx:
        return out
    for i, ln in enumerate(src.split("\n"), 1):
        m = rx.match(ln)
        if m:
            g = [x for x in m.groups() if x]
            if g:
                out.append(dict(name=g[0], kind="decl", sig=ln.strip()[:160], line=i, end=i, doc=""))
    return out


def _tracked(root):
    try:
        r = subprocess.run(["git", "-C", root, "ls-files", "-z"], capture_output=True, timeout=30)
        if r.returncode == 0 and r.stdout:
            return [p for p in r.stdout.decode("utf-8", "replace").split("\0") if p]
    except (OSError, subprocess.SubprocessError):
        pass
    out = []
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            out.append(os.path.relpath(os.path.join(dp, f), root))
    return out


class Index:
    def __init__(self, root, base="", embedding_checkpoint=None):
        self.root = os.path.realpath(root); self.base = base; self.embedding = embedding_checkpoint; self.files = {}; self.reparsed = 0

    def _read(self, rel):
        p = os.path.realpath(os.path.join(self.root, rel))
        if not p.startswith(self.root + os.sep) or not os.path.isfile(p) or os.path.getsize(p) > MAX_FILE_BYTES:
            return None
        with open(p, "rb") as fh:
            return fh.read()

    def _add(self, rel):
        ext = os.path.splitext(rel)[1].lower()
        if ext not in TEXT_EXT:
            return False
        data = self._read(rel)
        if data is None:
            self.files.pop(rel, None); return False
        sha = git_blob_sha(data)
        if rel in self.files and self.files[rel]["sha"] == sha:
            return False                                   # инкрементально: неизменённый файл не парсится
        src = data.decode("utf-8", "replace")
        syms = _py_symbols(src) if ext == ".py" else _rx_symbols(src, ext)
        self.files[rel] = dict(sha=sha, size=len(data), lines=src.count("\n") + 1, symbols=syms, ext=ext); self.reparsed += 1
        return True

    def build(self):
        for rel in _tracked(self.root):
            self._add(rel)
        return self

    def update(self, changed):
        """Обновить только изменённые файлы. -> список реально перепарсенных."""
        out = []
        for rel in changed:
            if not os.path.exists(os.path.join(self.root, rel)):
                if self.files.pop(rel, None) is not None:
                    out.append(rel)
            elif self._add(rel):
                out.append(rel)
        return out

    @property
    def tree_digest(self):
        return V.sha256_obj({k: v["sha"] for k, v in sorted(self.files.items())})

    @property
    def key(self):
        return V.sha256_obj(dict(root=os.path.basename(self.root), base=self.base, tree=self.tree_digest, parser=PARSER_VERSION, embedding=self.embedding))

    # ---- поиск ----
    def callsites_many(self, names, limit=8):
        """One bounded scan, with call sites drawn only from the indexed revision."""
        result = {name: [] for name in dict.fromkeys(names) if name}
        if not result or limit <= 0:
            return result
        rx = re.compile(r"\b(" + "|".join(re.escape(name) for name in result) + r")\s*\(")
        definition = re.compile(r"\s*(async\s+)?(def|class|function|func|fn)\b")
        pending = set(result)
        for rel, indexed in self.files.items():
            data = self._read(rel)
            if data is None or git_blob_sha(data) != indexed["sha"]:
                continue
            for i, ln in enumerate(data.decode("utf-8", "replace").split("\n"), 1):
                if definition.match(ln):
                    continue
                for name in dict.fromkeys(m.group(1) for m in rx.finditer(ln)):
                    if name in pending:
                        result[name].append(dict(path=rel, line=i, text=ln.strip()[:160]))
                        if len(result[name]) >= limit:
                            pending.remove(name)
                if not pending:
                    return result
        return result

    def callsites(self, name, limit=8):
        return self.callsites_many([name], limit).get(name, [])

    def get_span(self, rel, start=1, end=None):
        """Точный участок по запросу инструмента, с blob SHA файла и признаком усечения."""
        data = self._read(rel)
        if data is None:
            return dict(path=rel, error="файла нет/вне корня/слишком большой — не выдумываю")
        lines = data.decode("utf-8", "replace").split("\n"); end = min(end or len(lines), len(lines)); start = max(1, start)
        return dict(path=rel, blob_sha=git_blob_sha(data), start=start, end=end, total_lines=len(lines), text="\n".join(lines[start - 1:end]), truncated=(start > 1 or end < len(lines)))


_WORD = re.compile(r"[A-Za-zА-Яа-яЁё0-9]+")


def query_terms(text):
    terms = set()
    for w in _WORD.findall(text or ""):
        for part in re.sub(r"([a-z])([A-Z])", r"\1 \2", w).replace("_", " ").split():
            if len(part) >= 3:
                terms.add(part.lower())
    return terms


def _score_file(idx, rel, terms, hint):
    f = idx.files[rel]; sc = 0.0
    if rel in hint:
        sc += 5.0
    pl = rel.lower()
    sc += sum(1.0 for t in terms if t in pl)
    for s in f["symbols"]:
        nl = s["name"].lower(); pieces = set(query_terms(s["name"]))
        hit = len(terms & pieces) + (2 if nl in terms else 0)
        sc += 1.5 * hit
    return sc


class Bundle(dict):
    pass


def build_bundle(idx, query, *, budget_tokens=3000, hint_files=(), diff="", full_files_max=2, tail="", model="", template="", adapter="", t_start=None):
    """Пакет контекста в бюджете токенов. Порядок наполнения: hint/diff -> сигнатуры релевантных символов -> call sites -> полные файлы (только нужные, до бюджета).
    Всё усечённое помечено явно. fresh_tail (поправки владельца/новый хвост) НЕ входит в закреплённый префикс cache."""
    t0 = time.time(); terms = query_terms(query); hint = set(hint_files)
    ranked = sorted(((_score_file(idx, r, terms, hint), r) for r in idx.files), key=lambda x: (-x[0], x[1]))
    ranked = [(s, r) for s, r in ranked if s > 0]
    parts, used, truncated, bytes_read = [], 0, [], 0
    def add(title, text, force=False):
        nonlocal used
        cost = est_tokens(title + text)
        if used + cost > budget_tokens and not force:
            return False
        parts.append("## %s\n%s" % (title, text)); used += cost; return True
    if diff:
        d = diff if est_tokens(diff) <= budget_tokens // 4 else diff[: int(budget_tokens // 4 * 3.2)] + "\n[... diff усечён: полный diff по запросу инструмента ...]"
        add("актуальный diff", d, force=True)
        if d is not diff: truncated.append("diff")
    sig_lines, syms_used = [], []
    for sc, rel in ranked[:12]:
        for s in idx.files[rel]["symbols"]:
            pieces = set(query_terms(s["name"]))
            if (terms & pieces) or s["name"].lower() in terms or rel in hint:
                sig_lines.append("%s:%d-%d  %s%s" % (rel, s["line"], s["end"], s["sig"], ("  # " + s["doc"]) if s["doc"] else "")); syms_used.append((rel, s["name"]))
    sig_lines = sig_lines[:60]
    if sig_lines:
        if not add("сигнатуры и интерфейсы (blob SHA: по запросу get_span)", "\n".join(sig_lines)):
            truncated.append("signatures")
    cs = []
    names = [name for _, name in syms_used[:6]]
    by_name = idx.callsites_many(names, 3)
    for name in names:
        for c in by_name[name]:
            cs.append("%s:%d  %s" % (c["path"], c["line"], c["text"]))
    if cs and not add("call sites", "\n".join(cs[:24])):
        truncated.append("callsites")
    full = []
    for sc, rel in ranked:
        if len(full) >= full_files_max:
            break
        span = idx.get_span(rel)
        if "error" in span:
            continue
        if span["blob_sha"] != idx.files[rel]["sha"]:
            truncated.append("changed_after_index:" + rel)
            continue
        txt = span["text"]; room = budget_tokens - used
        if room < 200:
            truncated.append("full:" + rel); continue
        cap = int(room * 3.2)
        if len(txt) > cap:
            txt = txt[:cap] + "\n[... усечено: %d из %d символов; продолжение: get_span(%r, ...) blob %s ...]" % (cap, len(span["text"]), rel, span["blob_sha"][:10]); truncated.append("full:" + rel)
        if add("файл %s (blob %s)" % (rel, span["blob_sha"][:10]), txt):
            full.append(rel); bytes_read += len(txt.encode("utf-8"))
    text = "\n\n".join(parts)
    prefix_key = V.sha256_obj(dict(index=idx.key, model=model, template=template, adapter=adapter, contract=CONTRACT_VERSION, goal=V.sha256_text(query)))
    b = Bundle(text=text, files_full=full, signatures=len(sig_lines), callsites=len(cs), truncated=truncated, index_key=idx.key, prefix_key=prefix_key, fresh_tail=tail,
               metrics=dict(bytes_read=bytes_read, input_tokens_est=est_tokens(text) + est_tokens(tail), retrieval_ms=round((time.time() - (t_start or t0)) * 1000, 1), files_indexed=len(idx.files),
                            prefill_reuse="UNMEASURED (нужна telemetry бэкенда: record_telemetry)", budget_tokens=budget_tokens))
    return b


def record_telemetry(bundle, cached_tokens, prompt_tokens):
    """Prefix reuse подтверждается ТОЛЬКО telemetry бэкенда (cached_tokens из ответа/timings), не наличием опции."""
    bundle["metrics"]["prefill_reuse"] = dict(cached_tokens=cached_tokens, prompt_tokens=prompt_tokens, ratio=round(cached_tokens / prompt_tokens, 3) if prompt_tokens else None)
    return bundle


class Cache:
    """Кэш bundle по prefix_key. Любая правка файла/цели -> другой ключ; stale-ответ отменённой цели не возвращается."""
    def __init__(self):
        self.d = {}; self.hits = 0; self.misses = 0

    def get(self, key):
        if key in self.d:
            self.hits += 1; return self.d[key]
        self.misses += 1; return None

    def put(self, key, bundle):
        self.d[key] = bundle


def review_packet(spec, diff, tests, sources):
    """Кодер -> reviewer: spec, diff, tests и независимые исходники, а НЕ убедительный рассказ автора."""
    return dict(spec=spec, diff=diff, tests=tests, sources=sources, author_narrative=None)


def context_for_task(root, desc, files=(), budget_tokens=None, base=""):
    """Мост для selfwork.read_ctx: bundle.text для задачи. Не бросает: при сбое возвращает None (вызывающий откатывается на прежний read_ctx)."""
    try:
        idx = Index(root, base=base).build()
        b = build_bundle(idx, desc, budget_tokens=budget_tokens or int(os.environ.get("NOX_CTX_BUDGET_TOKENS", "3000")), hint_files=list(files))
        return b
    except Exception:
        return None
