#!/bin/bash
# По слову владельца (22.12 16:07: «устанавливай абсолютно весь код»): доустановить всё, что помещается, в ИЗОЛИРОВАННЫЙ venv_ant. Охрана: SSD свободно ≥24 ГиБ после каждой установки (канон RES: резерв 22–23), nice 19.
ST=/workspace/nox/staging; PIP=$ST/venv_ant/bin/pip; PY=$ST/venv_ant/bin/python
[ -e /workspace/nox/state/STOP ] || [ -e $ST/STOP ] && { echo "HOLD: STOP"; exit 3; }
free(){ df -PB1 /workspace | awk 'NR==2{printf "%.1f", $4/1073741824}'; }
echo "start free=$(free) GiB, venv=$(du -sh $ST/venv_ant | cut -f1)"
for pkg in langfuse markitdown langgraph mem0ai browser-use crawl4ai letta openhands-ai; do
  F=$(free); awk "BEGIN{exit !($F>=26)}" || { echo "STOP before $pkg: free=${F} GiB (<26: оставляю запас на установку)"; break; }
  OUT=$(timeout 420 nice -n 19 $PIP install -q --disable-pip-version-check "$pkg" 2>&1 | tail -1); RC=$?
  echo "$pkg: ${OUT:0:140} | free=$(free) GiB"
done
echo "== импорты"; $PY - <<'PY'
import importlib
for m in ("anthropic","mcp","claude_agent_sdk","gepa","openevolve","shinka","langfuse","markitdown","langgraph","mem0","browser_use","crawl4ai","letta"):
    try: importlib.import_module(m); print(m,"OK")
    except Exception as e: print(m,"no:",repr(e)[:70])
PY
echo "== не ставится по месту: vllm, sglang (torch+CUDA, >5 ГиБ каждый), openhands-ai если выше STOP"
du -sh $ST/venv_ant | cut -f1; df -h /workspace | tail -1
