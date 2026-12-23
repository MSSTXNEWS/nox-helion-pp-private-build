#!/usr/bin/env python3
"""Генератор canon_config.jsonl из таблицы канона. Использование: canon_config.py КАНОН.md [выход.jsonl]
Требования — данные. Уровни проверки: exec (настоящие assert из шаблона ниже), desc (только описание словами),
class (только классификация). Шаблон привязывается к строке лишь по явному совпадению смысла в колонке интеграции."""
import collections, json, re, sys

def T(pattern, fn, spec, *asserts, imports=""):
    return (re.compile(pattern, re.I), fn, "Функция %s: %s" % (fn, spec), "from candidate import %s\n%s%s\n" % (fn, imports, "\n".join(asserts)))

TEMPLATES = [
 T(r"порог\w* 3/10/22", "reserves_ok", "аргументы vram, ram, ssd (ГиБ). True только если vram>=3, ram>=10, ssd>=22; None в любом — False.",
   "assert reserves_ok(3,10,22) is True", "assert reserves_ok(2.9,64,500) is False", "assert reserves_ok(8,9,500) is False", "assert reserves_ok(8,64,21) is False", "assert reserves_ok(None,64,500) is False"),
 T(r"prev_sha|цепочк\w+ хеш", "verify_chain", "аргумент records — список dict {seq, data, prev_sha}. prev_sha первой записи ''; дальше это sha256 hex от json.dumps предыдущей записи с sort_keys=True. seq растёт на 1. Вернуть True/False.",
   "def h(r): return hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()", "a={'seq':1,'data':'x','prev_sha':''}", "b={'seq':2,'data':'y','prev_sha':h(a)}", "assert verify_chain([]) is True", "assert verify_chain([a,b]) is True", "assert verify_chain([dict(a,data='z'),b]) is False", "assert verify_chain([a,dict(b,seq=3)]) is False", "assert verify_chain([b]) is False", imports="import hashlib, json\n"),
 T(r"effect_key = H\(", "effect_key", "аргументы task_id, revision, effect, scope. Вернуть sha256 hex от json.dumps списка этих четырёх значений.",
   "k=effect_key('t',1,'send','a')", "assert len(k)==64 and k==effect_key('t',1,'send','a')", "assert k!=effect_key('t',2,'send','a')", "assert k!=effect_key('t',1,'send','b')", "assert effect_key('a|b','c',1,1)!=effect_key('a','b|c',1,1)"),
 T(r"устаревшем epoch|epoch.{0,40}fence", "lease_valid", "аргументы lease_epoch, lease_fence, current_epoch, current_fence (int). True только при равенстве epoch и fence; None — False.",
   "assert lease_valid(2,5,2,5) is True", "assert lease_valid(1,5,2,5) is False", "assert lease_valid(2,4,2,5) is False", "assert lease_valid(None,5,2,5) is False"),
 T(r"\b(?:с|и) backoff", "backoff_delay", "аргументы attempt (с 0), base=1.0, cap=60.0. Вернуть min(cap, base*2**attempt); отрицательный attempt считать 0.",
   "assert backoff_delay(0)==1.0", "assert backoff_delay(3)==8.0", "assert backoff_delay(100)==60.0", "assert backoff_delay(-5)==1.0", "assert backoff_delay(2,base=5,cap=12)==12"),
 T(r"TTL 90|протухш", "is_stale", "аргументы ts, now, ttl=90 (секунды). True если ts не число или now-ts>ttl.",
   "assert is_stale(100,190) is False", "assert is_stale(100,191) is True", "assert is_stale(None,1) is True", "assert is_stale(100,120,ttl=10) is True"),
 T(r"размер и SHA256", "verify_blob", "аргументы data (bytes), size (int), sha256hex (str). True только если длина и sha256 совпали (регистр hex не важен).",
   "d=b'abc'; s=hashlib.sha256(d).hexdigest()", "assert verify_blob(d,3,s) is True", "assert verify_blob(d,3,s.upper()) is True", "assert verify_blob(d,4,s) is False", "assert verify_blob(b'abd',3,s) is False", imports="import hashlib\n"),
 T(r"повторный файл отбрасывается по SHA|дедуп\w*[^;]{0,40}по SHA", "dedup_blobs", "аргумент blobs — список bytes. Вернуть список без повторов по sha256, порядок первых вхождений сохранить.",
   "assert dedup_blobs([])==[]", "assert dedup_blobs([b'a',b'b',b'a'])==[b'a',b'b']", "assert dedup_blobs([b'',b''])==[b'']"),
 T(r"дубл\w+ ID\b", "duplicate_ids", "аргумент ids — список строк. Вернуть отсортированный список тех, что встречаются больше одного раза.",
   "assert duplicate_ids([])==[]", "assert duplicate_ids(['b','a','b','a','c'])==['a','b']", "assert duplicate_ids(['x'])==[]"),
 T(r"маскирован\w+ (PII|приват|телеметр)|redacted telemetry", "redact", "аргумент text. Заменить каждый email и каждую непрерывную последовательность из 9 и более цифр на '[СКРЫТО]', остальное не менять.",
   "assert redact('a@b.ru ok')=='[СКРЫТО] ok'", "assert redact('id 123456789')=='id [СКРЫТО]'", "assert redact('12345678')=='12345678'", "assert redact('')==''"),
 T(r"Brier", "brier_score", "аргументы probs (список чисел 0..1), outcomes (список 0/1) той же длины. Вернуть средний квадрат разности; пустые или разной длины — None.",
   "assert brier_score([1,0],[1,0])==0", "assert brier_score([0.5,0.5],[1,0])==0.25", "assert brier_score([],[]) is None", "assert brier_score([1],[1,0]) is None"),
 T(r"cooldown и лимит\w* попыток на отпечаток", "may_retry", "аргументы history (список ts прошлых попыток по отпечатку), now, cooldown=60, limit=3. True если попыток меньше limit и с последней прошло >=cooldown.",
   "assert may_retry([],0) is True", "assert may_retry([100],130) is False", "assert may_retry([100],160) is True", "assert may_retry([1,2,3],999) is False"),
 T(r"по возрасту ожидания", "pick_oldest", "аргумент queue — список dict {id, enqueued}. Вернуть id с наименьшим enqueued (при равенстве — первый); пустая очередь — None.",
   "assert pick_oldest([]) is None", "assert pick_oldest([{'id':'a','enqueued':5},{'id':'b','enqueued':1}])=='b'", "assert pick_oldest([{'id':'a','enqueued':1},{'id':'b','enqueued':1}])=='a'"),
 T(r"чат первым.*тест очеред|тест очереди приоритета", "admit", "аргументы tasks (список dict {id, kind}), limit (int). Сначала задачи kind=='chat', затем прочие, внутри группы порядок сохраняется; вернуть список id не длиннее limit.",
   "t=[{'id':1,'kind':'bg'},{'id':2,'kind':'chat'},{'id':3,'kind':'bg'}]", "assert admit(t,2)==[2,1]", "assert admit(t,9)==[2,1,3]", "assert admit(t,0)==[]"),
 T(r"падение vitality поднимает алерт", "vitality_alert", "аргументы value (0..100 или None), floor=40. True если value None, вне 0..100 или меньше floor.",
   "assert vitality_alert(80) is False", "assert vitality_alert(40) is False", "assert vitality_alert(39) is True", "assert vitality_alert(None) is True", "assert vitality_alert(101) is True"),
 T(r"лог не превышает лимит", "needs_rotation", "аргументы size, incoming, limit (байты). True если size+incoming>limit.",
   "assert needs_rotation(10,5,15) is False", "assert needs_rotation(10,6,15) is True", "assert needs_rotation(0,0,0) is False"),
 T(r"clamp и decay", "affect_step", "аргументы value, delta, decay (0..1). Вернуть value*decay+delta, ограничив отрезком [-1,1].",
   "assert affect_step(0.5,0,0.5)==0.25", "assert affect_step(0.9,0.9,1)==1", "assert affect_step(-0.9,-0.9,1)==-1", "assert affect_step(0,0,0.5)==0"),
 T(r"лимит размера precache", "precache_ok", "аргументы sizes (список байт), budget. True если сумма <= budget и все размеры >= 0.",
   "assert precache_ok([],0) is True", "assert precache_ok([5,5],10) is True", "assert precache_ok([5,6],10) is False", "assert precache_ok([-1],10) is False"),
 T(r"слияни\w+ дельт", "merge_deltas", "аргумент deltas — список dict {key, ts, value}. Для каждого key оставить value с наибольшим ts (при равенстве — больший repr(value)); вернуть dict key->value. Результат не зависит от порядка.",
   "a={'key':'k','ts':1,'value':'a'}; b={'key':'k','ts':2,'value':'b'}; c={'key':'k','ts':2,'value':'c'}", "assert merge_deltas([])=={}", "assert merge_deltas([a,b])=={'k':'b'}", "assert merge_deltas([b,a])=={'k':'b'}", "assert merge_deltas([b,c])==merge_deltas([c,b])=={'k':'c'}"),
 T(r"silent truncation", "fits_context", "аргументы n_in, reserve_out, ctx (int). True только если все неотрицательны и n_in+reserve_out<=ctx.",
   "assert fits_context(100,20,120) is True", "assert fits_context(101,20,120) is False", "assert fits_context(-1,0,10) is False"),
 T(r"Аудит 5 %", "audit_pick", "аргумент task_id (str), percent=5. Вернуть True если int(sha256(task_id).hexdigest(),16) % 100 < percent.",
   "v=int(hashlib.sha256(b't1').hexdigest(),16)%100", "assert audit_pick('t1') is (v<5)", "assert audit_pick('t1',100) is True", "assert audit_pick('t1',0) is False", "assert sum(audit_pick(str(i)) for i in range(2000))<200", imports="import hashlib\n"),
 T(r"тест дрейфа", "clock_drift", "аргументы wall0, mono0, wall1, mono1, limit=2.0. True если |(wall1-wall0)-(mono1-mono0)|>limit.",
   "assert clock_drift(0,0,10,10) is False", "assert clock_drift(0,0,13,10) is True", "assert clock_drift(0,0,7,10) is True", "assert clock_drift(0,0,12,10) is False"),
 T(r"без факта ответ UNKNOWN", "answer_or_unknown", "аргумент facts (список строк). Пусто или только пробельные — 'UNKNOWN', иначе первый непустой факт.",
   "assert answer_or_unknown([])=='UNKNOWN'", "assert answer_or_unknown(['  '])=='UNKNOWN'", "assert answer_or_unknown(['','a','b'])=='a'"),
]
RING0 = re.compile(r"(?i)supervisor|secrets?\b|\bSTOP\b|auth|core\.ya?ml|leader|constitution|owner|gateway|channel|/etc/")
GENERIC = re.compile(r"сценарий требования проходит|задача проходит приёмку|нет содержания|^\W*тест\W*$", re.I)
TOPICAL = re.compile(r"(?:\b[Тт]ест\w*|[Пп]роверк\w+|[Пп]роверя\w+)\s*(?:[:—–-]\s*)?(.{6,})")

def cells(line): return [x.strip() for x in re.split(r"(?<!\\)\|", line.rstrip("\n"))[1:-1]]

def rows(path):
    for line in open(path, encoding="utf-8"):
        if not line.startswith("| "): continue
        c = cells(line)
        if len(c) == 5 and c[0] != "ID": yield c

def classify(route, integ):
    """Только ужесточаем: владельческое и запретное маршрутом канона не понижается."""
    if route in ("ЗАПРЕТ", "ВЛАДЕЛЕЦ"): return route, 0
    if re.match(r"Не для роя", integ) or re.search(r"вручную (?:владел|\()|нет содержания", integ): return "ВЛАДЕЛЕЦ", int(route == "СНАЧАЛА РАЗОБРАТЬ")
    if route in ("КОД", "ПРОВЕРКА", "ПОЧИНКА"): return route, 0
    low = integ.lower()
    if re.search(r"рестарт|восстанов|авто-откат|починк|самолечен|лечащ", low): return "ПОЧИНКА", 1
    if re.match(r"(тест|проверить|сверить|замерить)", low): return "ПРОВЕРКА", 1
    return "КОД", 1

def build(path):
    out = []
    for key, req, _has, route, integ in rows(path):
        cls, triage = classify(route, integ)
        active = cls in ("КОД", "ПРОВЕРКА", "ПОЧИНКА")
        dm = re.match(r"Дубль\s+([A-Za-zА-Яа-я0-9_-]*\d)", integ); dup = dm.group(1) if dm else ""
        hit = next((t for t in TEMPLATES if t[0].search(integ)), None) if active and not dup else None
        m = TOPICAL.search(integ)
        ident = re.search(r"\b[a-z]+(?:_[a-z0-9]+)+\b", integ)
        fn = hit[1] if hit else (ident.group() if ident else "f_" + re.sub(r"\W", "_", key.lower())) if active else ""
        check = integ[:240]
        level = "class" if not active or dup else "exec" if hit else "desc" if m and not GENERIC.search(integ) else "class"
        ring0 = int(bool(RING0.search("%s %s %s" % (req, integ, hit[3] if hit else ""))))
        prio = 9 if not active else 1 if hit else (2 if cls == "КОД" else 3) if not triage and level == "desc" else 4 if level == "desc" else 5
        deps = sorted(set(([dup] if dup else []) + re.findall(r"\bпосле\s+([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+)", integ)) - {key})
        c = {"id": key, "cls": cls, "topic": "selfwrite." + (re.match(r"[^-_0-9]*", key).group() or "misc").lower(),
             "trigger": "queue" if active else "owner" if cls == "ВЛАДЕЛЕЦ" else "never", "fn": fn, "test": hit[3] if hit else "", "check": check,
             "heal": "retry<=3+error" if active else "none", "metric": "gen_s,tries,test_pass,review" if active else "none",
             "prio": prio, "deps": deps, "level": level, "triage": triage, "ring0": ring0, "dup_of": dup}
        if hit: c["spec"] = hit[2]
        c["req"] = req[:240]
        out.append(c)
    return out

def stats(out):
    act = [c for c in out if c["cls"] in ("КОД", "ПРОВЕРКА", "ПОЧИНКА")]
    run = [c for c in act if not c["ring0"] and not c["dup_of"]]
    n = lambda it, k: dict(collections.Counter(c[k] for c in it))
    return {"rows": len(out), "unique_id": len({c["id"] for c in out}), "cls": n(out, "cls"), "level": n(out, "level"), "triaged_by_heuristic": sum(c["triage"] for c in out),
            "active": len(act), "ring0_blocked": sum(c["ring0"] for c in act), "runnable": len(run), "runnable_level": n(run, "level"),
            "runnable_distinct_exec_tests": len({c["test"] for c in run if c["test"]}), "prio": n(out, "prio"), "with_deps": sum(bool(c["deps"]) for c in out)}

if __name__ == "__main__":
    out = build(sys.argv[1])
    with open(sys.argv[2] if len(sys.argv) > 2 else "canon_config.jsonl", "w", encoding="utf-8") as f:
        for c in out: f.write(json.dumps(c, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(json.dumps(stats(out), ensure_ascii=False))
