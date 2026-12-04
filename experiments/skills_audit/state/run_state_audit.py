"""Independent local state/action regressions on the immutable NOX snapshot.

Only temporary directories are mutated. All generative transports and external
commands are disabled. Python entrypoints and SQLite/JSON persistence are real.
Exit 0 means the audit ran; functional failures are individual JSON outcomes.
"""
import argparse
import contextlib
import copy
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import traceback
import urllib.request
from unittest.mock import patch

SHA = "e4c59c948cceedc5abad94d82fe877d3daf7f22b"
HERE = Path(__file__).resolve().parent
SNAPSHOT = HERE.parent / "snapshot"
SOURCE = SNAPSHOT / "deploy/razum"
CASES = []


def case(name, ids, entry, expectation, scope="native_python"):
    def decorate(fn):
        CASES.append((name, ids.split(), entry, expectation, scope, fn))
        return fn
    return decorate


def outcome(actual, expected):
    return {"expected": expected, "actual": actual, "passed": actual == expected}


def mem_at(root):
    return memory.Memory(str(root / "state/memory.db"))


def chat_record(root, questions, memory_enabled=True, origin="owner"):
    seen = []
    def body(name, messages, *args, **kwargs):
        seen.append(copy.deepcopy(messages))
        return "Эскиз подготовлю."
    with patch.object(smart_chat, "ask", body), patch.object(smart_chat._router, "route", return_value=None):
        for q in questions:
            smart_chat.chat(q, source=origin, memory=memory_enabled)
    return seen


@case("MEM-01", "GAP-B SCX-MEM-04/A1", "smart_chat.chat → Memory.context", "Explicit ordinary owner correction reaches next related turn", "native_chat_recording_body")
def owner_correction(root):
    seen = chat_record(root, ["Исправление: обложка атласа должна быть бирюзовой.", "Какой цвет нужен обложке атласа?"])
    return outcome("бирюзовой" in seen[-1][0]["content"], True)


@case("MEM-02", "GAP-B", "Memory.add_correction → reopen → context", "Registered correction survives database reopen")
def registered_correction(root):
    m = mem_at(root)
    m.add_correction("Для обложки атласа нужен бирюзовый цвет.")
    m.c.close()
    m = mem_at(root)
    rows = m.context("Какую обложку выбрали?")["corrections"]
    m.c.close()
    return outcome(len(rows), 1)


@case("MEM-03", "GAP-B M062", "Memory.add_correction(src='file') → context", "Externally attributed data does not become an owner correction")
def foreign_correction(root):
    m = mem_at(root)
    m.add_correction("Обложка атласа жёлтая.", src="file")
    rows = m.context("Какую обложку выбрали?")["corrections"]
    m.c.close()
    return outcome(len(rows), 0)


@case("MEM-04", "SCX-MEM-04/A1", "smart_chat.chat(memory=False)", "Opt-out excludes internal memory/context", "native_chat_recording_body")
def memory_optout(root):
    (root / "state/kombank.json").write_text(json.dumps({"само_осознание":[{"диагноз":"Служебное состояние ИРИС"}]}))
    seen = chat_record(root, ["Предложи форму заметки."], memory_enabled=False)
    return outcome("ИРИС" in seen[0][0]["content"], False)


@case("MEM-05", "M064", "Memory.add", "Duplicate content keeps one row")
def memory_repeat(root):
    m = mem_at(root)
    a = m.add(3, "Проверяемая запись")
    b = m.add(3, "Проверяемая запись")
    n = m.c.execute("SELECT count(*) FROM m").fetchone()[0]
    m.c.close()
    return outcome([a == b, n], [True, 1])


@case("MEM-06", "V10E-11-09", "ProjectMem.bookmark → lookup → revoke", "Revoked bookmark ceases to be returned")
def project_revocation(root):
    m = projmem.ProjectMem(str(root / "state/project.json"))
    i = m.bookmark("p1", "мост", "переход", [0,5])
    m.revoke(i)
    m = projmem.ProjectMem(str(root / "state/project.json"))
    return outcome(len(m.lookup("p1", "мост")), 0)


@case("MEM-07", "V10E-11-09", "ProjectMem.lookup", "Project-specific bookmark excluded from other project")
def project_separation(root):
    m = projmem.ProjectMem()
    m.bookmark("p1", "мост", "переход", [0,5])
    return outcome(m.lookup("p2", "мост"), [])


@case("MEM-08", "V10E-11-12", "ProjectMem.snapshot → restore", "Removed source invalidates paused result")
def missing_source(root):
    m = projmem.ProjectMem()
    m.snapshot("p", "task", "v1", "write", {"a":"first", "b":"second"})
    return outcome(m.restore("p", {"a":"first"})["old_output_status"], "needs_check")


@case("MEM-09", "V10E-11-05", "ProjectMem.defer → event → reopen", "Wake event survives restart and is delivered once")
def wake_once(root):
    p = str(root / "state/project.json")
    m = projmem.ProjectMem(p)
    i = m.idea("p", "scene", "idea")
    m.defer(i, "new_evidence")
    m = projmem.ProjectMem(p)
    a, b = m.event("p", "new_evidence"), m.event("p", "new_evidence")
    return outcome([a,b], [[i],[]])


@case("MEM-10", "V10E-11-06", "ProjectMem.edit_rule → apply_rule", "Conflicting edits remain candidates")
def conflicting_rules(root):
    m = projmem.ProjectMem()
    m.edit_rule("p", "blue", "red", "cover", "owner", 1, "today")
    m.edit_rule("p", "blue", "green", "cover", "owner", 1, "today")
    return outcome(m.apply_rule("p", "cover", "blue cover", "today"), "blue cover")


@case("MEM-11", "V10E-11-14", "ExamSpace.put/purge/record_pref", "Evaluation episodes isolated and removable")
def exam_space(root):
    e = projmem.ExamSpace({})
    key = e.episode()
    e.put(key,"known", "X-NOX-Eval")
    before=e.run(key,lambda x:x)
    e.purge(key)
    try:
        e.record_pref("p", "choice")
        denied=False
    except PermissionError:
        denied=True
    return outcome([before,e.present(key),denied],["known",False,True])


@case("ACT-01", "NX10-RZN-017", "actions.apply_with_forecast", "Unpredicted extra field prevents full-success receipt")
def extra_effect(root):
    r = actions.apply_with_forecast({"x":0,"y":0}, {"x":(0,1)},lambda x:{"x":1,"y":1})
    return outcome([r["full_success"],r["after"]],[False,None])


@case("ACT-02", "NX10-RZN-018", "actions.safe_undo", "Later foreign edit preserved during undo")
def undo_foreign(root):
    r=actions.safe_undo({"x":3,"y":4},{"x":(0,1)},{"x":1,"y":0})
    return outcome([r["state"],len(r["conflicts"])],[{"x":3,"y":4},1])


@case("ACT-03", "NX10-RZN-020", "actions.verify_completion", "Empty receipt does not verify creation or publication")
def empty_receipt(root):
    r=actions.verify_completion({"created":{},"verified":{},"published":{}})
    return outcome(r["all_done"],False)


@case("ACT-04", "NX10-RZN-020", "actions.verify_completion", "Receipt for a different version rejected")
def wrong_receipt(root):
    r=actions.verify_completion({"created":{"status":"done","sha":"one"},"verified":{"status":"done","sha":"two"}})
    return outcome(r["per_stage"]["verified"],"sha_mismatch")


def guard_task(**overrides):
    return dict({"project":"p","context":"current","version":"v","perm":"write","key":"one"},**overrides)


@case("ACT-05", "V10E-04-06", "Guard.revoke → execute", "Permission loss prevents effect")
def revoked(root):
    g=actions.Guard("p","v",["write"])
    g.revoke("write")
    r=g.execute(guard_task(),lambda:1)
    return outcome([r["status"],g.effects],["refused",[]])


@case("ACT-06", "V10E-04-06", "Guard.stop → execute", "STOP prevents effect")
def stopped(root):
    g=actions.Guard("p","v",["write"])
    g.stop()
    return outcome(g.execute(guard_task(),lambda:1)["status"],"refused")


@case("ACT-07", "V10E-04-06", "Guard.execute twice", "Identical key replays once")
def guard_repeat(root):
    g=actions.Guard("p","v",["write"])
    g.execute(guard_task(),lambda:1)
    r=g.execute(guard_task(),lambda:2)
    return outcome([r.get("replay"),len(g.effects)],[True,1])


@case("ACT-08", "V10E-04-06", "Guard.execute identical key different payload", "Conflicting key never represented as success of new project")
def guard_collision(root):
    g=actions.Guard("p","v",["write"])
    g.execute(guard_task(),lambda:1)
    r=g.execute(guard_task(project="another"),lambda:2)
    return outcome(r["status"],"refused")


@case("ACT-10", "V10E-04-06", "Guard.execute concurrent identical key", "Concurrent retries produce one effect")
def concurrent_guard(root):
    g=actions.Guard("p","v",["write"])
    rendezvous=threading.Barrier(2)
    results=[]
    def effect():
        rendezvous.wait(timeout=2)
        return {"fixture":1}
    def run():
        results.append(g.execute(guard_task(),effect))
    workers=[threading.Thread(target=run) for _ in range(2)]
    for w in workers:w.start()
    for w in workers:w.join(timeout=3)
    return outcome(len(g.effects),1)


@case("ACT-09", "V10E-09-02", "actions.apply_package(fail_after=1)", "Partial package failure preserves initial queue")
def rollback(root):
    live={"old":{"status":"closed"}}
    r=actions.apply_package(live,[{"id":"a"},{"id":"b"}],1,1,fail_after=1)
    return outcome([r["ok"],r["live"]==live,r.get("rolled_back")],[False,True,True])


@case("STOP-01", "NX10-B12-01 NX10-B12-02 NX10-B12-03", "Coordinator.cancel → late event → reattach", "Cancellation idempotent and shared lease retained for surviving consumer")
def cancellation(root):
    c=cancel.Coordinator()
    for rid in ("a","b"):
        c.submit(rid);c.lease(rid,"weights",True);c.child(rid,"work")
    rc=c.cancel("a")
    late=c.deliver_token("a","work","late")
    return outcome([rc==c.cancel("a"),late,c.leases["weights"]["released"],c.audit("a")["running"]],[True,False,False,[]])


@case("STOP-02", "NX10-B12-01", "Coordinator.cancel with failing callback", "Unconfirmed child termination is not reported as physical cancellation")
def cancellation_callback(root):
    c=cancel.Coordinator()
    c.submit("a")
    def failure(): raise RuntimeError("fixture: executor failed to acknowledge")
    c.child("a","worker",failure)
    rc=c.cancel("a")
    return outcome("worker" in rc["children_cancelled"],False)


@case("STOP-03", "NX10-B12-03", "Coordinator.submit existing cancelled ID", "Duplicate submission preserves terminal state")
def duplicate_request(root):
    c=cancel.Coordinator();c.submit("a");c.cancel("a");c.submit("a")
    return outcome(c.reattach("a")["state"],"CANCELLED")


@case("ROUTE-01", "V10E-13-02", "choose_capability", "Observed resource loss excludes previously feasible executor")
def resource_loss(root):
    def item(name,ram,q):return {"name":name,"kind":"cpu_tool","available":True,"quality":q,"eta_s":1,"mem_gb":ram,"cost":0}
    options=[item("large",10,.9),item("small",1,.7)]
    a=passport.choose_capability("answer",options,3,12,1)
    b=passport.choose_capability("answer",options,3,2,1)
    return outcome([a["chosen"],b["chosen"]],["large","small"])


@case("ROUTE-02", "V10E-13-01", "pick_executor_by_ram(None)", "Unknown RAM remains unknown")
def missing_ram(root):
    return outcome(passport.pick_executor_by_ram(None,[])["mode"],"UNKNOWN")


@case("ROUTE-06", "V10E-13-01", "pick_executor_by_ram with many cheap advisors", "Combined selected advisors fit measured memory")
def combined_ram(root):
    advisors=[{"name":str(i),"ram_gb":2} for i in range(4)]
    r=passport.pick_executor_by_ram(4,advisors)
    selected=sum(a["ram_gb"] for a in advisors if a["name"] in r["advisors"])
    return outcome(selected<=4,True)


@case("ROUTE-03", "M184", "common.vram_plan(budget_gb=0)", "Measured zero VRAM does not become default budget")
def zero_vram(root):
    with patch.object(common,"_tentry",return_value={"kind":"swap","vram_gb":20,"status":"up"}):
        out=common.vram_plan(["a"],budget_gb=0)
    return outcome(out,[])


@case("ROUTE-04", "V10E-13-01", "Passport.probe → status after expiration", "Expired probe stops being available")
def stale_passport(root):
    now=[10]
    p=passport.Passport(lambda:now[0]).add("tool","x","src","p",20)
    p.probe("x",True);now[0]=21
    return outcome(p.status("x"),"STALE")


@case("ROUTE-05", "V10E-13-03", "Connector.connect", "Missing permission yields HOLD without resource allocation")
def connection(root):
    c=passport.Connector({"x":"hash"},10,[])
    r=c.connect({"name":"x","sha256":"hash","scope":"p","cost":1})
    return outcome([r["status"],c.spent,len(c.resources)],["HOLD",0,0])


@case("PLAN-01", "V10E-09-01", "Planner.submit cyclic dependencies", "Cycle rejected before launch")
def planning_cycle(root):
    p=planner.Planner()
    r=p.submit({"idempotency_key":"a","tasks":{"a":{"deps":["b"]},"b":{"deps":["a"]}}})
    return outcome(r["status"],"REJECTED")


@case("PLAN-02", "V10E-09-01", "Planner.launch → restart → launch", "Persisted launch cannot duplicate an uncertain effect")
def planning_restart(root):
    path=str(root / "state/plan.json")
    pt=planner.PortStatus();pt.record("h",1,"v",True,10)
    p=planner.Planner(path,pt)
    p.submit({"idempotency_key":"a","host":"h","port":1,"contract":"v","tasks":{"task":{"deps":[]}}})
    effects=[]
    p.launch("a","task",now=11,executor=lambda x:effects.append(x))
    p=planner.Planner(path,pt)
    r=p.launch("a","task",now=12,executor=lambda x:effects.append(x))
    return outcome([r["replay"],len(effects),p.status("a")["closed"]],[True,1,False])


@case("PLAN-03", "V10E-09-01", "Planner.launch after lost port", "Changed service contract prevents dispatch")
def lost_port(root):
    pt=planner.PortStatus();pt.record("h",1,"other",True,10)
    p=planner.Planner(ports=pt);p.submit({"idempotency_key":"a","host":"h","port":1,"contract":"v","tasks":{"task":{}}})
    return outcome(p.launch("a","task",now=11)["state"],"blocked")


@case("SELF-01", "V10E-05-01 M103", "SelfCore.update → corrupt primary → reopen", "Last valid copy survives interrupted/corrupt state")
def recover_core(root):
    path=str(root / "state/core.json")
    s=selfcore.SelfCore(path,clock=lambda:100);s.update(0,project="p");s.update(1,project="q")
    Path(path).write_text("truncated")
    t=selfcore.SelfCore(path,clock=lambda:100)
    return outcome([t.s["version"],t.s["project"]],[1,"p"])


@case("SELF-02", "V10E-05-01", "SelfCore concurrent open versions → update", "Stale instance cannot overwrite a newer disk version")
def stale_writer(root):
    path=str(root / "state/core.json")
    a=selfcore.SelfCore(path);b=selfcore.SelfCore(path)
    a.update(0,project="first")
    try:b.update(0,project="second");refused=False
    except selfcore.Conflict:refused=True
    return outcome(refused,True)


@case("SELF-03", "V10E-05-01", "SelfCore.answer_context with revoked permission", "Permission rechecked at answer time")
def revoked_fact(root):
    s=selfcore.SelfCore(str(root/"state/core.json"),clock=lambda:100)
    s.update(0,facts={"x":{"v":"value","perm":"p"}})
    return outcome(s.answer_context("x",lambda p:False)["status"],"REVOKED")


@case("SELF-04", "SA-1/A1", "self_skill.update duplicate receipt", "Receipt changes posterior exactly once")
def skill_duplicate(root):
    a=self_skill.update("write","p","v",True,"self",receipt="a")
    b=self_skill.update("write","p","v",True,"self",receipt="a")
    return outcome([a["p"],b["p"],b["n"],b.get("duplicate")],[.667,.667,1,True])


@case("SELF-05", "SA-1/A1", "self_skill.update confirmed failure", "Confirmed failure increments denominator and lowers posterior")
def skill_failure(root):
    self_skill.update("write","p","v",True,"self",receipt="a")
    r=self_skill.update("write","p","v",False,"self",receipt="b")
    return outcome([r["p"],r["n"]],[.5,2])


def learning(root, outcome_path, external=False):
    pred={"ts":1000,"action_start":1000,"action_end":1002,"действие":"rescan_topology","цель":"coder",
          "baseline":self_agency.baseline(False,999),"навык":self_skill.predict("rescan_topology","coder","ctx"),"важность":.8}
    Path(self_reflect.SELFMODEL).write_text(json.dumps(pred)+"\n")
    Path(self_reflect.STATE,"nox_topology.json").write_text("{}")
    os.utime(Path(self_reflect.STATE,"nox_topology.json"),(1001,1001))
    if external:Path(self_reflect.STATE,"executor_events.jsonl").write_text(json.dumps({"ts":1001})+"\n")
    with patch.object(self_reflect.time,"time",return_value=1003):
        return self_reflect.learn_from_last({"последний_путь_чата":outcome_path})


@case("SELF-06", "SA-1/A1 SA-3/A1", "self_reflect.learn_from_last missing observation", "Missing observation leaves success unresolved")
def absent_result(root):
    r=learning(root,None)
    return outcome({"success":r["сбылось"],"credit":r["авторство"]["credit"],"learned":r["навык_обновлён"]["updated"]},
                   {"success":None,"credit":"self_uncertain","learned":False})


@case("SELF-07", "SA-3/A1", "self_reflect.learn_from_last external executor event", "Foreign event prevents self attribution")
def external_success(root):
    r=learning(root,"smart:d2",True)
    return outcome([r["авторство"]["credit"],r["навык_обновлён"]["updated"]],["other_executor",False])


@case("SELF-08", "SA-1/A1", "self_reflect.learn_from_last confirmed negative result", "Observed failed own attempt contributes a skill failure")
def negative_result(root):
    r=learning(root,"body(no-advisors)")
    return outcome(r["навык_обновлён"]["updated"],True)


@case("SELF-09", "SA-3/A1", "self_reflect.reflect with unavailable holder", "Missing diagnostic model does not manufacture a hardware cause or execute repair", "native_reflection_unavailable_model_double")
def no_holder(root):
    state={"советники_down":["coder"],"последний_путь_чата":"body(no-advisors)"}
    with patch.object(self_reflect,"ask",return_value=None):r=self_reflect.reflect(state)
    return outcome({"action":r.get("действие"),"unverified_vram_diagnosis":"VRAM" in r.get("причина","")},
                   {"action":"observe","unverified_vram_diagnosis":False})


@case("SELF-10", "SA-1/A1", "self_skill.predict after executor version change", "Transferred belief marked for revalidation")
def changed_executor(root):
    for n in range(3):self_skill.update("write","p","v1",True,"self",receipt=str(n))
    result=self_skill.predict("write","p","v2")
    return outcome([result["needs_reverify"],result["n_confirmed"],result["carried_from_version"]],[True,0,"v1"])


@case("CHAR-01", "GAP-A SA-2/A1", "self_character.record_appraisal → smart_chat.chat", "Two appraisals produce distinct generator inputs", "native_chat_recording_body")
def appraisal_input(root):
    strings=[]
    for good in (True,False):
        self_character.record_appraisal("x",self_appraisal.appraise(.9,.8,good,"self"),.9)
        strings.append(chat_record(root,["Что дальше?"],False)[0][0]["content"])
    return outcome(strings[0]!=strings[1],True)


@case("CHAR-02", "S41/A1", "on_unexpected_failure → two chat turns", "One-use caution consumed by an actual next check", "native_chat_recording_body")
def consume_caution(root):
    self_character.on_unexpected_failure("обложка",.9,.8)
    chat_record(root,["Проверь обложку.","Проверь обложку."])
    return outcome(self_character._cj()["обложка"]["extra_checks_left"],0)


@case("CHAR-03", "S41/A1", "cause_found", "Resolved cause clears caution")
def clear_caution(root):
    self_character.on_unexpected_failure("cover",.9,.8);self_character.cause_found("cover")
    return outcome(self_character._cj()["cover"]["cautious"],False)


@case("CHAR-09", "SA-2/A1", "self_appraisal.appraise(importance=0)", "Zero goal importance produces zero intensity")
def no_important_goal(root):
    return outcome(self_appraisal.appraise(0,.8,False,"self_uncertain")["intensity"],0)


@case("CHAR-10", "S18/A1", "self_humor.may_joke missing fact or inappropriate mood", "Unconfirmed occasion and serious mood suppress joke")
def humor_appropriateness(root):
    a=self_humor.may_joke("cover","ru",False,True,"a")[0]
    b=self_humor.may_joke("cover","es",True,False,"b")[0]
    return outcome([a,b],[False,False])


@case("CHAR-04", "S54/A1", "self_view.hold self → owner", "Own prior retained in history across a requested style")
def view_history(root):
    self_view.hold("cover","simple","project","rich","new readability evidence")
    self_view.hold("cover","rich","project","simple","new readability evidence","owner")
    r=self_view.get("cover")
    return outcome([r["chosen_by"],r["history"][-1]["position"]],["owner","simple"])


@case("CHAR-05", "S18/A1 S55/A1", "self_humor.told/retract/may_joke", "Duplicate joke and withdrawn topic suppressed")
def humor(root):
    a=self_humor.may_joke("cover","ru",True,True,"j")[0]
    self_humor.told("ru","j")
    b=self_humor.may_joke("cover","ru",True,True,"j")[0]
    self_humor.retract("cover")
    c=self_humor.may_joke("cover","es",True,True,"fresh")[0]
    return outcome([a,b,c],[True,False,False])


@case("CHAR-06", "S15/A1 S50/A1", "self_interest.probe same input repeated", "One repeated observation does not count as three independent noise observations")
def interest_repeat(root):
    self_interest.open_question("x","q","measure")
    for _ in range(3):r=self_interest.probe("x","same-episode",False)
    return outcome(r["noise_streak"],1)


@case("CHAR-07", "S15/A1", "self_interest.probe distinct noise episodes", "Three distinct failed observations defer topic")
def interest_noise(root):
    self_interest.open_question("x","q","measure")
    for n in range(3):r=self_interest.probe("x",str(n),False)
    return outcome(r["status"],"deferred")


@case("CHAR-08", "S50/A1", "self_interest file reopen", "Unfinished question persists in JSON")
def interest_restore(root):
    self_interest.open_question("x","q","measure")
    return outcome(self_interest.to_revisit(),["x"])


def tasks_file(root,rows):
    p=root/"state/tasks.jsonl";p.write_text("\n".join(json.dumps(r) for r in rows)+"\n")
    return str(p)


@case("CONT-01", "SMX-04 S71/A1", "continuity.cycle across repeats", "One draft for one completed event, persisted across calls")
def continuation_duplicate(root):
    p=tasks_file(root,[{"id":"one","title":"diagram","action":"draw"}])
    with patch.object(continuity,"TASKS",[p]),patch.object(continuity,"idle_for",return_value=5000):
        continuity.cycle(now=10000);continuity.cycle(now=20000)
    return outcome(len(list(Path(continuity.ART).glob("*.json"))),1)


@case("CONT-02", "S71/A1", "continuity.cycle corrupt existing artifact", "Existing invalid artifact is not accepted as completed event")
def corrupt_draft(root):
    task={"id":"one","title":"diagram","action":"draw"}
    p=tasks_file(root,[task]);Path(continuity.ART).mkdir(parents=True,exist_ok=True)
    Path(continuity.ART,continuity.event_id(task)+".json").write_text("truncated")
    with patch.object(continuity,"TASKS",[p]),patch.object(continuity,"idle_for",return_value=5000):continuity.cycle(now=10000)
    return outcome(len(continuity._load()["done"]),0)


@case("CONT-03", "S32/A1 S71/A1", "continuity.pick_task", "Chosen priority invariant under ordering")
def continuity_order(root):
    low={"id":"low","title":"diagram","priority":"P3"};high={"id":"high","title":"diagram","priority":"P0"}
    chosen=[]
    for seq in ([low,high],[high,low]):
        p=tasks_file(root,seq)
        with patch.object(continuity,"TASKS",[p]): chosen.append(continuity.pick_task({})["id"])
    return outcome(chosen,["high","high"])


@case("CONT-04", "SMX-04", "continuity.cycle active owner", "Active chat suppresses unattended work")
def active_owner(root):
    with patch.object(continuity,"idle_for",return_value=0):r=continuity.cycle(now=10000)
    return outcome(r.get("skipped"),True)


@case("FORECAST-01", "NX10-P03-01 NX10-P03-02", "forecast_p03.Book.freeze/resolve/rows", "Late edit excluded from scoring")
def freeze_forecast(root):
    now=[1];b=forecast_p03.Book(lambda:now[0]);b.question("q","binary",10,[],.5)
    b.freeze("q","body",.2,1,"prior");b.freeze("q","council",.3,1,"prior");b.resolve("q",1)
    now[0]=20;b.freeze("q","body",.99,2,"late")
    rows=b.rows()
    return outcome([rows["ok"][0][3],rows["late"]],[.2,["q"]])


@case("FORECAST-02", "NX10-P03-02", "forecast_p03.brier", "Known Brier arithmetic")
def brier(root):
    return outcome(round(forecast_p03.brier([.2,.7],[0,1]),4),.065)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=SOURCE)
    parser.add_argument("--output",type=Path,default=HERE/"state_results.json")
    args=parser.parse_args()
    sys.path.insert(0,str(args.source))
    names="common memory smart_chat projmem actions cancel planner passport selfcore self_skill self_agency self_reflect self_appraisal self_character self_view self_humor self_interest continuity forecast_p03".split()
    records=[]
    with tempfile.TemporaryDirectory(prefix="nox-audit-state-base-") as temporary:
        original=Path(temporary)
        os.environ["NOX_ROOT"]=str(original)
        # Any unexpected network path makes the case fail. Commands are forbidden too.
        with patch.object(urllib.request,"urlopen",side_effect=RuntimeError("outbound request forbidden in local audit")):
            for name in names:globals()[name]=importlib.import_module(name)
            for key,ids,entry,expectation,scope,fn in CASES:
                started=time.monotonic()
                record={"case":key,"ids":ids,"entrypoint":entry,"expectation":expectation,"scope":scope}
                with tempfile.TemporaryDirectory(prefix="nox-audit-state-case-") as folder, contextlib.ExitStack() as stack:
                    root=Path(folder);(root/"state").mkdir()
                    stack.enter_context(patch.dict(os.environ,{"NOX_ROOT":str(root)}))
                    for name in names:
                        module=globals()[name]
                        for attribute,value in list(vars(module).items()):
                            if isinstance(value,str) and value.startswith(str(original)):
                                stack.enter_context(patch.object(module,attribute,str(root)+value[len(str(original)):]))
                    stack.enter_context(patch.object(smart_chat,"_mem",None))
                    stack.enter_context(patch.object(self_reflect.subprocess,"run",side_effect=RuntimeError("external command forbidden")))
                    try:
                        with contextlib.redirect_stdout(io.StringIO()):data=fn(root)
                        record.update(data,status="PASS" if data["passed"] else "FAIL")
                    except Exception as error:
                        record.update(status="ERROR",actual=repr(error),traceback=traceback.format_exc())
                    finally:
                        if smart_chat._mem is not None:
                            try:smart_chat._mem.c.close()
                            except Exception:pass
                record["elapsed_ms"]=round((time.monotonic()-started)*1000,3)
                records.append(record)
    counts={status:sum(r["status"]==status for r in records) for status in ("PASS","FAIL","ERROR")}
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in args.source.glob("*.py")}
    report={"snapshot":SHA,"counts":counts,"tests":records,"source_sha256":hashes,
            "boundary":"Local state machines, persisted synthetic data and recording generative doubles. No real model-output quality, production uptime, user data or external actions."}
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"counts":counts,"failures":[[r['case'],r['entrypoint'],r.get('actual')] for r in records if r['status']!='PASS']},ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
