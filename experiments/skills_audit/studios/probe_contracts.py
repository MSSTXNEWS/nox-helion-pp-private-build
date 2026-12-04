"""Independent public-API probes. All writes and removals target generated fixtures."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

parser=argparse.ArgumentParser()
parser.add_argument("--snapshot",type=Path,default=Path(__file__).resolve().parents[1]/"snapshot")
parser.add_argument("--output",type=Path,default=Path(__file__).with_name("contract_results.json"))
args=parser.parse_args()
sys.path.insert(0,str(args.snapshot.resolve()/"deploy/studii"))
cases=[]
def check(key, ids, title, expected, actual, passed):
    cases.append(dict(id=key,skill_ids=ids,title=title,expected=expected,actual=actual,
                      status="pass" if passed else "fail",evidence="native public Python API; synthetic bytes in TemporaryDirectory"))

with tempfile.TemporaryDirectory(prefix="nox-studio-contract-") as temp:
    root=Path(temp)
    os.environ["NOX_ROOT"]=temp
    import common,media_orch as media,train_infra as train,models53
    state=root/"state"
    state.mkdir(exist_ok=True)
    job=media.MediaJobs(str(root/"jobs1.json"))
    calls=[]
    def backend(profile,prompt):
        calls.append(prompt)
        return dict(final=b"fixture-output")
    first=job.submit("same","alpha","flux_q4_0","first",backend)
    replay=job.submit("same","alpha","flux_q4_0","first",backend)
    check("ST-A01",["V10E-03"],"Повтор одной принятой операции","1 вызов",len(calls),len(calls)==1 and replay.get("replay"))
    other=job.submit("same","beta","flux_q4_0","unrelated",backend)
    leaked=other.get("project")=="alpha" and other.get("sha256")==first["sha256"]
    check("ST-A02",["V10E-03"],"Одинаковый request_id в другом проекте","изоляция проектов",other,not leaked)
    missing=media.MediaJobs(str(root/"jobs2.json"))
    missing.submit("retry","alpha","flux_q4_0","later",lambda *a:None)
    before=len(calls)
    recovered=missing.submit("retry","alpha","flux_q4_0","later",backend)
    check("ST-A03",["V10E-03"],"Возобновление после появления бэкенда","готовый результат после восстановления",recovered,recovered.get("state")=="final" and len(calls)==before+1)
    job.correct("same","use blue")
    before=len(calls)
    revised=job.submit("same","alpha","flux_q4_0","use blue",backend)
    check("ST-A04",["V10E-03"],"Исполнение принятой поправки","новый результат версии 2",revised,revised.get("state")=="final" and len(calls)==before+1)
    shared=root/"concurrent.json"
    first_instance=media.MediaJobs(str(shared))
    second_instance=media.MediaJobs(str(shared))
    before=len(calls)
    first_instance.submit("concurrent","alpha","flux_q4_0","x",backend)
    second_instance.submit("concurrent","alpha","flux_q4_0","x",backend)
    check("ST-A05",["V10E-03"],"Два открытых экземпляра очереди","1 выполнение",len(calls)-before,len(calls)-before==1)
    clock=[100.0]
    def late_backend(*a):
        clock[0]=110.0
        return dict(final=b"late")
    late=media.MediaJobs(str(root/"late.json")).submit("late","alpha","flux_q4_0","x",late_backend,deadline_s=1,now=lambda:clock[0])
    check("ST-A06",["V10E-03"],"Истёкший срок результата","состояние срока/запоздалого результата",late,late.get("state")!="final" or late.get("late") is True)

    trainroot=state/"train"
    trainroot.mkdir()
    out=root/"eval"
    out.mkdir()
    (out/"eval.json").write_text(json.dumps(dict(soul=.99,core=.99)))
    with patch.object(train,"_cmd",return_value=(False,"new evaluator failed")):
        gate=train.capsule_gate(str(out))
    check("ST-A07",["S66"],"Провал новой оценки при старом eval.json","отказ принять адаптер",gate,gate.get("status")!="PASS")
    with patch.object(train,"_cmd",return_value=(True,"")):
        gate=train.capsule_gate(str(out))
    check("ST-A08",["S66"],"Оценка без привязки к ученику и скрытым ответам","проверяемая квитанция результата",gate,gate.get("status")!="PASS")
    teacher=root/"models/unique"
    teacher.mkdir(parents=True)
    (teacher/"weights.bin").write_bytes(b"synthetic teacher with no accepted student")
    retired=train.retire_teacher(dict(name="fixture",path=str(teacher),repo="fixture/repo"),"invented-ledger-sha")
    check("ST-A09",["S66"],"Вывод учителя без существующей записи приёмки","файл сохраняется",dict(result=retired,exists=teacher.exists()),teacher.exists())
    trace=state/"razum_traces"
    trace.mkdir(exist_ok=True)
    private=dict(user="fictional private question",reply="fixture only",training_allowed=False,project="isolated")
    (trace/"example.jsonl").write_text(json.dumps(private)+"\n")
    train.collect()
    built=train.build_sft(str(root/"sft"))
    corpus=Path(built["path"]).read_text()
    check("ST-A10",["S66"],"Явный отказ примера от обучения","0 запрещённых примеров",dict(examples=built["examples"],copied="fictional private question" in corpus),"fictional private question" not in corpus)
    (state/"TRAIN_OK").touch()
    (state/"feedback.jsonl").write_text("\n".join(json.dumps(dict(prompt="same question",reply=a,vote=v)) for a,v in [("positive","up"),("negative","down")])+"\n")
    def fake_command(name,**kwargs):
        destination=Path(kwargs["out"])
        destination.mkdir(parents=True,exist_ok=True)
        if name=="NOX_EVAL_CMD":
            (destination/"eval.json").write_text(json.dumps(dict(soul=.99,core=.99)))
        return True,"fixture"
    with patch.object(train,"_cmd",side_effect=fake_command):
        dpo=train.dpo_run(1)
    check("ST-A11",["S66"],"Принятие DPO при отсутствии файла адаптера","HOLD при отсутствии адаптера",dpo,dpo.get("status")!="DONE")
    zero=root/"models/corrupt"
    zero.mkdir()
    (zero/"model.onnx").write_bytes(b"")
    present=models53.present(dict(path=str(zero)))
    check("ST-A12",["M097"],"Проверка наличия повреждённых весов","готовность весов не подтверждена",dict(present=present,bytes=0),not present)
    data=dict(snapshot="e4c59c948cceedc5abad94d82fe877d3daf7f22b",cases=cases,
              counts={s:sum(c["status"]==s for c in cases) for s in ["pass","fail"]},
              generated_fixtures_only=True,real_training=False)
    args.output.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(data["counts"]))
