# -*- coding: utf-8 -*-
"""#22 Инфраструктура обучения/ночного поглощения (канон §6). ОБУЧЕНИЕ НЕ ВКЛЮЧАЕТСЯ: всё тяжёлое под гейтом state/TRAIN_OK, который этот код НЕ создаёт.
Конвейер run_pipeline(): teacher -> дистилляция (SFT-набор) -> LoRA-адаптер -> ворота капсулы (душа>=0.90, ядро>=0.85) -> sha в Genesis Ledger -> квитанция партии; отдельный сборщик владеет только своими копиями кэша.
Без TRAIN_OK: collect()/report()/readiness() (чтение, копии с sha) и dpo_prepare() (только данные) работают; run_night/run_pipeline/dpo_run -> GATED.
Внешние исполнители подключаются командами env: NOX_LORA_CMD (обучение LoRA, получает {sft} {out}), NOX_EVAL_CMD (оценка, пишет JSON {soul,core} в {out}/eval.json), NOX_DPO_CMD ({pairs} {out}). Нет команды -> HOLD, не выдумываем."""
import fcntl, glob, hashlib, json, math, os, re, subprocess, sys, tempfile, time
from pathlib import Path
import common
from common import ROOT, STATE, train_ok, hold
SRC = [STATE + "/razum_traces", STATE + "/studii_traces"]; DST = STATE + "/train_corpus"
SOUL_MIN, CORE_MIN = 0.90, 0.85
def _p(*a): return os.path.join(common.STATE, *a)
def _sha(path, n=64):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""): h.update(b)
    return h.hexdigest()[:n]
def collect():
    """Inventory verified records using digests only; raw service traces may contain private turns."""
    day = time.strftime("%F")
    try:
        pins, examples = _admitted()
    except (OSError,ValueError):
        return hold("verified teacher sources unavailable",day=day,files=0,examples=0)
    target = Path(_p("train_corpus",day))
    target.mkdir(parents=True,exist_ok=True)
    manifest = {"day":day,"kind":"verified_teacher_inventory","examples":len(examples),
                "outputs":sorted(examples),"teachers":[{"teacher_id":i,"revision":r} for i,r in sorted(pins)]}
    with tempfile.NamedTemporaryFile(dir=target, mode="w", encoding="utf-8",delete=False) as out:
        json.dump(manifest,out,ensure_ascii=False)
        out.flush()
        os.fsync(out.fileno())
    os.replace(out.name, target/"verified_manifest.json")
    return {"day":day,"files":1,"examples":len(examples),"sha256":_sha(target/"verified_manifest.json")}
def report():
    r = dict(train_gate="OPEN" if train_ok() else "CLOSED (state/TRAIN_OK нет — обучение не запускается)")
    r["traces"] = {os.path.basename(d): sum(sum(1 for _ in open(f, encoding="utf-8")) for f in glob.glob(d + "/*.jsonl")) for d in [common.STATE + "/razum_traces", common.STATE + "/studii_traces"] if os.path.isdir(d)}
    return r
def _pin(row):
    if not isinstance(row, dict):
        return None
    teacher_id, revision = row.get("teacher_id"), row.get("revision")
    if not isinstance(teacher_id, str) or not re.fullmatch(r"[\w./-]{1,150}", teacher_id):
        return None
    if not isinstance(revision, str) or not re.fullmatch(r"(?:[a-f0-9]{40}|[a-f0-9]{64})", revision):
        return None
    return teacher_id, revision


def teachers():
    """state/train/teachers.json is a list of pinned {teacher_id, revision} records."""
    try:
        found = json.loads(Path(_p("train", "teachers.json")).read_text())
    except (OSError, ValueError):
        return []
    return found if isinstance(found, list) else []


def pick_teacher():
    return next((t for t in teachers() if _pin(t)), None)


def output_sha(row):
    """Stable binding for a verification decision and exact teacher provenance."""
    data = [row[k] for k in ("teacher_id", "revision", "prompt", "response")]
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def _records(name):
    path = Path(_p("train", name))
    if path.exists():
        with path.open(encoding="utf-8") as src:
            for line in src:
                if line.strip():
                    row = json.loads(line)
                    if not isinstance(row, dict):
                        raise ValueError(name)
                    yield row


def _admitted():
    pins = [_pin(t) for t in teachers()]
    if not pins or None in pins or len(pins) != len(set(pins)):
        raise ValueError("teacher catalog requires unique immutable IDs and revisions")
    wanted = set(pins)
    # Kept separately by the local reviewer. An output cannot approve itself.
    # Latest explicit decision wins, including a withdrawal of training permission.
    decisions = {}
    for row in _records("verified_outputs.jsonl"):
        key = row.get("output_sha256")
        if not isinstance(key, str) or not re.fullmatch(r"[a-f0-9]{64}", key):
            raise ValueError("invalid output digest in verification records")
        decisions[key] = row
    accepted = {}
    for row in _records("teacher_outputs.jsonl"):
        pin = _pin(row)
        if pin not in wanted or not all(isinstance(row.get(k), str) and row[k].strip() for k in ("prompt", "response")):
            continue
        key = output_sha(row)
        review = decisions.get(key, {})
        verifier = review.get("verified_by")
        if (review.get("passed") is not True or review.get("training_allowed") is not True
                or not isinstance(verifier, str) or not verifier.strip() or verifier in {pin[0], "@".join(pin)}
                or not isinstance(review.get("evidence_ref"), str) or not review["evidence_ref"].strip()):
            continue
        accepted[key] = {k:row[k] for k in ("teacher_id","revision","prompt","response")}
        accepted[key].update(output_sha256=key, verified_by=verifier, evidence_ref=review["evidence_ref"])
    return wanted, accepted


def build_sft(out_dir):
    """Materialize only current, verified, training-permitted examples for configured teacher versions."""
    pins, accepted = _admitted()
    counts = {key: 0 for key in pins}
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "sft.jsonl")
    with tempfile.NamedTemporaryFile(mode="w", dir=out_dir, encoding="utf-8", delete=False) as out:
        try:
            for key in sorted(accepted):
                row = accepted[key]
                counts[_pin(row)] += 1
                out.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
            out.flush()
            os.fsync(out.fileno())
            os.replace(out.name, path)
        finally:
            if os.path.exists(out.name):
                os.unlink(out.name)
    return {"path":path, "examples":len(accepted), "sha":_sha(path), "teachers":[
        {"teacher_id":i,"revision":v,"examples":counts[(i,v)]} for i,v in sorted(pins)]}


def ready(min_examples=500):
    if not train_ok():
        return False
    try:
        pins, accepted = _admitted()
        return len(accepted) >= min_examples and set(_pin(row) for row in accepted.values()) == pins
    except (OSError, ValueError):
        return False

# ---- 3. LoRA ----
def _cmd(var, **kw):
    c = os.environ.get(var)
    if not c: return None
    for k, v in kw.items(): c = c.replace("{%s}" % k, v)
    r = subprocess.run(["bash", "-lc", c], capture_output=True, text=True, timeout=86400); return r.returncode == 0, (r.stdout + r.stderr)[-600:]
def _adapter(out_dir):
    """Require an actual safetensors weight; JSON configuration files and empty stubs cannot pass."""
    base = Path(out_dir)
    matches = sorted(base.glob("*.safetensors"))
    if len(matches) != 1 or matches[0].is_symlink() or not matches[0].is_file():
        raise ValueError("one adapter tensor file required")
    path = matches[0]
    if base.is_symlink():
        raise ValueError("invalid adapter output directory")
    size = path.stat().st_size
    with path.open("rb") as stream:
        length = int.from_bytes(stream.read(8), "little")
        if not 2 <= length <= min(size - 8, 16 * 1024**2):
            raise ValueError("invalid safetensors header")
        header = json.loads(stream.read(length))
    if not isinstance(header, dict):
        raise ValueError("invalid tensor metadata")
    spans, factors = [], {}
    widths = {"F16": 2, "BF16": 2, "F32": 4, "F64": 8}
    for name, item in header.items():
        if name == "__metadata__":
            continue
        start, end = item["data_offsets"]
        shape = item["shape"]
        if (type(start) is not int or type(end) is not int or not isinstance(shape, list)
                or not shape or any(type(d) is not int or d <= 0 for d in shape)
                or end - start != widths[item["dtype"]] * math.prod(shape)):
            raise ValueError("invalid adapter tensor layout")
        factor = re.fullmatch(r"(.*lora_)([AB])((?:\.\w+)*\.weight)", name)
        if factor:
            if len(shape) != 2:
                raise ValueError("LoRA factors must be matrices")
            factors.setdefault((factor[1],factor[3]),{})[factor[2]] = shape
        spans.append((start, end))
    if not factors or any(set(x) != {"A","B"} or x["A"][0] != x["B"][1] for x in factors.values()):
        raise ValueError("compatible LoRA factor pairs required")
    spans.sort()
    cursor = 0
    for start, end in spans:
        if start != cursor:
            raise ValueError("invalid tensor extents")
        cursor = end
    if not spans or cursor != size - 8 - length:
        raise ValueError("incomplete adapter")
    return {"adapter":str(path),"sha":_sha(path)}


def train_lora(sft, out_dir):
    if not train_ok():
        return {"status":"GATED"}
    os.makedirs(out_dir, exist_ok=True)
    result = _cmd("NOX_LORA_CMD", sft=sft["path"], out=out_dir,
                  **{k:sft[k] for k in ("student_id", "student_revision") if k in sft})
    if result is None or not result[0]:
        return hold("LoRA executor unavailable or failed")
    try:
        return dict(status="OK", **_adapter(out_dir))
    except (OSError, ValueError, KeyError, TypeError):
        return hold("valid tensor adapter missing")


def _heldout(sft, target):
    """Read-only gold answers; pass the evaluation executor a separate, label-free request file."""
    seen_prompts = set()
    with open(sft["path"],encoding="utf-8") as corpus:
        for line in corpus:
            seen_prompts.add(" ".join(json.loads(line)["prompt"].casefold().split()))
    wanted = {_pin(t) for t in sft["teachers"]}
    present, gold, requests = set(), {}, []
    for row in _records("heldout.jsonl"):
        pin, key = _pin(row), row.get("id")
        if pin not in wanted or not isinstance(key,str) or not key.strip() or key in gold:
            raise ValueError("heldout example teacher/version or id mismatch")
        if not all(isinstance(row.get(k),str) and row[k].strip() for k in ("prompt","expected")):
            raise ValueError("missing heldout question or answer")
        text = " ".join(row["prompt"].casefold().split())
        if text in seen_prompts:
            raise ValueError("train/heldout overlap")
        seen_prompts.add(text)
        present.add(pin)
        gold[key] = row["expected"].strip()
        requests.append({k:row[k] for k in ("id","teacher_id","revision","prompt")})
    if present != wanted:
        raise ValueError("each teacher version needs independent heldout tasks")
    with open(target,"w",encoding="utf-8") as dest:
        for request in requests:
            dest.write(json.dumps(request,ensure_ascii=False)+"\n")
    return gold


def capsule_gate(out_dir, expected=None, gold=None, requests=None):
    """A successful evaluator must attest to these artifacts and the independent evaluation set."""
    if not train_ok():
        return {"status":"GATED"}
    bindings = expected or {}
    result = _cmd("NOX_EVAL_CMD", out=out_dir, **bindings, **({"requests":requests} if requests else {}))
    if result is None or not result[0]:
        return hold("evaluation executor unavailable or failed")
    try:
        path = Path(out_dir) / "eval.json"
        if path.is_symlink():
            raise ValueError("evaluation path")
        e = json.loads(path.read_text())
        for k in ("soul", "core"):
            if type(e[k]) not in (int, float) or not 0 <= e[k] <= 1:
                raise ValueError("invalid score")
        if any(e.get(k) != v for k,v in bindings.items()):
            raise ValueError("evaluation artifact binding mismatch")
        if bindings and (not re.fullmatch(r"[a-f0-9]{64}", e.get("heldout_sha256",""))
                         or e["heldout_sha256"] == bindings.get("sft_sha")):
            raise ValueError("independent held-out data digest required")
    except (OSError, TypeError, ValueError, KeyError):
        return hold("invalid evaluation evidence")
    heldout_ok = gold is None or (isinstance(e.get("heldout_answers"),dict) and e["heldout_answers"] == gold)
    passed = heldout_ok and e["soul"] >= SOUL_MIN and e["core"] >= CORE_MIN
    return dict(status="PASS" if passed else "FAIL", soul=e["soul"], core=e["core"], eval_sha=_sha(path),
                heldout_sha256=e.get("heldout_sha256"), heldout_passed=heldout_ok, need=dict(soul=SOUL_MIN, core=CORE_MIN))

# ---- 5. Genesis Ledger ----
def ledger_append(rec):
    """Append-only цепочка: у записи sha = sha256(prev_sha + json(rec)). Ничего не перезаписывается."""
    p = _p("genesis_ledger.jsonl")
    os.makedirs(common.STATE, exist_ok=True)
    with open(p, "a+", encoding="utf-8") as out:
        fcntl.flock(out, fcntl.LOCK_EX)
        out.seek(0)
        prev = "GENESIS"
        for line in out:
            if line.strip():
                row = json.loads(line)
                payload = {k:v for k,v in row.items() if k not in ("prev","sha","ts")}
                digest = hashlib.sha256((prev+json.dumps(payload,sort_keys=True,ensure_ascii=False)).encode()).hexdigest()
                if row.get("prev") != prev or row.get("sha") != digest:
                    raise ValueError("invalid ledger chain")
                prev = digest
        body = dict(rec,prev=prev,ts=time.time())
        body["sha"] = hashlib.sha256((prev+json.dumps(rec,sort_keys=True,ensure_ascii=False)).encode()).hexdigest()
        out.write(json.dumps(body,ensure_ascii=False)+"\n")
        out.flush()
        os.fsync(out.fileno())
    return body["sha"]
def ledger_verify():
    p = _p("genesis_ledger.jsonl"); prev = "GENESIS"
    if not os.path.exists(p): return dict(ok=True, n=0)
    n = 0
    with open(p, encoding="utf-8") as src:
        for l in src:
            if not l.strip(): continue
            b = json.loads(l); rec = {k: v for k, v in b.items() if k not in ("prev", "sha", "ts")}
            if b["prev"] != prev or b["sha"] != hashlib.sha256((prev + json.dumps(rec, sort_keys=True, ensure_ascii=False)).encode()).hexdigest(): return dict(ok=False, n=n)
            prev = b["sha"]; n += 1
    return dict(ok=True, n=n)

# ---- 6. удаление отработанного учителя ----
def retire_teacher(t, ledger_sha):
    """Compatibility notice only. The cache owner handles its own registered blobs and leases."""
    pin = _pin(t)
    if not pin or not isinstance(ledger_sha, str) or not re.fullmatch(r"[a-f0-9]{64}", ledger_sha):
        return hold("versioned teacher and receipt required")
    try:
        if not ledger_verify()["ok"]:
            return hold("receipt ledger invalid")
        with open(_p("genesis_ledger.jsonl"),encoding="utf-8") as src:
            records = (json.loads(line) for line in src if line.strip())
            row = next((r for r in records if r.get("sha") == ledger_sha and r.get("kind") == "verified_sft"),{})
        if not any(_pin(item)==pin and item.get("examples",0)>0 for item in row.get("teachers",[])):
            return hold("no accepted SFT receipt for this teacher version")
    except (OSError,ValueError,TypeError,KeyError):
        return hold("no verified receipt")
    return {"status":"pending_gc", "teacher_id":pin[0], "revision":pin[1], "ledger":ledger_sha,
            "removed":False, "owner":"distill_cache"}


def _batch(min_examples, train_dir, staging):
    sft = build_sft(staging)
    if sft["examples"] < max(1, min_examples) or any(t["examples"] == 0 for t in sft["teachers"]):
        return hold("insufficient separately verified teacher examples", examples=sft["examples"], teachers=sft["teachers"])
    student = json.loads(Path(train_dir, "student.json").read_text())
    pin = _pin({"teacher_id":student.get("student_id"), "revision":student.get("revision")})
    if not pin:
        return hold("pinned student required")
    identity = {"student_id":pin[0], "student_revision":pin[1], "sft_sha":sft["sha"]}
    heldout_file = _p("train","heldout.jsonl")
    gold = _heldout(sft,os.path.join(staging,"heldout_requests.jsonl"))
    identity["heldout_sha256"] = _sha(heldout_file)
    previous = _p("genesis_ledger.jsonl")
    if not ledger_verify()["ok"]:
        return hold("ledger chain invalid")
    if os.path.exists(previous):
        with open(previous, encoding="utf-8") as transcript:
            for line in transcript:
                if not line.strip():
                    continue
                rec = json.loads(line)
                if rec.get("kind") == "verified_sft" and all(rec.get(k)==v for k,v in identity.items()):
                    file = rec.get("adapter", "")
                    if os.path.isfile(file) and _sha(file) == rec.get("adapter_sha"):
                        return {"status":"ALREADY_ACCEPTED","ledger":rec["sha"],"teachers":sft["teachers"]}
    if not os.environ.get("NOX_LORA_CMD") or not os.environ.get("NOX_EVAL_CMD"):
        return hold("LoRA or evaluation executor unavailable")
    work = tempfile.mkdtemp(prefix="sft-run-", dir=train_dir)
    for name in ("sft.jsonl","heldout_requests.jsonl"):
        os.replace(os.path.join(staging,name),os.path.join(work,name))
    sft.update(path=os.path.join(work,"sft.jsonl"),student_id=pin[0],student_revision=pin[1])
    out = os.path.join(work, "lora")
    Path(work,"job.json").write_text(json.dumps(dict(identity, teachers=sft["teachers"]),ensure_ascii=False))
    ad = train_lora(sft, out)
    if ad.get("status") != "OK":
        return ad
    if _sha(sft["path"]) != sft["sha"]:
        return hold("training corpus changed during execution")
    bindings = dict(identity, adapter_sha=ad["sha"])
    gate = capsule_gate(out, bindings, gold, os.path.join(work,"heldout_requests.jsonl"))
    if gate["status"] != "PASS":
        return {"status":"REJECTED" if gate["status"]=="FAIL" else gate["status"], "gate":gate}
    # Recheck data permission, membership and source hashes immediately before recording acceptance.
    now = build_sft(staging)
    if (not train_ok() or now["sha"] != sft["sha"] or now["teachers"] != sft["teachers"]
            or _adapter(out)["sha"] != ad["sha"] or _sha(heldout_file) != identity["heldout_sha256"]):
        return hold("training authorization, sources or adapter changed")
    rec = dict(kind="verified_sft", **bindings, teachers=sft["teachers"], adapter=ad["adapter"], eval_sha=gate["eval_sha"],
               soul=gate["soul"],core=gate["core"])
    receipt = ledger_append(rec)
    return {"status":"DONE", "ledger":receipt, "sft":sft, "gate":gate, "adapter":ad,
            "retirement":[retire_teacher(t, receipt) for t in sft["teachers"]]}


def run_pipeline(min_examples=500):
    if not train_ok():
        return {"status":"GATED"}
    train_dir = _p("train")
    os.makedirs(train_dir, exist_ok=True)
    try:
        with open(os.path.join(train_dir, "sft.lock"), "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with tempfile.TemporaryDirectory(prefix="sft-prepare-", dir=train_dir) as staging:
                return _batch(min_examples, train_dir, staging)
    except BlockingIOError:
        return hold("another SFT batch is active")
    except (OSError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired) as exc:
        return hold("invalid or unavailable training input", error=type(exc).__name__)


def run_night():
    if not train_ok():
        return {"status":"GATED"}
    result = run_pipeline()
    return {"status":"RAN" if result["status"]=="DONE" else result["status"], "pipeline":result}


# ---- DPO из 👍/👎 ----
FEEDBACK = "feedback.jsonl"   # {prompt, reply, vote: "up"|"down"|"👍"|"👎"}
def _vote(v): return "up" if str(v).lower() in ("up", "👍", "+1", "1", "like") else "down" if str(v).lower() in ("down", "👎", "-1", "0", "dislike") else None
def dpo_prepare(out=None):
    """Данные для DPO: пары (prompt, chosen=👍, rejected=👎) по одному prompt. Только подготовка файла — не обучение; работает и без TRAIN_OK."""
    p = _p(FEEDBACK); by = {}
    if os.path.exists(p):
        for l in open(p, encoding="utf-8"):
            try: r = json.loads(l)
            except Exception: continue
            v = _vote(r.get("vote")); q, a = r.get("prompt"), r.get("reply")
            if v and isinstance(q, str) and isinstance(a, str): by.setdefault(q, {"up": [], "down": []})[v].append(a)
    pairs = [dict(prompt=q, chosen=u, rejected=d) for q, v in by.items() for u in v["up"][:3] for d in v["down"][:3]]
    out = out or _p("train", "dpo_pairs.jsonl"); os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for x in pairs: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    return dict(pairs=len(pairs), prompts=len(by), path=out)
def dpo_run(min_pairs=200):
    """Запуск DPO — только под TRAIN_OK. Результат идёт через те же ворота капсулы и ledger (адаптер без ворот не принимается)."""
    if not train_ok(): return dict(status="GATED", reason="нет state/TRAIN_OK", prepared=dpo_prepare())
    d = dpo_prepare()
    if d["pairs"] < min_pairs: return dict(status="HOLD", reason="пар %d<%d" % (d["pairs"], min_pairs), prepared=d)
    out = tempfile.mkdtemp(prefix="dpo-run-", dir=_p("train")); r = _cmd("NOX_DPO_CMD", pairs=d["path"], out=out)
    if r is None: return hold("NOX_DPO_CMD не задан", prepared=d)
    if not r[0]: return hold("DPO упал: " + r[1])
    try:
        ad = _adapter(out)
    except (ValueError, TypeError, OSError, KeyError):
        return hold("DPO: verified adapter bytes unavailable")
    g = capsule_gate(out, {"adapter_sha":ad["sha"]})
    if g["status"] != "PASS": return dict(status="REJECTED" if g["status"] == "FAIL" else "HOLD", gate=g)
    if not train_ok() or _adapter(out)["sha"] != ad["sha"]:
        return hold("gate or adapter changed")
    return dict(status="DONE", ledger=ledger_append(dict(kind="dpo_adapter",adapter_sha=ad["sha"],eval_sha=g["eval_sha"],pairs=d["pairs"],soul=g["soul"],core=g["core"])))

def readiness():
    """Что готово, что ждёт TRAIN_OK (для slot8). Ничего не запускает."""
    ex = report()
    return dict(gate=ex["train_gate"], traces=ex["traces"], teacher=(pick_teacher() or {}).get("name"), teachers_listed=len(teachers()),
                executors=dict(lora=bool(os.environ.get("NOX_LORA_CMD")), eval=bool(os.environ.get("NOX_EVAL_CMD")), dpo=bool(os.environ.get("NOX_DPO_CMD"))),
                dpo_pairs=dpo_prepare()["pairs"], ledger=ledger_verify(), gates=dict(soul=SOUL_MIN, core=CORE_MIN),
                ready_to_run=ready() and all(os.environ.get(k) for k in ("NOX_LORA_CMD", "NOX_EVAL_CMD")),
                pending=["state/TRAIN_OK (владелец)"] + [("исполнитель %s (env NOX_%s_CMD)" % (k, k.upper())) for k, v in dict(lora=1, eval=1).items() if not os.environ.get("NOX_%s_CMD" % k.upper())] + ([] if teachers() else ["state/train/teachers.json"]))
if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else "report"
    print(json.dumps(collect() if c == "collect" else run_night() if c == "night" else dpo_prepare() if c == "dpo-prepare" else dpo_run() if c == "dpo" else readiness() if c == "readiness" else report(), ensure_ascii=False, indent=1))
