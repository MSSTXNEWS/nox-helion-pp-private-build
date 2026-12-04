"""Probe the checked-out NOX chat and staging paths in an isolated, offline process."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import types
from unittest.mock import patch

repo = Path(__file__).resolve().parents[2]
razum = Path(os.environ.get("NOX_BENCH_RAZUM", repo / "deploy" / "razum")).resolve()
if not (razum / "smart_chat.py").is_file():
    raise SystemExit("Expected deploy/razum in this checkout or an explicit NOX_BENCH_RAZUM")
sys.path.insert(0, str(razum))
# The diagram under test stops at construction of the body input; avoid provider access.
import socket
def offline_connect(*args, **kwargs):
    raise AssertionError("network disabled in the isolated native benchmark")
socket.socket.connect = offline_connect
socket.socket.connect_ex = offline_connect
dispatch=types.ModuleType("svod")
dispatch.svod=lambda *a,**kw: (_ for _ in ()).throw(AssertionError("unexpected deep route"))
sys.modules["svod"]=dispatch

with tempfile.TemporaryDirectory() as d:
    for name in tuple(os.environ):
        if name.startswith("NOX_"):
            del os.environ[name]
    os.environ["NOX_ROOT"]=d
    os.environ["NOX_ROUTER_POLICIES"]=str(Path(d)/"empty-router.json")
    import continuity as c
    import smart_chat
    import self_character as mood
    import self_interest as interest
    import self_appraisal
    import self_view as view
    s=Path(d)/"state"; s.mkdir()
    q="Какой должна быть обложка атласа?"
    seen=[]
    def answer(_name,msgs,**kwargs):
        seen.append(msgs[0]["content"]); return "Сделаю эскиз."
    with patch.object(smart_chat,"ask",answer):
        smart_chat.chat("Исправление: обложка атласа должна быть бирюзовой.")
        smart_chat.chat(q)
        plain="бирюзовой" in seen[-1]
        smart_chat.mem().add_correction("Для обложки атласа нужен бирюзовый цвет.")
        smart_chat.chat(q)
        flagged="бирюзовый" in seen[-1]
        counts=[]
        for success in [True,False]:
            m=self_appraisal.appraise(.9,.8,success,"self")
            mood.record_appraisal("печать",m,.9)
            smart_chat.chat("Что дальше?",memory=False)
            counts.append(m["emotion"] in seen[-1])
        full_before=mood.state_note()
        for i in range(2): smart_chat.chat("Проверь выпуск атласа.")
        full_after=mood.state_note()
    interest.open_question("art","Можно ли улучшить структуру?","уменьшение ошибок")
    repeated=[]
    for _ in range(3):
        row=interest.probe("art","та же сохранённая попытка",False)
        repeated.append([row["noise_streak"],row["status"]])
    view.hold("art","минимализм","обложка","коллаж","падение читаемости")
    view.hold("art","коллаж","обложка","минимализм","падение читаемости",chosen_by="owner")
    v=view.get("art")
    tasks=Path(d)/"tasks.jsonl"
    tasks.write_text(json.dumps({"id":"FIRST","action":"создать эскиз"},ensure_ascii=False)+"\n"+
                     json.dumps({"id":"URGENT","action":"сравнить", "priority":"critical","deadline":1},ensure_ascii=False))
    with patch.object(c,"TASKS",[str(tasks)]),contextlib.redirect_stdout(io.StringIO()):
        res=c.cycle(now=10000)
    plan=json.loads(Path(res["artifact"]).read_text())
    got={"freeform_correction":plain, "registered_correction":flagged,
         "upstream_appraisal_delivered":counts,"caution_unconsumed_after_two_chat_calls":full_before==full_after,
         "repeated_same_probe":repeated,"current_view":v["chosen_by"]+":"+v["position"],
         "previous_view":v["history"][-1]["position"],"picked_task":plan["task"],
         "selected_alternative":plan["step"]["chosen_idea"],"staging_only":plan["staging_only"]}
    print(json.dumps(got,ensure_ascii=False,indent=2))
