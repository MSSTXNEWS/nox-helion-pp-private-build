#!/usr/bin/env python3
"""nox_autopilot — автопилот NOX K1 24/7: берёт реальную работу, исполняет AUTO-гейт, снимает блокеры с доказательством, не нарушает рельсы.
Только stdlib. Запуск под supervisor (nice19/ionice3): nox_autopilot.py loop | once | status | report
Принципы: DONE только с receipt {rc:0, sha256:<64hex>} (+readback); нет доказательства — HOLD_UNKNOWN; дубли не создаются (ledger id);
после N подряд сбоев пауза (не бесконечный ретрай). Жёсткие рельсы — rails.py + read-only файл гейтов (sha-пин, проверка каждый цикл).
Файлы: state/autopilot/{ledger.jsonl,status.json,plan.json,quarantine.json,OWNER_QUEUE.md,owner_cards.jsonl,reports/YYYYMMDD.md,lock}
plan.json: [{"id","kind","gate":"AUTO|OWNER","params":{...},"verify":{...}}] — реальные работы (скачивания с sha256, pip-пины, смоуки, карантин, fix_blocker).
"""
import fcntl, hashlib, json, os, pathlib, re, shutil, socket, subprocess, sys, tempfile, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rails import Rails, Halt, sha256_file

ROOT = pathlib.Path(os.environ.get("NOX_ROOT", "/workspace/nox"))
GATES = pathlib.Path(os.environ.get("NOX_AP_GATES", str(ROOT / "config/autopilot_gates.json")))
PIN = pathlib.Path(os.environ.get("NOX_AP_PIN", str(ROOT / "config/autopilot_gates.sha256")))
SUPCTL = os.environ.get("NOX_SUPERVISORCTL", "supervisorctl")
PROC = pathlib.Path(os.environ.get("NOX_PROC", "/proc"))
SWAP = os.environ.get("NOX_SWAP_URL", "http://127.0.0.1:8290")


class ActionSkip(Exception):
    """Осознанный пропуск (off-флаг, diag-блокер): не провал, cons_fail не растёт."""


class ActionFail(Exception):
    pass


def jdump(o): return json.dumps(o, ensure_ascii=False, sort_keys=True)
def sha_bytes(b): return hashlib.sha256(b).hexdigest()


def run(argv, t=60, inp=None):
    try:
        p = subprocess.run(argv, capture_output=True, timeout=t, input=inp)
        return p.returncode, p.stdout.decode(errors="replace"), p.stderr.decode(errors="replace")
    except subprocess.TimeoutExpired: return 124, "", "TIMEOUT"
    except Exception as e: return 127, "", repr(e)


def http_code(url, t=3):
    import urllib.request, urllib.error
    try:
        with urllib.request.urlopen(url, timeout=t) as r: return r.status, r.read(200000)
    except urllib.error.HTTPError as e: return e.code, b""
    except Exception: return None, b""


class Autopilot:
    def __init__(self, root=ROOT, gates=GATES, pin=PIN, clock=time.time, sleep=time.sleep):
        self.root = pathlib.Path(root); self.clock = clock; self.sleep = sleep
        self.R = Rails(gates, pin, self.root); self.g = self.R.g
        self.d = self.root / "state/autopilot"; self.d.mkdir(parents=True, exist_ok=True)
        self.ledger_p = self.d / "ledger.jsonl"; self.cycle = 0; self.cons_fail = 0; self.pause_until = 0
        self.cpu_prev = None; self.last_workers_change = 0; self.last_report_day = None; self.recent = []
        self.state = "START"

    # ---------- ledger / очередь владельца ----------
    def ledger_rows(self):
        try: return [json.loads(l) for l in open(self.ledger_p, encoding="utf-8") if l.strip()]
        except FileNotFoundError: return []

    def led(self, aid, kind, status, receipt=None, note=""):
        row = {"ts": int(self.clock()), "id": aid, "kind": kind, "status": status, "receipt": receipt, "note": note[:300], "gates_sha": self.R.sha[:12]}
        with open(self.ledger_p, "a", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX); f.write(jdump(row) + "\n"); f.flush(); os.fsync(f.fileno()); fcntl.flock(f, fcntl.LOCK_UN)
        self.recent = (self.recent + [{"id": aid, "status": status}])[-20:]; return row

    def owner_queue(self, a, reason):
        qf = self.d / "OWNER_QUEUE.md"; marker = "`%s`" % a["id"]
        if qf.exists() and marker in qf.read_text(): return False
        with open(qf, "a", encoding="utf-8") as f: f.write("- [ ] %s · %s · причина: %s · %s\n" % (marker, a.get("kind"), reason, time.strftime("%Y-%m-%d %H:%M", time.gmtime(self.clock()))))
        with open(self.d / "owner_cards.jsonl", "a", encoding="utf-8") as f: f.write(jdump({"id": a["id"], "kind": a.get("kind"), "reason": reason, "params": a.get("params", {}), "ts": int(self.clock()), "status": "WAITING_OWNER"}) + "\n")
        return True

    # ---------- ресурсы ----------
    def resources(self):
        r = {}
        try: st = os.statvfs(self.root); r["ssd_free_gib"] = round(st.f_bavail * st.f_frsize / 2 ** 30, 1)
        except OSError: r["ssd_free_gib"] = None
        try:
            m = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}; r["ram_avail_gib"] = round(m["MemAvailable"] / 2 ** 20, 1)
        except Exception: r["ram_avail_gib"] = None
        rc, out, _ = run(["nvidia-smi", "--query-gpu=memory.total,memory.used,utilization.gpu,temperature.gpu", "--format=csv,noheader,nounits"], 10)
        r["vram_free_gib"] = r["gpu_pct"] = r["temp_c"] = None
        if rc == 0 and out.strip():
            try:
                f = [float(x) for x in out.splitlines()[0].split(",")]; r["vram_free_gib"] = round((f[0] - f[1]) / 1024, 1); r["gpu_pct"] = f[2]; r["temp_c"] = f[3]
            except ValueError: pass
        try:
            v = [int(x) for x in open("/proc/stat").readline().split()[1:]]; tot, idle = sum(v), v[3] + (v[4] if len(v) > 4 else 0)
            if self.cpu_prev: dt = tot - self.cpu_prev[0]; r["cpu_pct"] = round(100.0 * (dt - (idle - self.cpu_prev[1])) / dt, 1) if dt > 0 else None
            else: r["cpu_pct"] = None
            self.cpu_prev = (tot, idle)
        except Exception: r["cpu_pct"] = None
        return r

    def reserves_ok(self, r, need=("ssd", "ram")):
        res = self.g["reserves"]; bad = []
        if "ssd" in need and (r["ssd_free_gib"] is None or r["ssd_free_gib"] < res["ssd_gib"]): bad.append("ssd")
        if "ram" in need and (r["ram_avail_gib"] is None or r["ram_avail_gib"] < res["ram_gib"]): bad.append("ram")
        if "vram" in need and (r["vram_free_gib"] is None or r["vram_free_gib"] < res["vram_gib"]): bad.append("vram")
        if "temp" in need and (r["temp_c"] is not None and r["temp_c"] >= self.g["temp_max_c"]): bad.append("temp")
        return not bad, bad

    def chat_busy(self):
        c, body = http_code(SWAP + "/running", 2)
        if c != 200: return False
        try: names = [str(m.get("model", "")).lower() for m in json.loads(body).get("running", [])]
        except Exception: return False
        return any(n == cm or n.startswith(cm + "-") for n in names for cm in self.g["chat_models"])

    # ---------- проверки (verify) ----------
    def verify_spec(self, v):
        """-> (ok, readback, sha256)"""
        t = v.get("type")
        if t == "http":
            c, body = http_code(v["url"], v.get("timeout", 5)); ok = c == v.get("expect", 200)
            if ok and v.get("contains"): ok = v["contains"].encode() in body
            rb = {"code": c}; return ok, rb, sha_bytes(jdump(rb).encode() + body[:4096])
        if t == "file_sha256":
            p = self.root / v["path"]
            if not p.is_file(): return False, {"exists": False}, None
            s = sha256_file(p); return s == v["sha256"], {"sha256": s}, s
        if t == "file_exists":
            ok = (self.root / v["path"]).exists(); return ok, {"exists": ok}, sha_bytes(jdump({"p": v["path"], "e": ok}).encode())
        if t == "argv":
            why = self.R.argv_check(v["argv"])
            if why: return False, {"denied": why}, None
            rc, out, err = run(v["argv"], v.get("timeout", 30)); ok = rc == v.get("rc", 0) and (v.get("contains", "") in out)
            return ok, {"rc": rc, "out": out[-300:]}, sha_bytes(out.encode())
        if t == "supervisor_running":
            rc, out, _ = run([SUPCTL, "status", v["program"]], 20); ok = "RUNNING" in out; return ok, {"status": out.strip()[:120]}, sha_bytes(out.encode())
        raise ActionFail("verify_type_unknown:%s" % t)

    # ---------- единая точка исполнения ----------
    def act(self, a):
        """Каждое действие: STOP -> целостность гейтов -> рельсы -> дедуп -> исполнение -> receipt -> ledger. -> статус строкой."""
        self.R.guard_stop(); self.R.verify()
        aid, kind = a["id"], a["kind"]; verdict, why = self.R.check(a)
        if verdict == "OWNER":
            self.owner_queue(a, why)
            if not self._seen(aid, "OWNER_QUEUE"): self.led(aid, kind, "OWNER_QUEUE", None, why)
            return "OWNER_QUEUE"
        if verdict == "DENY":
            if not self._seen(aid, "DENIED"): self.led(aid, kind, "DENIED", None, why)
            return "DENIED"
        rows = [r for r in self.ledger_rows() if r["id"] == aid]
        if any(r["status"] == "DONE" for r in rows) and not a.get("repeat"): return "SKIP_DONE"
        if any(r["status"] == "HOLD_UNKNOWN" for r in rows): return "SKIP_HOLD"
        fails = sum(1 for r in rows if r["status"] == "FAILED")
        if fails >= self.g["max_attempts_per_action"]:
            self.led(aid, kind, "HOLD_UNKNOWN", None, "max_attempts_reached"); return "HOLD_UNKNOWN"
        try:
            rc = getattr(self, "h_" + kind)(a); self.R.guard_stop()
            v = a.get("verify")
            if v:
                ok, rb, vs = self.verify_spec(v)
                if not ok: raise ActionFail("verify_failed:%s" % jdump(rb)[:160])
                rc["readback"] = rb; rc.setdefault("sha256", vs)
            if rc.get("rc") != 0 or not re.fullmatch(r"[0-9a-f]{64}", str(rc.get("sha256", ""))):
                self.led(aid, kind, "HOLD_UNKNOWN", rc, "no_valid_receipt"); self.cons_fail += 1; return "HOLD_UNKNOWN"
            self.led(aid, kind, "DONE", rc); self.cons_fail = 0; return "DONE"
        except Halt as h:
            self.led(aid, kind, "ABORTED_" + h.why, None, "halt"); raise
        except ActionSkip as e:
            if not self._seen(aid, "SKIPPED"): self.led(aid, kind, "SKIPPED", None, str(e))
            return "SKIPPED"
        except ActionFail as e:
            self.led(aid, kind, "FAILED", None, str(e)); self.cons_fail += 1; return "FAILED"
        except Exception as e:
            self.led(aid, kind, "FAILED", None, "exc:%s" % repr(e)[:200]); self.cons_fail += 1; return "FAILED"

    def _seen(self, aid, status): return any(r["id"] == aid and r["status"] == status for r in self.ledger_rows())

    # ---------- обработчики ----------
    def h_feed(self, a):
        sys.path.insert(0, str(self.root / "organs/swarm")); import importlib, ready_task_gen as G; importlib.reload(G)
        p = a.get("params", {}); r = G.once(p.get("n", 300), p.get("min_ready", 50), False, p.get("force", False))
        if r.get("status") in ("STOP",): raise Halt("STOP")
        return {"rc": 0, "sha256": sha_bytes(jdump(r).encode()), "readback": r}

    def h_health(self, a):
        sys.path.insert(0, str(self.root / "ops/health")); import importlib, health_contract as H; importlib.reload(H)
        s = H.probe_all(a.get("params", {}).get("programs"), True)
        return {"rc": 0, "sha256": sha_bytes(jdump(s).encode()), "readback": {"overall": s["overall"], "counts": s["counts"]}}

    def h_smoke(self, a):
        argv = a["params"]["argv"]; rc, out, err = run(argv, a["params"].get("timeout", 60))
        exp = a["params"].get("rc", 0)
        if rc != exp: raise ActionFail("smoke rc=%s err=%s" % (rc, err[:120]))
        if a["params"].get("contains") and a["params"]["contains"] not in out: raise ActionFail("smoke_missing_text")
        return {"rc": 0, "sha256": sha_bytes(out.encode()), "readback": {"out": out[-200:]}}

    def sup_state(self, prog):
        rc, out, _ = run([SUPCTL, "status", prog], 20); m = re.match(r"^\S+\s+([A-Z]+)", out.strip()); return (m.group(1) if m else "UNKNOWN"), out.strip()

    def h_restart_service(self, a):
        prog = a["params"]["program"]; st, raw = self.sup_state(prog)
        if st == "RUNNING": return {"rc": 0, "sha256": sha_bytes(raw.encode()), "readback": {"already": "RUNNING"}}
        if st not in ("STOPPED", "EXITED", "FATAL", "BACKOFF"): raise ActionFail("state:" + st)
        self.R.guard_stop()
        if (self.root / "state" / (prog + ".off")).exists() or (prog == "nox_selfheal" and (self.root / "state/selfheal.off").exists()):
            raise ActionSkip("off_flag_present")  # намеренно отключено — флаг снимает только владелец
        if prog in ("nox_selfheal", "nox_model_manager"):
            sys.path.insert(0, str(self.root / "ops/health")); import importlib, diag_stopped as D; importlib.reload(D)
            d = D.diag_one(prog)
            if not d["safe_to_start"]: raise ActionSkip("diag_blockers:%s" % ",".join(d["blockers"]))
        ok_res, bad = self.reserves_ok(self.resources(), ("ram", "ssd"))
        if not ok_res: raise ActionFail("reserves:" + ",".join(bad))
        rc, out, err = run([SUPCTL, "start", prog], 60); self.sleep(8); st2, raw2 = self.sup_state(prog)
        if st2 != "RUNNING": raise ActionFail("not_running_after_start:" + raw2[:100])
        self.sleep(12); st3, raw3 = self.sup_state(prog)
        if st3 != "RUNNING": raise ActionFail("flapping:" + raw3[:100])
        return {"rc": 0, "sha256": sha_bytes(raw3.encode()), "readback": {"status": raw3[:120]}}

    def h_download(self, a):
        import urllib.request, urllib.error, socket as sk
        from urllib.parse import urlparse
        p = a["params"]; url, dest = p["url"], pathlib.Path(self.root / p["dest"]); exp = (p.get("sha256") or "").lower()
        if not exp and p.get("sha256_url"):
            c, b = http_code(p["sha256_url"], 15); m = re.search(rb"\b([0-9a-fA-F]{64})\b", b or b""); exp = m.group(1).decode().lower() if (c == 200 and m) else ""
        if not re.fullmatch(r"[0-9a-f]{64}", exp): return {"rc": 1, "sha256": None, "readback": {"why": "no_expected_sha256"}}
        ok_res, bad = self.reserves_ok(self.resources(), ("ram", "ssd"))
        if not ok_res: raise ActionFail("reserves:" + ",".join(bad))
        if dest.exists() and sha256_file(dest) == exp: return {"rc": 0, "sha256": exp, "readback": {"already": True, "bytes": dest.stat().st_size}}
        allowed = set(self.g["download_hosts"]) | set(self.g.get("allow_http_hosts", []))
        rails = self.R

        class Redir(urllib.request.HTTPRedirectHandler):
            def redirect_request(s, req, fp, code, msg, headers, newurl):
                u = urlparse(newurl)
                if (u.hostname not in allowed) or (u.scheme != "https" and u.hostname not in rails.g.get("allow_http_hosts", [])): raise ActionFail("redirect_host_not_allowed:%s" % u.hostname)
                return super().redirect_request(req, fp, code, msg, headers, newurl)
        op = urllib.request.build_opener(Redir); dest.parent.mkdir(parents=True, exist_ok=True); part = dest.with_name(dest.name + ".part")
        have = part.stat().st_size if part.exists() else 0; hdr = {"Range": "bytes=%d-" % have} if have else {}
        try: resp = op.open(urllib.request.Request(url, headers=hdr), timeout=1.0)
        except (urllib.error.URLError, sk.timeout) as e: raise ActionFail("open:%s" % repr(e)[:120])
        with resp:
            total = int(resp.headers.get("Content-Length") or 0) + (have if resp.status == 206 else 0)
            if resp.status != 206 and have: have = 0; part.unlink()
            if total > self.g["download_max_gib"] * 2 ** 30: raise ActionFail("too_big")
            free = shutil.disk_usage(dest.parent).free / 2 ** 30
            if total and free - (total - have) / 2 ** 30 < self.g["reserves"]["ssd_gib"]: raise ActionFail("would_break_ssd_reserve")
            deadline = self.clock() + p.get("timeout_s", 3600)
            with open(part, "ab") as f:
                while True:
                    self.R.guard_stop()
                    if self.clock() > deadline: raise ActionFail("download_timeout")
                    try: ch = resp.read(1 << 20)
                    except sk.timeout: continue
                    if not ch: break
                    f.write(ch)
        got = sha256_file(part)
        if got != exp: part.unlink(); raise ActionFail("sha256_mismatch got=%s" % got[:12])
        os.replace(part, dest); return {"rc": 0, "sha256": got, "readback": {"bytes": dest.stat().st_size, "dest": p["dest"]}}

    def pip(self, *args, t=900):
        return run([self.g["pip_python"], "-m", "pip", "--disable-pip-version-check", *args], t)

    def h_pip_install(self, a):
        pk = a["params"]["packages"]; imports = a["params"].get("imports", []); names = [x.split("==")[0] for x in pk]
        ok_res, bad = self.reserves_ok(self.resources(), ("ram", "ssd"))
        if not ok_res: raise ActionFail("reserves:" + ",".join(bad))
        def freeze(): rc, out, _ = self.pip("freeze", t=120); return {l.split("==")[0].lower(): l for l in out.splitlines() if "==" in l}
        before = freeze(); chk0 = set(self.pip("check", t=120)[1].splitlines())
        if all(before.get(n.lower(), "").lower() == p.lower() for n, p in zip(names, pk)): return {"rc": 0, "sha256": sha_bytes("\n".join(sorted(pk)).encode()), "readback": {"already": True}}
        cons = ["-c", self.g["pip_constraints"]] if os.path.exists(self.g["pip_constraints"]) else []
        rc, out, err = self.pip("install", *cons, *pk); self.R.guard_stop()
        newchk = set(self.pip("check", t=120)[1].splitlines()) - chk0
        fail = None
        if rc != 0: fail = "pip_rc=%s %s" % (rc, err[-150:])
        elif newchk: fail = "new_conflicts:%s" % "; ".join(sorted(newchk))[:200]
        else:
            for m in imports:
                if not re.fullmatch(r"[A-Za-z0-9_.]+", m): fail = "bad_import_name"; break
                if run([self.g["pip_python"], "-c", "import " + m], 60)[0] != 0: fail = "import_failed:" + m; break
        if fail:
            for n in names:  # откат
                if n.lower() in before: self.pip("install", "--no-deps", before[n.lower()])
                else: self.pip("uninstall", "-y", n, t=120)
            raise ActionFail("rolled_back:" + fail)
        after = freeze(); line = "\n".join(sorted(after.get(n.lower(), n + "=?") for n in names))
        return {"rc": 0, "sha256": sha_bytes(line.encode()), "readback": {"installed": line.splitlines()}}

    # ---- карантин / удаление холодных весов ----
    def open_files_under(self, path):
        pre = os.path.realpath(path) + os.sep; hits = []
        for d in PROC.iterdir():
            if d.name.isdigit():
                try:
                    for fd in (d / "fd").iterdir():
                        try:
                            t = os.readlink(fd)
                            if (t + os.sep).startswith(pre) or t == pre[:-1]: hits.append(int(d.name)); break
                        except OSError: pass
                except OSError: pass
        return hits

    def live_refs(self, rel):
        import glob
        refs = []; ex = self.g["live_config_exclude"]
        for gl in self.g["live_config_globs"]:
            for f in glob.glob(gl if os.path.isabs(gl) else str(self.root / gl)):
                if any(x in f for x in ex): continue
                try:
                    if rel in open(f, errors="replace").read(): refs.append(f)
                except OSError: pass
        return refs

    def probes(self):
        out = []
        for p in self.g["purge_live_probes"]:
            c, _ = http_code(p["url"], 4); out.append({"name": p["name"], "code": c, "ok": c == p["expect"]})
        return out

    def manifest(self, path):
        items = []
        for dp, _, fns in os.walk(path):
            for f in sorted(fns):
                fp = os.path.join(dp, f)
                try: items.append("%s\t%d" % (os.path.relpath(fp, path), os.lstat(fp).st_size))
                except OSError: pass
        return sha_bytes("\n".join(sorted(items)).encode()), len(items)

    def qstate(self):
        try: return json.loads((self.d / "quarantine.json").read_text())
        except Exception: return {}

    def qsave(self, q):
        t = self.d / "quarantine.json.tmp"; t.write_text(json.dumps(q, ensure_ascii=False, indent=1)); os.replace(t, self.d / "quarantine.json")

    def h_quarantine(self, a):
        rel = os.path.relpath(os.path.realpath(a["params"]["path"] if os.path.isabs(a["params"]["path"]) else str(self.root / a["params"]["path"])), str(self.root))
        src = self.root / rel
        if not src.exists(): raise ActionFail("path_missing")
        if self.chat_busy(): raise ActionFail("chat_busy_deferred")
        hits = self.open_files_under(src)
        if hits: raise ActionFail("open_files_pids:%s" % hits[:5])
        refs = self.live_refs(rel)
        if refs: raise ActionFail("live_refs:%s" % refs[:3])
        pre = self.probes()
        if not all(x["ok"] for x in pre): raise ActionFail("live_probes_down_before:%s" % [x["name"] for x in pre if not x["ok"]])
        msha, n = self.manifest(src); qdir = self.root / "_to_delete_autopilot" / time.strftime("%Y%m%d", time.gmtime(self.clock())); qdir.mkdir(parents=True, exist_ok=True)
        dst = qdir / rel.replace(os.sep, "__"); self.R.guard_stop(); os.rename(src, dst)
        post = self.probes()
        if not all(x["ok"] for x in post):
            os.rename(dst, src); raise ActionFail("rollback_probes:%s" % [x["name"] for x in post if not x["ok"]])
        q = self.qstate(); q[rel] = {"qpath": str(dst), "ts": int(self.clock()), "manifest_sha": msha, "files": n, "purged": False}; self.qsave(q)
        return {"rc": 0, "sha256": msha, "readback": {"quarantined": rel, "to": str(dst), "files": n, "hold_hours": self.g["purge_hold_hours"]}}

    def h_purge(self, a):
        rel = a["params"]["path"]; q = self.qstate(); e = q.get(rel)
        if not e or e.get("purged"): raise ActionFail("not_in_quarantine")
        if self.clock() < e["ts"] + self.g["purge_hold_hours"] * 3600: raise ActionFail("hold_not_elapsed")
        qp = pathlib.Path(e["qpath"])
        if not qp.exists(): raise ActionFail("qpath_missing")
        if self.manifest(qp)[0] != e["manifest_sha"]: raise ActionFail("manifest_changed")
        if self.live_refs(rel) or self.open_files_under(qp): raise ActionFail("refs_or_open_files")
        if not all(x["ok"] for x in self.probes()): raise ActionFail("live_probes_down")
        self.R.guard_stop(); shutil.rmtree(qp); e["purged"] = True; e["purged_ts"] = int(self.clock()); self.qsave(q)
        if qp.exists(): raise ActionFail("still_exists")
        return {"rc": 0, "sha256": e["manifest_sha"], "readback": {"purged": rel, "exists": False}}

    # ---- воркеры роя ----
    def read_workers(self):
        conf = pathlib.Path(self.g["workers"]["conf"])
        try: m = re.search(self.g["workers"]["env"] + r'="?(\d+)', conf.read_text()); return int(m.group(1)) if m else None
        except OSError: return None

    def h_set_workers(self, a):
        w = self.g["workers"]; n = max(w["min"], min(w["max"], int(a["params"]["workers"]))); prog = a["params"]["program"]
        conf = pathlib.Path(w["conf"]); txt = conf.read_text(); bak = self.root / "swap/conf_backup" / ("%s.bak_ap_%d" % (conf.name, self.clock()))
        bak.parent.mkdir(parents=True, exist_ok=True); bak.write_text(txt); env = '%s="%d"' % (w["env"], n)
        if re.search(w["env"] + r'="?\d+"?', txt): new = re.sub(w["env"] + r'="?\d+"?', env, txt)
        elif re.search(r"^environment=", txt, re.M): new = re.sub(r"^environment=", "environment=" + env + ",", txt, count=1, flags=re.M)
        else: new = txt.rstrip("\n") + "\nenvironment=" + env + "\n"
        self.R.guard_stop(); conf.write_text(new); run([SUPCTL, "reread"], 30); run([SUPCTL, "update", prog], 60); self.sleep(10)
        st, raw = self.sup_state(prog)
        if st != "RUNNING" or self.read_workers() != n:
            conf.write_text(txt); run([SUPCTL, "reread"], 30); run([SUPCTL, "update", prog], 60); raise ActionFail("rolled_back_workers:" + raw[:80])
        self.last_workers_change = self.clock(); return {"rc": 0, "sha256": sha_bytes(("%s=%d" % (w["env"], n)).encode()), "readback": {"workers": n, "status": raw[:100]}}

    def h_fix_blocker(self, a):
        p = a["params"]
        ok0, rb0, s0 = self.verify_spec(p["check"])  # check: уже исправлено?
        if ok0: return {"rc": 0, "sha256": s0 or sha_bytes(jdump(rb0).encode()), "readback": {"already_resolved": rb0}}
        fix = dict(p["fix"]); fix["id"] = a["id"] + ":fix"
        st = self.act(fix)
        if st not in ("DONE", "SKIP_DONE"): raise ActionFail("fix_status:" + st)
        ok1, rb1, s1 = self.verify_spec(p["check"])
        if not ok1: raise ActionFail("blocker_not_resolved:%s" % jdump(rb1)[:160])
        return {"rc": 0, "sha256": s1 or sha_bytes(jdump(rb1).encode()), "readback": {"resolved": rb1}}

    # ---------- цикл ----------
    def load_plan(self):
        try: return json.loads((self.d / "plan.json").read_text())
        except FileNotFoundError: return []
        except ValueError: self.led("plan.json", "plan", "FAILED", None, "plan_unreadable"); return []

    def auto_actions(self, res):
        acts = []; hour = time.strftime("%Y%m%d%H", time.gmtime(self.clock()))
        if self.cycle % 10 == 1: acts.append({"id": "health:%d" % self.cycle, "kind": "health", "params": {}, "repeat": True})
        for prog in self.g["restart_allow"] + self.g["guard_programs"]:
            st, _ = self.sup_state(prog) if self.cycle % 5 == 1 else ("SKIP", "")
            if st in ("STOPPED", "FATAL", "EXITED", "BACKOFF"): acts.append({"id": "restart:%s:%s" % (prog, hour), "kind": "restart_service", "params": {"program": prog}})
        return acts

    def balance(self, res):
        """Нагрузка 90–95 % только реальной работой: подаём задачи при нехватке, меняем число воркеров в рамках резервов."""
        acts = []; u = self.g["util_target_pct"]; sc = {}
        try: sc = json.loads((self.root / "state/nox_subagents/scaler.status.json").read_text())
        except Exception: pass
        rw = (sc.get("utilization_control") or {}).get("ready_work"); cpu = res.get("cpu_pct"); f = self.g["feed"]
        if rw is not None and rw < f["min_ready"]:
            deficit = max(0.0, (u[0] - (cpu or 0)) / u[0]); n = int(f["n_min"] + deficit * (f["n_max"] - f["n_min"]))
            acts.append({"id": "feed:%d" % self.cycle, "kind": "feed", "params": {"n": n, "min_ready": f["min_ready"]}, "repeat": True})
        w = self.g["workers"]; cur = self.read_workers()
        if cur is not None and cpu is not None and self.clock() - self.last_workers_change >= w["cooldown_s"]:
            okr, bad = self.reserves_ok(res, ("ram", "ssd", "vram", "temp"))
            prog = self.g["worker_programs"][0]
            if (cpu > u[1] or not okr) and cur > w["min"]:
                acts.append({"id": "workers:down:%d" % self.cycle, "kind": "set_workers", "params": {"program": prog, "workers": cur - w["step"]}, "repeat": True})
            elif cpu < u[0] and rw not in (None, 0) and okr and cur < w["max"] and not self.chat_busy():
                acts.append({"id": "workers:up:%d" % self.cycle, "kind": "set_workers", "params": {"program": prog, "workers": cur + w["step"]}, "repeat": True})
        return acts

    def purge_due(self):
        acts = []
        for rel, e in self.qstate().items():
            if not e.get("purged") and self.clock() >= e["ts"] + self.g["purge_hold_hours"] * 3600:
                acts.append({"id": "purge:%s" % rel, "kind": "purge", "params": {"path": rel}})
        return acts

    def write_status(self, extra):
        s = {"ts": int(self.clock()), "pid": os.getpid(), "host": socket.gethostname(), "state": self.state, "cycle": self.cycle, "consecutive_failures": self.cons_fail,
             "pause_until": self.pause_until, "gates_sha": self.R.sha, "recent": self.recent[-10:], **extra}
        t = self.d / "status.json.tmp"; t.write_text(json.dumps(s, ensure_ascii=False, indent=1)); os.replace(t, self.d / "status.json")

    def report(self, day=None):
        day = day or time.strftime("%Y%m%d", time.gmtime(self.clock())); rows = [r for r in self.ledger_rows() if time.strftime("%Y%m%d", time.gmtime(r["ts"])) == day]
        cnt = {}
        for r in rows: cnt[r["status"]] = cnt.get(r["status"], 0) + 1
        lines = ["# Отчёт автопилота %s" % day, "", "Действий в ledger: %d. %s" % (len(rows), ", ".join("%s=%d" % kv for kv in sorted(cnt.items()))), "", "## DONE (с receipt)"]
        lines += ["- `%s` %s sha256=%s" % (r["id"], r["kind"], (r["receipt"] or {}).get("sha256", "")[:16]) for r in rows if r["status"] == "DONE"][:100]
        lines += ["", "## HOLD_UNKNOWN / FAILED"] + ["- `%s` %s: %s" % (r["id"], r["status"], r["note"]) for r in rows if r["status"] in ("HOLD_UNKNOWN", "FAILED")][:100]
        lines += ["", "## OWNER_QUEUE"] + ["- `%s` %s" % (r["id"], r["note"]) for r in rows if r["status"] == "OWNER_QUEUE"]
        (self.d / "reports").mkdir(exist_ok=True); p = self.d / "reports" / (day + ".md"); p.write_text("\n".join(lines) + "\n"); return p

    def step(self):
        """Один цикл. Возвращает состояние. Исключения Halt наружу = остановка (STOP временная, гейты — навсегда)."""
        self.cycle += 1
        try: self.R.verify()
        except Halt as h: self.state = "HALTED_GATES"; self.write_status({"why": h.why}); raise
        if self.R.stop_active(): self.state = "HALTED_STOP"; self.write_status({"why": "STOP"}); return self.state
        if self.clock() < self.pause_until: self.state = "PAUSED"; self.write_status({}); return self.state
        self.state = "RUNNING"; res = self.resources(); done = []
        day = time.strftime("%Y%m%d", time.gmtime(self.clock()))
        if self.last_report_day not in (None, day): self.report(self.last_report_day)
        self.last_report_day = day
        try:
            acts = []
            for p in self.load_plan():
                if not (isinstance(p, dict) and p.get("id") and p.get("kind")): continue
                if p.get("gate", "AUTO") != "AUTO": self.owner_queue(p, "gate=%s" % p.get("gate")); continue
                acts.append(p)
            acts = self.auto_actions(res) + self.balance(res) + self.purge_due() + acts
            heavy = 0
            for a in acts:
                if a["kind"] in ("download", "pip_install", "quarantine") and not a.get("light"):
                    if heavy >= 1: continue  # не более одного тяжёлого за цикл
                    ok, bad = self.reserves_ok(res, ("ram", "ssd", "temp"))
                    if not ok: continue
                    if self.chat_busy() and a["kind"] == "quarantine": continue
                    heavy += 1
                st = self.act(a); done.append((a["id"], st))
                if self.cons_fail >= self.g["max_consecutive_failures"]:
                    self.pause_until = self.clock() + self.g["pause_s"]; self.led("autopilot", "pause", "PAUSED", None, "consecutive_failures=%d" % self.cons_fail); self.cons_fail = 0
                    self.state = "PAUSED"; break
        except Halt as h:
            if h.why == "STOP": self.state = "HALTED_STOP"
            else: self.state = "HALTED_GATES"; self.write_status({"why": h.why}); raise
        self.write_status({"resources": res, "actions": done[-15:]}); return self.state


def main(argv):
    if not argv: argv = ["status"]
    if argv[0] == "status":
        p = ROOT / "state/autopilot/status.json"; print(p.read_text() if p.exists() else '{"state":"NOT_RUNNING"}'); return 0
    ap_lock = open(ROOT / "state/autopilot/lock", "w") if (ROOT / "state/autopilot").is_dir() else None
    if ap_lock is None: (ROOT / "state/autopilot").mkdir(parents=True, exist_ok=True); ap_lock = open(ROOT / "state/autopilot/lock", "w")
    try: fcntl.flock(ap_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError: print("второй экземпляр — выход"); return 5
    try: ap = Autopilot()
    except Halt as h: print("HALT", h.why); return 4
    if argv[0] == "report": print(ap.report()); return 0
    while True:
        try: st = ap.step()
        except Halt as h: print("HALT", h.why, flush=True); return 4
        except Exception as e: print("cycle error", repr(e), flush=True); st = "ERROR"
        if argv[0] == "once": print(st); return 0
        time.sleep(1.0 if st == "HALTED_STOP" else ap.g["cycle_s"])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
