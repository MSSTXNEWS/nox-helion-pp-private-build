#!/bin/bash
# По слову владельца (22.12 16:33): «всё старое удали, установленное и мусор удали, код — полезный по Парето». Удаляю ТОЛЬКО свои артефакты в staging по явным путям.
# НЕ трогаю: веса/каскад/warm, живой сайт, файлы лидера (tmp/*, state/*), текущую панель. Печатаю список и размеры ДО.
ST=/workspace/nox/staging; W=/workspace/nox/web/site
[ -e /workspace/nox/state/STOP ] || [ -e $ST/STOP ] && { echo "HOLD: STOP"; exit 3; }
b=$(df -PB1 /workspace | awk 'NR==2{print $4}')
echo "до: free=$(echo "scale=1;$b/1073741824"|bc) GiB"
# 1. запретить повторное скачивание убранного
python3 - <<'PY'
import json,os
p="/workspace/nox/staging/state/fi_skip.json"; os.makedirs(os.path.dirname(p),exist_ok=True)
s=set(); 
try: s=set(json.load(open(p)))
except Exception: pass
s|={"vllm","sglang","openhands","langfuse","claude-cookbooks","crawl4ai","mem0","langgraph","browser-use","letta","anthropic-quickstarts"}
json.dump(sorted(s),open(p,"w")); print("fi_skip:",sorted(s))
PY
# 2. вендор: тяжёлое/ненужное (всё воспроизводимо повторным клоном)
for n in vllm sglang openhands langfuse claude-cookbooks crawl4ai mem0 langgraph browser-use letta anthropic-quickstarts gitleaks; do
  [ -d $ST/vendor/$n ] && { du -sh $ST/vendor/$n | cut -f1 | tr '\n' ' '; echo "rm vendor/$n"; rm -rf "$ST/vendor/$n"; }
done
# 3. venv: пересобрать по Парето (только то, что рой/самописание реально использует)
[ -d $ST/venv_ant ] && { du -sh $ST/venv_ant | cut -f1 | tr '\n' ' '; echo "rm venv_ant (пересобираю)"; rm -rf "$ST/venv_ant"; }
python3 -m venv $ST/venv_ant && for pkg in anthropic mcp gepa markitdown; do timeout 300 nice -n 19 $ST/venv_ant/bin/pip install -q --disable-pip-version-check $pkg 2>&1 | tail -1; done
for n in openevolve claude-agent-sdk-python; do [ -d $ST/vendor/$n ] && timeout 300 nice -n 19 $ST/venv_ant/bin/pip install -q --disable-pip-version-check $ST/vendor/$n 2>&1 | tail -1; done
$ST/venv_ant/bin/python -c "
import importlib
for m in ('anthropic','mcp','gepa','markitdown','openevolve','claude_agent_sdk'):
    try: importlib.import_module(m); print(m,'OK')
    except Exception as e: print(m,'no',repr(e)[:60])"
# 4. старые копии панели (оставляю новейшую для отката), бэкапы кода, дубль-needs
ls -dt $W/panel.prev.* 2>/dev/null | tail -n +2 | while read d; do echo "rm $d"; rm -rf "$d"; done
for f in $ST/selfloop/*.bak* $ST/selfloop/__pycache__ $ST/selfloop/once.log $ST/selfloop/one755.log $ST/selfloop/loop_w.log $ST/selfloop/fi2.log; do [ -e "$f" ] && { echo "rm $f"; rm -rf "$f"; }; done
python3 - <<'PY'
import os,hashlib,glob
d="/workspace/nox/staging/needs"; seen={}; rm=0
for f in sorted(glob.glob(d+"/*"),key=os.path.getmtime,reverse=True):
    try: h=hashlib.sha1(open(f,"rb").read()).hexdigest()
    except Exception: continue
    if h in seen: os.remove(f); rm+=1
    else: seen[h]=f
print("needs: unique",len(seen),"duplicates removed",rm)
PY
a=$(df -PB1 /workspace | awk 'NR==2{print $4}')
echo "после: free=$(echo "scale=1;$a/1073741824"|bc) GiB (освобождено $(echo "scale=2;($a-$b)/1073741824"|bc) GiB)"
echo "== кандидаты, которые НЕ мои (не удаляю без указания пути):"; du -sh /workspace/nox/tmp 2>/dev/null; ls -S /workspace/nox/tmp 2>/dev/null | head -5
echo "{\"kind\":\"cleanup_pareto\",\"ts\":\"$(date -u +%Y%m%dT%H%M%SZ)\",\"basis\":\"owner word 22.12 16:33\"}" > $ST/receipts/CLN-$(date -u +%Y%m%dT%H%M%S).json
