# -*- coding: utf-8 -*-
"""Юр-студия, расширение (канон): V10E-06-01..07, UC N12-08, C10G-UDWPSMNX8FK2-{C6R6BZ,ACOGN4,1BID624}. Только логика; тексты норм = HOLD (корпус).
Инструмент подготовки для адвоката, не консультация. Тексты статей НЕ выдумываются: ветка права называется условной, пока норма не подтверждена корпусом."""
import datetime as dt, hashlib, json, re, statistics, time
from common import ban, hold, trace
D = lambda s: dt.date.fromisoformat(s) if isinstance(s, str) else s

# ===== 06-01: domain_registry + активация по запросу =====
REQUIRED = ("domain_id", "route", "version", "jurisdictions", "models", "corpus_manifest", "templates", "roles", "ttl_s", "profile", "ready_criterion")
STUDIOS = ("legal", "writer", "photo", "video", "voice", "engineering")
class DomainRegistry:
    def __init__(s, now=time.time): s.d = {}; s.now = now; s.leases = {}; s.loaded = {}; s.loads = 0
    def register(s, e):
        miss = [k for k in REQUIRED if k not in e]
        if miss: return hold("манифест битый: нет %s" % ",".join(miss), domain_id=e.get("domain_id"), degraded=True)
        s.d[e["domain_id"]] = e; return dict(status="OK")
    def ready(s, dom, available_models):
        e = s.d.get(dom)
        if not e: return dict(ready=False, degraded=True, reason="нет в реестре")
        bad = [m for m in e["models"] if available_models.get(m["name"]) != m["sha"]]
        if bad: return dict(ready=False, degraded=True, reason="модель несовместима/нет: " + ",".join(m["name"] for m in bad))
        return dict(ready=True, degraded=False)
    def open_tab(s, dom, case, tab, models):
        """Две вкладки одного дела -> одна загрузка модели. Закрытие вкладки при активной задаче не снимает аренду."""
        r = s.ready(dom, models)
        if not r["ready"]: return r
        k = (dom, case); L = s.leases.setdefault(k, dict(tabs=set(), tasks=0, last=s.now()))
        if dom not in s.loaded: s.loaded[dom] = True; s.loads += 1
        L["tabs"].add(tab); L["last"] = s.now(); return dict(ready=True, loads=s.loads)
    def task(s, dom, case, delta):
        L = s.leases[(dom, case)]; L["tasks"] += delta; L["last"] = s.now()
    def close_tab(s, dom, case, tab): s.leases[(dom, case)]["tabs"].discard(tab); return s.leases[(dom, case)]["tasks"] > 0
    def sweep(s):
        freed = []
        for (dom, case), L in list(s.leases.items()):
            if not L["tabs"] and L["tasks"] == 0 and s.now() - L["last"] >= s.d[dom]["ttl_s"]: del s.leases[(dom, case)]; freed.append((dom, case))
        for dom in list(s.loaded):
            if not any(k[0] == dom for k in s.leases) and freed: s.loaded.pop(dom)
        return freed

# ===== 06-02: паспорт дела, изоляция =====
UNKNOWN = "неизвестно"
class CaseStore:
    FIELDS = ("country", "territory", "organ", "procedure", "stage", "lang", "event_date", "filing_date", "formalization_date", "assessment_date", "goal", "allowed_actions")
    def __init__(s): s.cases = {}; s.docs = {}; s.revoked = set(); s.queue = []; s.log = []
    def open(s, case_id, **kw):
        s.cases[case_id] = {k: kw.get(k, UNKNOWN) for k in s.FIELDS}; s.docs[case_id] = []; return s.cases[case_id]
    def add_doc(s, case_id, name, text, issue_dates=None):
        """Один документ может относиться к разным вопросам с разными датами (issue_dates: вопрос->дата)."""
        s.docs[case_id].append(dict(name=name, text=text, issues=issue_dates or {}, sha=hashlib.sha1(text.encode()).hexdigest()[:10]))
    def search(s, case_id, q):
        s.log.append(dict(op="search", case=case_id, q_sha=hashlib.sha1(q.encode()).hexdigest()[:8]))     # в журнале только ID/хеши
        if case_id in s.revoked: return hold("доступ отозван", case=case_id)
        return [d for d in s.docs[case_id] if q.lower() in d["text"].lower()]
    def enqueue(s, case_id, job): s.queue.append((case_id, job))
    def deliver(s):
        out = []
        for c, j in s.queue:
            out.append(hold("доступ отозван после постановки в очередь", case=c) if c in s.revoked else dict(status="OK", case=c, job=j))
        s.queue = []; return out
    def export(s, case_id):
        if case_id in s.revoked: return hold("доступ отозван")
        others = [d["text"] for c, ds in s.docs.items() if c != case_id for d in ds]
        return dict(status="OK", docs=[d["name"] for d in s.docs[case_id]], foreign_leak=any(d["text"] in o for d in s.docs[case_id] for o in others if o != d["text"] and d["text"] in o))

# ===== 06-03: норма на дату + юрисдикцию (и UC N12-08) =====
class NormEngine:
    """acts: [{act_id, jurisdiction, org, kind, edition, published, in_force_from, in_force_to, official:bool, source, text, status:'official'|'consolidated'|'repealed', reprint_of}]"""
    def __init__(s, acts, cases=()): s.acts = acts; s.cases = list(cases)
    def pick(s, act_id, jurisdiction, on_date):
        d = D(on_date); c = [a for a in s.acts if a["act_id"] == act_id and a["jurisdiction"] == jurisdiction and not a.get("reprint_of")
                             and D(a["in_force_from"]) <= d and (not a.get("in_force_to") or d <= D(a["in_force_to"]))]
        if not c: return dict(status="UNCONFIRMED", label="источник не подтверждён", reason="нет редакции на дату %s в %s" % (d, jurisdiction))
        a = sorted(c, key=lambda x: D(x["in_force_from"]))[-1]
        if a.get("status") == "repealed" or not a.get("text"): return dict(status="UNCONFIRMED", label="источник не подтверждён", reason="отменён/нет абзаца", edition=a["edition"])
        return dict(status="OK", act_id=act_id, edition=a["edition"], source=a["source"], published=a["published"], in_force_from=a["in_force_from"], in_force_to=a.get("in_force_to"),
                    kind=a["kind"], org=a["org"], text_kind="official" if a["official"] else "consolidated_info", note=None if a["official"] else "информационный консолидированный текст; ссылаться на исходную публикацию")
    def reprints(s, act_id): return [a["source"] for a in s.acts if a["act_id"] == act_id and a.get("reprint_of")]
    def case_ref(s, name, court, on_date=None):
        m = [c for c in s.cases if c["name"] == name and c["court"] == court]
        if not m: return dict(status="UNCONFIRMED", label="источник не подтверждён")
        return dict(status="OK", ref_type="decision", **m[0])
    def only_source(s, act_id, reachable):
        return dict(status="UNCONFIRMED", label="источник не подтверждён") if not any(a["source"] in reachable for a in s.acts if a["act_id"] == act_id) else dict(status="OK")

# ===== 06-04: граф доказательств =====
KINDS = ("свидетельство_лица", "содержание_документа", "позиция_стороны", "вывод", "гипотеза")
NEG = re.compile(r"\b(не|нет|никогда|ни|no|nunca|jamás)\b", re.I); APPROX = re.compile(r"(примерно|около|приблизительно|aproximadamente|hacia|en torno)", re.I)
class EvidenceGraph:
    def __init__(s): s.claims = []; s.frag = {}
    def add_fragment(s, fid, file, rev, page=None, span=None, lang="ru", uncertainty=0.0, text=""):
        sha = hashlib.sha1(text.encode()).hexdigest()
        dup = [k for k, v in s.frag.items() if v["sha"] == sha]
        s.frag[fid] = dict(file=file, rev=rev, page=page, span=span, lang=lang, uncertainty=uncertainty, text=text, sha=sha, dup_of=dup[0] if dup else None); return s.frag[fid]
    def add_claim(s, cid, kind, text, frag_ids, value=None):
        assert kind in KINDS; f = [s.frag[i] for i in frag_ids]
        s.claims.append(dict(cid=cid, kind=kind, text=text, frags=frag_ids, negated=bool(NEG.search(text)), approx=bool(APPROX.search(text)), gap=not f or any(x["uncertainty"] > .5 for x in f), value=value))
        return s.claims[-1]
    def conflicts(s, key):
        v = [c for c in s.claims if c.get("value") and c["value"][0] == key]; vals = {c["value"][1] for c in v}
        return dict(conflict=len(vals) > 1, refs=[(c["cid"], c["frags"], c["value"][1]) for c in v]) 
    def render(s, cid):
        c = next(x for x in s.claims if x["cid"] == cid)
        if c["gap"]: return dict(text="[ПРОБЕЛ: фрагмент неразборчив/отсутствует]", gap=True)
        p = ("не: " if c["negated"] else "") + c["text"]; return dict(text=c["text"], negated=c["negated"], approx=c["approx"], open_source=c["frags"][0] if c["frags"] else None)

# ===== 06-05: критик / защитник / арбитр =====
def arbitrate(a, b, evidence, norms):
    """a,b = [{thesis, objection, source, falsifier}] независимо; evidence: {source: подтверждено?}; norms: {source: official?}.
    Арбитр сверяет возражение с доказательствами и нормой; сильное возражение и статус сохраняются. Если веса общие/проинформированы — независимость не засчитывается."""
    out = []; seen = {}
    for who, L in (("A", a), ("B", b)):
        for it in L:
            k = it["thesis"]; seen.setdefault(k, []).append((who, it))
    for th, items in seen.items():
        obj = [i for _, i in items if i.get("objection")]
        for who, i in items:
            src = i.get("source"); ok = bool(evidence.get(src)); official = bool(norms.get(src))
            if i.get("objection"): st = "сильное" if (official or ok) else "слабое"
            else: st = "тезис"
            out.append(dict(thesis=th, by=who, objection=i.get("objection"), source=src, status=st, official_exception=official and bool(i.get("objection")), falsifier=i.get("falsifier")))
    keep = [x for x in out if x["status"] == "сильное"]
    consensus_wrong = [t for t, it in seen.items() if len(it) == 2 and not any(evidence.get(i.get("source")) for _, i in it)]
    return dict(kept_objections=keep, consensus_unsupported=consensus_wrong, internal_hypotheses=[x for x in out if x["status"] == "слабое"], independence=dict(shared_weights=False))
def independence(w_a, w_b, informed=False): return dict(independent=not (w_a == w_b or informed), reason="общие веса" if w_a == w_b else "проинформирован" if informed else "")

# ===== 06-06: Испания / OAR — ветвь по дате формализации =====
CUT = dt.date(2026, 6, 12)
def oar_branch(formalization_date=None, filing_date=None, letter_date=None):
    """Ветвь права зависит от ДАТЫ ФОРМАЛИЗАЦИИ (не письма, не подачи) — условно по ст. 79(3) Рег. ЕС 2024/1348 (применение с 12.06.2026).
    ТЕКСТ СТАТЬИ в корпусе отсутствует -> ветвь возвращается как ГИПОТЕЗА с пометкой; адвокат сверяет по официальному тексту."""
    note = "текст ст.79(3) не в корпусе (HOLD): ветвь условная, сверить по DOUE/BOE"
    if formalization_date is None:
        return dict(status="CONDITIONAL", branches=[dict(if_="формализация до 2026-06-12", regime="прежний режим (Директива 2013/32/ЕС / Ley 12/2009)"), dict(if_="формализация с 2026-06-12", regime="Регламент ЕС 2024/1348")],
                    question="Какая дата формализации заявления (регистрации/ratificación в OAR)?", note=note)
    d = D(formalization_date); return dict(status="OK", regime="Регламент ЕС 2024/1348" if d >= CUT else "прежний режим (Директива 2013/32/ЕС / Ley 12/2009)", based_on="formalization_date", date=str(d), ignored=dict(letter=letter_date, filing=filing_date), note=note)
def country_info(region, period, source): return dict(region=region, period=period, source=source) if region and period and source else hold("COI без региона/периода/источника не принимается")
def case_chronology(facts):
    """facts: [{date, text, evidence:[], speaker:'user'|'doc'}] -> хронология, расхождения, один нейтральный вопрос."""
    ev = sorted(facts, key=lambda f: f["date"]); by = {}
    for f in ev: by.setdefault(f.get("topic", f["text"][:20]), set()).add(f["date"])
    diverge = {k: sorted(v) for k, v in by.items() if len(v) > 1}; unsupported = [f["text"] for f in ev if not f.get("evidence")]
    q = ("Какая из дат верна для «%s»: %s?" % (next(iter(diverge)), " или ".join(next(iter(diverge.values()))))) if diverge else ("Чем подтверждается: %s?" % unsupported[0] if unsupported else None)
    return dict(chronology=[(f["date"], f["text"], f["speaker"]) for f in ev], diverge=diverge, unsupported=unsupported, question=q)

# ===== 06-07: черновик, экспорт, исправление =====
def export_check(draft, lang, corpus_arts, attachments, other_case_pii=()):
    errs = []
    if lang == "es" and not re.search(r"\b(SOLICITO|SUPLICO)\b", draft): errs.append("нет просительной части (SOLICITO)")
    if lang == "ru" and not re.search(r"(прошу|просит)", draft, re.I): errs.append("нет просительной части")
    for m in re.finditer(r"(?:ст\.?|art(?:ículo|\.)?)\s*(\d+)", draft, re.I):
        if m.group(1) not in corpus_arts: errs.append("статья %s вне корпуса" % m.group(1))
    for a in re.findall(r"[Пп]риложение\s*(\d+)|[Aa]nexo\s*(\d+)", draft):
        n = a[0] or a[1]
        if n not in attachments: errs.append("приложение %s не в списке" % n)
    if not re.search(r"\d{1,2}[./]\d{1,2}[./]\d{4}|\d{4}-\d{2}-\d{2}", draft): errs.append("нет дат")
    errs += ["персональные данные другого дела: %s" % p for p in other_case_pii if p and p in draft]
    return dict(ok=not errs, errors=sorted(set(errs)))
class Exporter:
    """Один логический результат на версию; повтор — тот же результат; после правки даты пересчёт связанных норм."""
    def __init__(s): s.sent = {}; s.times = []
    def export(s, case_id, version, build):
        k = (case_id, version)
        if k in s.sent: return dict(s.sent[k], duplicate=True)
        t = time.perf_counter(); r = build(); s.times.append(time.perf_counter() - t); s.sent[k] = dict(r, case=case_id, version=version, result_id=hashlib.sha1(("%s%s" % k).encode()).hexdigest()[:8]); return s.sent[k]
    def p(s, q=.5):
        x = sorted(s.times); return x[min(len(x) - 1, int(round(q * (len(x) - 1))))] if x else None
def recompute_on_date_change(old_date, new_date, norm_engine, act_id, jur):
    a, b = norm_engine.pick(act_id, jur, old_date), norm_engine.pick(act_id, jur, new_date)
    return dict(changed=a.get("edition") != b.get("edition"), before=a.get("edition"), after=b.get("edition"))
