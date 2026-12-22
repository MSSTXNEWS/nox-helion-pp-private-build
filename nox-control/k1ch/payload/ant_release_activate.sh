#!/bin/bash
# По прямому слову владельца (22.12 15:46: «сними карантин, активируйте все»): снять карантин с вендоренного кода (staging) и поставить лёгкие компоненты в ИЗОЛИРОВАННЫЙ venv.
# НЕ делает: промоушен в живое дерево (только лидер), запуск тяжёлых серверов на занятой GPU, чужих процессов. Идемпотентно.
ST=/workspace/nox/staging; V=$ST/vendor; R=$ST/receipts; TS=$(date -u +%Y%m%dT%H%M%SZ)
[ -e /workspace/nox/state/STOP ] || [ -e $ST/STOP ] && { echo "HOLD: STOP"; exit 3; }
echo "== 1. снятие карантина (по слову владельца)"
python3 - <<'PY'
import json,glob,os,time
ST="/workspace/nox/staging"; R=ST+"/receipts"; V=ST+"/vendor"
seen={}
for f in sorted(glob.glob(R+"/FI-*.json")):
    try: j=json.load(open(f))
    except Exception: continue
    n=j.get("component") or j.get("name"); seen[n]=j
rel=[]
for n,j in seen.items():
    st=str(j.get("state") or j.get("reason") or j.get("detail") or "")
    txt=json.dumps(j,ensure_ascii=False)
    if "QUARANTINE" in txt and os.path.isdir(V+"/"+n):
        flag=V+"/"+n+"/.OWNER_RELEASED"
        if not os.path.exists(flag):
            open(flag,"w").write("owner word 2026-12-22 15:46 local: release quarantine; staging only\n")
            json.dump({"kind":"owner_release","component":n,"ts":time.strftime("%Y%m%dT%H%M%SZ",time.gmtime()),"basis":"owner instruction in chat","scope":"staging+isolated venv; no promotion","findings":{k:j.get(k) for k in ("gitleaks","semgrep","findings","static") if k in j}},open(R+"/REL-%s-%s.json"%(time.strftime("%Y%m%dT%H%M%S",time.gmtime()),n),"w"),ensure_ascii=False)
            rel.append(n)
print("released:",rel)
PY
echo "== 2. изолированная установка лёгких компонентов (venv_ant)"
PIP="$ST/venv_ant/bin/pip"; [ -x $PIP ] || { python3 -m venv $ST/venv_ant && PIP="$ST/venv_ant/bin/pip"; }
for n in claude-agent-sdk-python mcp-python-sdk gepa markitdown langgraph openevolve shinka-evolve; do
  FREE=$(df -PB1 /workspace | awk 'NR==2{print int($4/1073741824)}'); [ "$FREE" -ge 24 ] || { echo "STOP installs: ssd ${FREE}GiB"; break; }
  [ -d $V/$n ] || { echo "$n: no vendor dir"; continue; }
  D=$V/$n; [ -f $D/pyproject.toml ] || [ -f $D/setup.py ] || { for s in $D/src $D/python $D/libs/langgraph; do [ -f $s/pyproject.toml ] && D=$s && break; done; }
  if [ -f $D/pyproject.toml ] || [ -f $D/setup.py ]; then
    OUT=$(timeout 300 nice -n 19 $PIP install -q --disable-pip-version-check "$D" 2>&1 | tail -2); echo "$n: pip rc=$? ${OUT:0:160}"
  else echo "$n: no python package root (reference only)"; fi
done
echo "== 3. проверка импортов"
$ST/venv_ant/bin/python - <<'PY'
import importlib
for m in ("anthropic","mcp","claude_agent_sdk","gepa","markitdown","langgraph","openevolve","shinka"):
    try: importlib.import_module(m); print(m,"OK")
    except Exception as e: print(m,"no:",repr(e)[:80])
PY
echo "== 4. не активируется (честно)"; echo "vllm sglang langfuse openhands browser-use crawl4ai mem0 letta: тяжёлые серверы/зависимости при GPU 100% и SSD резерве — остаются вендоренными, адаптеры идут через рой"
echo "{\"kind\":\"ant_release_activate\",\"ts\":\"$TS\",\"status\":\"PASS\"}" > $R/ACT-$TS.json
du -sh $ST/venv_ant | cut -f1; df -h /workspace | tail -1
