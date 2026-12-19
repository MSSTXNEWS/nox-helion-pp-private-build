#!/usr/bin/env python3
"""NOX svod_adapter — локальный консилиум («свод») без Олимпа: PairRM / gen_fuser / skywork через llama-swap :8290.
Только stdlib (+ msgpack/zstandard для шины nox_codec, если стоят). Нет источника — честный HOLD, не имитация.

Поток: кандидаты -> попарный судья (оба порядка, снимает позиционный сдвиг) -> ранг -> gen_fuser сливает top-k -> квитанция.
Опкод: op="svod.consilium" через nox_codec (кадр u32-BE длина + zstd(msgpack)); сервер: `svod_adapter.py serve`.
STOP (/run/nox/STOP, $ROOT/STOP, $ROOT/channel/STOP) — fail-closed: работа не начинается/прерывается.
Запуск:  svod_adapter.py status | probe | run <req.json> | serve [--sock PATH] | selftest
"""
import hashlib, json, os, pathlib, re, socket, struct, sys, time, urllib.request, urllib.error, itertools, threading

ROOT = pathlib.Path(os.environ.get("NOX_ROOT", "/workspace/nox"))
SWAP = os.environ.get("NOX_SWAP_URL", "http://127.0.0.1:8290").rstrip("/")
CFG_PATH = pathlib.Path(os.environ.get("NOX_SVOD_CFG", str(ROOT / "config/svod.json")))
STOPS = ["/run/nox/STOP", str(ROOT / "STOP"), str(ROOT / "channel/STOP")]
OPCODES_PATH = pathlib.Path(os.environ.get("NOX_OPCODES", str(ROOT / "config/nox_opcodes.json")))
SOCK_CANDIDATES = [os.environ.get("NOX_CODEC_SOCK", ""), "/run/nox/codec.sock", str(ROOT / "run/nox_codec.sock"),
                   str(ROOT / "state/nox_codec.sock"), "/tmp/nox_codec.sock"]
OP_NAME = "svod.consilium"
# роль -> (подстроки имени модели в /v1/models, каталог весов для проверки)
ROLES = {"pairrm": (("pairrm",), "models/svod/pairrm"),
         "fuser": (("gen_fuser", "gen-fuser", "genfuser", "fuser"), "models/svod/gen_fuser_3b"),
         "skywork": (("skywork",), "models/judge/skywork-reward-1.7b")}
STUB_BYTES = 64 * 1024 * 1024  # вес меньше этого — не полноценная модель (PairRM ~1.6 ГБ, gen_fuser_3b ~6 ГБ)
MAX_CAND_CHARS = 6000


class Hold(Exception):
    def __init__(self, why): super().__init__(why); self.why = why


def stopped():
    return any(os.path.lexists(p) for p in STOPS)


def cfg():
    try:
        return json.loads(CFG_PATH.read_text())
    except FileNotFoundError:
        return {}
    except Exception as e:
        raise Hold("cfg_unreadable:%s" % str(e)[:80])


def http(method, path, body=None, timeout=120):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(SWAP + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode() or "null")
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode(errors="replace")[:300]}
    except Exception as e:
        raise Hold("swap_unreachable:%s" % str(e)[:100])


def list_models():
    st, d = http("GET", "/v1/models", timeout=10)
    if st != 200 or not isinstance(d, dict):
        raise Hold("swap_models_http_%s" % st)
    return [m.get("id", "") for m in d.get("data", []) if m.get("id")]


def dir_bytes(p):
    t = 0
    if p.is_file():
        return p.stat().st_size
    for f in p.rglob("*") if p.exists() else []:
        try:
            if f.is_file(): t += f.stat().st_size
        except OSError:
            pass
    return t


def resolve_roles(models=None):
    """роль -> {model, weights_bytes, stub, status}. Имя модели: config/svod.json roles.<r>.model или поиск по подстроке."""
    c = cfg().get("roles", {})
    models = list_models() if models is None else models
    out = {}
    for r, (subs, wdir) in ROLES.items():
        name = (c.get(r) or {}).get("model")
        if name and name not in models:
            name_found = None
        else:
            name_found = name or next((m for m in models if any(s in m.lower() for s in subs)), None)
        wb = dir_bytes(ROOT / wdir)
        ent = {"model": name_found, "weights_dir": wdir, "weights_bytes": wb, "stub_suspect": 0 < wb < STUB_BYTES}
        ent["status"] = "OK" if name_found else ("HOLD:no_swap_profile" if wb else "HOLD:no_weights")
        if name_found and ent["stub_suspect"]:
            ent["status"] = "OK_WEIGHTS_SUSPECT_STUB"
        out[r] = ent
    return out


def chat(model, system, user, max_tokens=512, timeout=300):
    if stopped(): raise Hold("STOP")
    body = {"model": model, "temperature": 0, "max_tokens": max_tokens,
            "messages": ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": user}]}
    st, d = http("POST", "/v1/chat/completions", body, timeout=timeout)
    if st != 200:
        raise Hold("chat_http_%s:%s" % (st, str(d.get("error", ""))[:120]))
    try:
        return d["choices"][0]["message"]["content"] or ""
    except Exception:
        raise Hold("chat_bad_shape")


JUDGE_SYS = "Ты строгий судья ответов. Отвечай ОДНОЙ буквой: A или B."


def judge_pair(model, question, a, b):
    """True если a лучше b (по обоим порядкам; при расхождении — ничья None)."""
    def ask(x, y):
        t = chat(model, JUDGE_SYS, "Вопрос:\n%s\n\nОтвет A:\n%s\n\nОтвет B:\n%s\n\nКакой ответ лучше? Одна буква: A или B." %
                 (question[:MAX_CAND_CHARS], x[:MAX_CAND_CHARS], y[:MAX_CAND_CHARS]), max_tokens=4)
        m = re.search(r"\b([AB])\b", t.strip().upper()) or re.match(r"\s*([AB])", t.upper())
        if not m: raise Hold("judge_unparsable:%r" % t[:20])
        return m.group(1)
    r1, r2 = ask(a, b), ask(b, a)
    if r1 == "A" and r2 == "B": return True
    if r1 == "B" and r2 == "A": return False
    return None


def rank(question, cands, judges):
    """Круговой турнир; очки: победа 1, ничья 0.5. judges: список имён моделей (голосуют все)."""
    n = len(cands); score = [0.0] * n; log = []
    for i, j in itertools.combinations(range(n), 2):
        votes = []
        for jm in judges:
            v = judge_pair(jm, question, cands[i], cands[j]); votes.append(v)
            log.append({"pair": [i, j], "judge": jm, "i_better": v})
        wi = sum(1 for v in votes if v is True); wj = sum(1 for v in votes if v is False)
        if wi > wj: score[i] += 1
        elif wj > wi: score[j] += 1
        else: score[i] += .5; score[j] += .5
    order = sorted(range(n), key=lambda k: (-score[k], k))
    return order, score, log


def fuse(model, question, cands):
    body = "\n\n".join("[Кандидат %d]\n%s" % (k + 1, c[:MAX_CAND_CHARS]) for k, c in enumerate(cands))
    return chat(model, "Ты объединяешь лучшие части ответов-кандидатов в один точный ответ. Не добавляй фактов, которых нет в кандидатах.",
                "Вопрос:\n%s\n\n%s\n\nНапиши итоговый ответ." % (question[:MAX_CAND_CHARS], body), max_tokens=1024)


def consilium(req):
    """req: {question, candidates?:[str], generators?:[model], top_k?:2}. Возвращает dict с status OK|HOLD|STOPPED и квитанцией."""
    t0 = time.time(); q = (req.get("question") or "").strip()
    rec = {"op": OP_NAME, "ts": int(t0), "question_sha256": hashlib.sha256(q.encode()).hexdigest()}
    try:
        if not q: raise Hold("empty_question")
        if stopped(): raise Hold("STOP")
        roles = resolve_roles(); rec["roles"] = {k: {x: v[x] for x in ("model", "status", "weights_bytes")} for k, v in roles.items()}
        judges = [roles[r]["model"] for r in ("skywork", "pairrm") if roles[r]["model"]]
        if not judges: raise Hold("no_judge_models")
        cands = [str(c) for c in (req.get("candidates") or []) if str(c).strip()]
        if not cands:
            gens = req.get("generators") or cfg().get("generators") or []
            if not gens: raise Hold("no_candidates_and_no_generators")
            for g in gens:
                cands.append(chat(g, None, q, max_tokens=int(req.get("max_tokens", 512))))
            rec["generators"] = gens
        if len(cands) < 2:
            rec.update(status="OK", best=cands[0], fused=None, fuser="SKIPPED_SINGLE_CANDIDATE", ranking=[0]); return rec
        order, score, log = rank(q, cands, judges)
        rec.update(ranking=order, scores=score, judged_pairs=len(log), judges=judges, best=cands[order[0]])
        top_k = max(2, int(req.get("top_k", 2))); fz = roles["fuser"]["model"]
        if fz and len(cands) >= 2:
            rec["fused"] = fuse(fz, q, [cands[k] for k in order[:top_k]]); rec["fuser"] = fz
        else:
            rec["fused"] = None; rec["fuser"] = "HOLD:" + roles["fuser"]["status"]
        rec["status"] = "OK"
    except Hold as h:
        rec["status"] = "STOPPED" if h.why == "STOP" else "HOLD"; rec["why"] = h.why
    rec["ms"] = int((time.time() - t0) * 1000)
    return rec


# ---------- nox_codec: кадр u32-BE длина + zstd(msgpack) ----------
def _codec_libs():
    try:
        import msgpack, zstandard
        return msgpack, zstandard
    except Exception as e:
        raise Hold("codec_libs_missing:%s" % e)


def encode(obj):
    mp, zs = _codec_libs(); b = zs.ZstdCompressor(level=3).compress(mp.packb(obj, use_bin_type=True))
    return struct.pack(">I", len(b)) + b


def _recvn(s, n):
    buf = b""
    while len(buf) < n:
        ch = s.recv(n - len(buf))
        if not ch: raise Hold("codec_eof")
        buf += ch
    return buf


def decode_from(s):
    mp, zs = _codec_libs(); (ln,) = struct.unpack(">I", _recvn(s, 4))
    if ln > 64 * 1024 * 1024: raise Hold("codec_frame_too_big")
    return mp.unpackb(zs.ZstdDecompressor().decompress(_recvn(s, ln), max_output_size=256 * 1024 * 1024), raw=False)


def opcode():
    try:
        d = json.loads(OPCODES_PATH.read_text())
    except Exception:
        return None
    v = d.get(OP_NAME) if isinstance(d, dict) else None
    return v if isinstance(v, int) else None


def handle_frame(obj):
    if not isinstance(obj, dict) or obj.get("op") not in (OP_NAME, opcode()):
        return {"status": "HOLD", "why": "unknown_op"}
    return consilium(obj.get("req") or obj)


def serve(sock_path):
    if os.path.exists(sock_path):
        t = socket.socket(socket.AF_UNIX)
        try:
            t.connect(sock_path); raise SystemExit("second instance: %s живой" % sock_path)  # не затирать чужой сокет
        except (ConnectionRefusedError, FileNotFoundError):
            os.unlink(sock_path)
        finally:
            t.close()
    srv = socket.socket(socket.AF_UNIX); srv.bind(sock_path); os.chmod(sock_path, 0o660); srv.listen(8)
    def one(c):
        try:
            c.settimeout(600); c.sendall(encode(handle_frame(decode_from(c))))
        except Hold as h:
            try: c.sendall(encode({"status": "HOLD", "why": h.why}))
            except Exception: pass
        except Exception:
            pass
        finally:
            c.close()
    while True:
        c, _ = srv.accept(); threading.Thread(target=one, args=(c,), daemon=True).start()


def bus_call(req, sock=None):
    """Клиент опкода через nox_codec. Нет сокета/библиотек — HOLD."""
    path = sock or next((p for p in SOCK_CANDIDATES if p and os.path.exists(p)), None)
    if not path: raise Hold("codec_socket_not_found")
    s = socket.socket(socket.AF_UNIX); s.settimeout(660)
    try:
        s.connect(path); s.sendall(encode({"op": OP_NAME, "req": req})); return decode_from(s)
    finally:
        s.close()


def status():
    out = {"ts": int(time.time()), "swap": SWAP, "stop": stopped(), "opcode": opcode(),
           "codec_socket": next((p for p in SOCK_CANDIDATES if p and os.path.exists(p)), None)}
    try:
        models = list_models(); out["swap_models"] = len(models); out["roles"] = resolve_roles(models)
        ok = [r for r, v in out["roles"].items() if v["model"]]
        out["verdict"] = "READY" if {"fuser"} <= set(ok) and ({"skywork", "pairrm"} & set(ok)) else "PARTIAL_HOLD"
    except Hold as h:
        out["verdict"] = "HOLD"; out["why"] = h.why
    return out


def selftest():
    # синтаксис/кодек без сети: кадр туда-обратно
    a, b = socket.socketpair(); a.sendall(encode({"op": OP_NAME, "x": [1, "я"]})); r = decode_from(b)
    assert r == {"op": OP_NAME, "x": [1, "я"]}; return {"selftest": "ok"}


if __name__ == "__main__":
    a = sys.argv[1:] or ["status"]
    try:
        if a[0] == "status": print(json.dumps(status(), ensure_ascii=False, indent=1))
        elif a[0] == "probe": print(json.dumps({"models": list_models()}, ensure_ascii=False))
        elif a[0] == "run": print(json.dumps(consilium(json.load(open(a[1]))), ensure_ascii=False, indent=1))
        elif a[0] == "serve":
            serve(a[a.index("--sock") + 1] if "--sock" in a else str(ROOT / "run/svod.sock"))
        elif a[0] == "selftest": print(json.dumps(selftest()))
        else: sys.exit("usage: status|probe|run <req.json>|serve [--sock P]|selftest")
    except Hold as h:
        print(json.dumps({"status": "HOLD", "why": h.why})); sys.exit(3)
