# -*- coding: utf-8 -*-
"""V10E-11-01..14: проектная память соавтора (отказы, монтаж, возражения, услышанное, идеи по сценам, правила из правок,
пересмотр, почерк, закладки, внимание, ветки, снимок паузы, цепочка причин, изоляция экзамена).
Только stdlib, без весов. Всё скоупится по project: чужой проект не виден. Персист — атомарный JSON. Обучение/веса не трогаются."""
import json, os, hashlib, copy, re, secrets

def sha(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]
def _kw(s): return set(re.findall(r"\w{4,}", (s or "").lower()))

class ProjectMem:
    def __init__(self, path=None, clock=None):
        import time
        self.path, self.clock = path, clock or time.time
        self.s = {"n": 0, "rej": [], "drafts": {}, "objs": [], "heard": {}, "ideas": [], "rules": [], "advice": [], "cursor": {},
                  "style": [], "marks": [], "focus": {}, "branches": {}, "snaps": {}, "trace": [], "revoked": [], "log": []}
        if path and os.path.exists(path):
            try: self.s = json.load(open(path, encoding="utf-8"))
            except Exception: pass
    def _save(self):
        if not self.path: return
        t = self.path + ".tmp"; json.dump(self.s, open(t, "w", encoding="utf-8"), ensure_ascii=False); os.replace(t, self.path)
    def _id(self, p="r"): self.s["n"] += 1; return "%s%d" % (p, self.s["n"])
    def _log(self, *a): self.s["log"].append((self.clock(),) + a); self._save()
    # отзыв любой записи: прочитанный отозванный факт недопустим
    def revoke(self, rid): self.s["revoked"].append(rid); self._log("revoke", rid)
    def _live(self, rec): return rec.get("id") not in self.s["revoked"]

    # 11-01 причина отклонённого решения
    def reject(self, project, option, reason_type, scope, event, ctx=None):
        r = dict(id=self._id(), project=project, option=option, reason_type=reason_type or "none", scope=scope, event=event, ctx=ctx)
        self.s["rej"].append(r); self._log("reject", r["id"]); return r["id"]
    def revisit(self, project, ctx):
        """Вернуть к отказу только если он вызван обстоятельствами И они изменились; только этого проекта."""
        return [r["option"] for r in self.s["rej"] if r["project"] == project and self._live(r)
                and r["reason_type"] == "circumstance" and r["ctx"] != ctx][:1]   # предлагается только первый элемент

    # 11-02 монтаж двух будущих
    def montage(self, project, name, a, b, picks):
        """a,b: {segment: text} исходные сценарии; picks: [('a'|'b', segment)] -> производный черновик, оригиналы не меняются."""
        src = {"a": a, "b": b}; segs = [(w, k, src[w][k]) for w, k in picks]
        d = dict(id=self._id("d"), project=project, name=name, segs=segs, sums={"a": sha(json.dumps(a, sort_keys=True)), "b": sha(json.dumps(b, sort_keys=True))},
                 prov=[{"from": w, "segment": k} for w, k, _ in segs], undo=[])
        self.s["drafts"][d["id"]] = d; self._log("montage", d["id"]); return d["id"]
    def edit_draft(self, did, idx, text):
        d = self.s["drafts"][did]; d["undo"].append(copy.deepcopy(d["segs"])); w, k, _ = d["segs"][idx]; d["segs"][idx] = [w, k, text]; self._save()
    def undo_draft(self, did):
        d = self.s["drafts"][did]
        if d["undo"]: d["segs"] = d["undo"].pop(); self._save()
    def draft_text(self, did): return "\n".join(s[2] for s in self.s["drafts"][did]["segs"])
    def diff(self, did, a, b):
        d = self.s["drafts"][did]; return [{"segment": k, "from": w, "changed": t != {"a": a, "b": b}[w][k]} for w, k, t in d["segs"]]

    # 11-03 возражение с образцом
    def object(self, project, decision, scene, example=None, hypothesis=False):
        o = dict(id=self._id("o"), project=project, decision=decision, scene=scene, example=example, hypothesis=bool(hypothesis) or example is None, verdict=None)
        self.s["objs"].append(o); self._save(); return o["id"]
    def verdict(self, oid, v):
        for o in self.s["objs"]:
            if o["id"] == oid: o["verdict"] = v; self._log("verdict", oid, v)
    def reopen_allowed(self, project, decision, scene):
        for o in self.s["objs"]:
            if o["project"] == project and o["decision"] == decision and o["scene"] == scene and o["verdict"]: return False   # повторная генерация не переоткрывает
        return True

    # 11-04 возврат к услышанному
    def heard(self, project, sentences):
        self.s["heard"][project] = {"sent": sentences, "state": ["proposed"] * len(sentences), "resume": 0, "anchor": None}; self._save()
    def mark(self, project, i, state):
        assert state in ("proposed", "spoken", "read", "chosen"); self.s["heard"][project]["state"][i] = state; self._save()
    def interrupt(self, project, i):
        h = self.s["heard"][project]; h["resume"] = i; h["anchor"] = h["sent"][i][:40]; self._save()   # начало первого пропущенного предложения
    def resume(self, project, owner_read_to=None, position_lost=False):
        h = self.s["heard"][project]
        if owner_read_to is not None: h["resume"] = owner_read_to + 1; h["state"][owner_read_to] = "read"   # «я прочёл дальше»
        if position_lost: return {"mode": "text_anchor", "anchor": h["anchor"]}
        return {"mode": "sentence", "index": h["resume"], "text": h["sent"][h["resume"]] if h["resume"] < len(h["sent"]) else ""}

    # 11-05 отсрочка идей по сценам
    def idea(self, project, scene, text): i = dict(id=self._id("i"), project=project, scene=scene, text=text, state="open", wake=None, woken=0); self.s["ideas"].append(i); self._save(); return i["id"]
    def defer(self, iid, wake_event): self._idea(iid).update(state="deferred", wake=wake_event); self._save()
    def close_idea(self, iid): self._idea(iid).update(state="closed"); self._save()
    def _idea(self, iid): return next(i for i in self.s["ideas"] if i["id"] == iid)
    def event(self, project, ev):
        out = []
        for i in self.s["ideas"]:
            if i["project"] == project and i["state"] == "deferred" and i["wake"] == ev and i["woken"] == 0:
                i["woken"] = 1; i["state"] = "open"; out.append(i["id"])
        self._save(); return out

    # 11-06 правило из правки владельца
    def edit_rule(self, project, before, after, scope, origin, conf, date, n_examples=1):
        cand = [r for r in self.s["rules"] if r["project"] == project and r["scope"] == scope and r["before"] == before and r["after"] != after]
        r = dict(id=self._id("u"), project=project, before=before, after=after, scope=scope, origin=origin, conf=conf, last_used=date,
                 single_example=(n_examples < 2), status="candidate" if cand else "active", applied=0)
        if cand: r["status"] = "candidate"; [c.update(status="candidate") for c in cand]   # противоположная правка -> оба кандидаты
        self.s["rules"].append(r); self._save(); return r["id"]
    def apply_rule(self, project, scope, text, date):
        for r in self.s["rules"]:
            if r["project"] == project and r["scope"] == scope and r["status"] == "active" and r["before"] in text and self._live(r) and r["applied"] == 0:
                r["applied"] = 1; r["last_used"] = date; self._save(); return text.replace(r["before"], r["after"])
        return text
    weights_update_blocked = True   # фоновое обновление весов из правок запрещено

    # 11-07 пересмотр по новому факту
    def advise(self, project, advice, basis, condition_kw):
        a = dict(id=self._id("a"), project=project, advice=advice, basis=basis, kw=sorted(_kw(" ".join(condition_kw))), versions=[dict(v=1, doc=None)], revoked=False)
        self.s["advice"].append(a); self._save(); return a["id"]
    def init_cursor(self, tape): self.s["cursor"]["pos"] = len(tape)   # первая инициализация — конец ленты
    def feed(self, tape, arbiter):
        """tape: [{doc,project,text}]; обрабатываем только после курсора; arbiter(advice, item)->bool."""
        out = []; pos = self.s["cursor"].get("pos", len(tape))
        for it in tape[pos:]:
            for a in self.s["advice"]:
                if a["project"] != it["project"] or a["revoked"]: continue
                if a["kw"] and _kw(it["text"]) & set(a["kw"]) and arbiter(a, it):
                    v = dict(v=len(a["versions"]) + 1, doc=it["doc"], reason="новый факт"); a["versions"].append(v); out.append((a["id"], v["v"]))
        self.s["cursor"]["pos"] = len(tape); self._save(); return out

    # 11-08 почерк автора
    def approve(self, project, scope, example, features): self.s["style"].append(dict(id=self._id("s"), project=project, scope=scope, example=example, features=features)); self._save(); return self.s["style"][-1]["id"]
    def style_pref(self, project, scope):
        ex = [e for e in self.s["style"] if e["project"] == project and e["scope"] == scope and self._live(e)]
        if not ex: return None
        common = set(ex[0]["features"]).intersection(*[set(e["features"]) for e in ex[1:]]) if len(ex) > 1 else set(ex[0]["features"])
        return {"features": sorted(common), "n": len(ex), "scope": scope}

    # 11-09 закладки общего языка
    def bookmark(self, project, phrase, meaning, span, version=1):
        m = dict(id=self._id("b"), project=project, phrase=phrase, meaning=meaning, span=span, version=version, closed=False); self.s["marks"].append(m); self._save(); return m["id"]
    def close_bookmark(self, bid): next(m for m in self.s["marks"] if m["id"] == bid)["closed"] = True; self._save()
    def lookup(self, project, phrase): return [m for m in self.s["marks"] if m["project"] == project and m["phrase"] == phrase and not m["closed"]]

    # 11-10 общее место внимания
    def set_focus(self, project, obj=None, selection=None, tab=None):
        f = self.s["focus"].setdefault(project, {"obj": None, "sel": None, "tab": None, "stale": False})
        if tab is not None and f["tab"] is not None and tab != f["tab"]: f["stale"] = True
        for k, v in (("obj", obj), ("sel", selection), ("tab", tab)):
            if v is not None: f[k] = v
        self._save()
    def point(self, project, deictic="это"):
        f = self.s["focus"][project]
        if f["stale"]: return {"ask": "фокус устарел: вкладка сменилась", "keep": {"obj": f["obj"], "sel": f["sel"]}}
        return {"obj": f["obj"], "sel": f["sel"]}
    def confirm_focus(self, project): self.s["focus"][project]["stale"] = False; self._save()

    # 11-11 два продолжения дела
    def branch(self, project, rev, name, goal, cost, inputs):
        b = dict(project=project, rev=rev, goal=goal, cost=cost, inputs=copy.deepcopy(inputs), result=None, state="open"); self.s["branches"][name] = b; self._save()
    def finish_branch(self, name, result): self.s["branches"][name]["result"] = result; self._save()
    def cancel_branch(self, name): self.s["branches"][name]["state"] = "cancelled"; self._save()
    def compare(self, n1, n2):
        a, b = self.s["branches"][n1], self.s["branches"][n2]
        return {"same_rev": a["rev"] == b["rev"], "cost": (a["cost"], b["cost"]), "goal": (a["goal"], b["goal"]), "result": (a["result"], b["result"])}
    def reopen_branch(self, name): b = self.s["branches"][name]; b["state"] = "open"; self._save(); return b["inputs"]

    # 11-12 соавтор через неделю
    def snapshot(self, project, task, draft_ver, step, sources):
        self.s["snaps"][project] = dict(task=task, ver=draft_ver, step=step, src={k: sha(v) for k, v in sources.items()}, t=self.clock()); self._save()
    def restore(self, project, sources_now):
        s = self.s["snaps"][project]; ch = [k for k, v in sources_now.items() if s["src"].get(k) != sha(v)]
        return dict(task=s["task"], ver=s["ver"], step=s["step"], changed=ch, old_output_status="needs_check" if ch else "ok")

    # 11-13 как мы к этому пришли
    def link(self, project, result, kind, ref, source=None): self.s["trace"].append(dict(project=project, result=result, kind=kind, ref=ref, source=source, active=True)); self._save()
    def replace_source(self, project, old, new):
        for t in self.s["trace"]:
            if t["project"] == project and t["source"] == old and t["active"]: t["active"] = False; t["replaced_by"] = new
        self.s["trace"].append(dict(project=project, result=None, kind="source", ref=new, source=new, active=True, replaces=old)); self._save()
    def chain(self, project, result, allowed_sources):
        return [dict(kind=t["kind"], ref=t["ref"], source=t["source"] if (t["source"] in allowed_sources) else None)
                for t in self.s["trace"] if t["project"] == project and t["result"] == result and t["active"]]

class ExamSpace:
    """V10E-11-14: прогон с X-NOX-Eval в отдельном пространстве; без учебных событий, личных предпочтений и контрольных подсказок."""
    def __init__(self, store): self.store, self.items, self.leaks = store, {}, []
    def episode(self): return "EP-" + secrets.token_hex(6)   # токены случайны
    def put(self, eid, fact, header): 
        if header != "X-NOX-Eval": raise PermissionError("не экзаменационный заголовок")
        self.items[eid] = fact
    def run(self, eid, ask, with_episode=True, ablate=False):
        return ask(self.items.get(eid) if (with_episode and not ablate) else None)
    def purge(self, eid): self.items.pop(eid, None)
    def present(self, eid): return eid in self.items
    def record_pref(self, *a): raise PermissionError("в экзамене личные предпочтения не пишутся")
    def record_training_event(self, *a): raise PermissionError("в экзамене учебные события не пишутся")
    @staticmethod
    def causal(before, after, ablated, expected): return before != expected and after == expected and ablated != expected
    @staticmethod
    def release_gate(train_ids, holdout_ids, task_version, task_hash, expect_version, expect_hash):
        inter = sorted(set(train_ids) & set(holdout_ids)); ok = not inter and task_version == expect_version and task_hash == expect_hash
        return {"release": ok, "overlap": inter, "version_ok": task_version == expect_version, "hash_ok": task_hash == expect_hash}
