#!/bin/bash
# Загрузка недостающего Anthropic-кода + проверка лицензий скиллов + активация (needs для роя) + изолированная установка SDK/MCP. Живое дерево не трогает.
ST=/workspace/nox/staging; P=$(dirname "$(readlink -f "$0")")
[ -e /workspace/nox/state/STOP ] || [ -e $ST/STOP ] && { echo "HOLD: STOP"; exit 3; }
FREE=$(df -PB1 /workspace | awk 'NR==2{print int($4/1073741824)}'); [ "$FREE" -ge 23 ] || { echo "HOLD ssd ${FREE}GiB"; exit 3; }
cp $P/fetch_integrate.py $ST/selfloop/fetch_integrate.py
cd $ST/selfloop && FI_MAX_REPO_MB=250 timeout 900 nice -n 19 python3 fetch_integrate.py --once --only claude-plugins-official,anthropic-sdk-python,anthropic-sdk-typescript,claude-code-action 2>&1 | tail -12
echo "== LICENSE skills"; for d in $ST/vendor/anthropic-skills/skills/*/; do f=$(ls $d | grep -i '^licen' | head -1); printf "%s: " $(basename $d); [ -n "$f" ] && head -3 $d$f | tr '\n' ' ' | cut -c1-90 || echo "no license file"; echo; done 2>/dev/null | head -30
echo "== root LICENSE"; head -3 $ST/vendor/anthropic-skills/LICENSE* 2>/dev/null | cut -c1-90
echo "== FI receipts new"; ls -t $ST/receipts/FI-* 2>/dev/null | head -6
echo "== needs ANT/FI"; ls $ST/needs | grep -ciE "INT-|ANT-"; 
echo "== isolated venv"; python3 -m venv $ST/venv_ant >/dev/null 2>&1 && nice -n 19 $ST/venv_ant/bin/pip install -q --disable-pip-version-check anthropic mcp 2>&1 | tail -2; $ST/venv_ant/bin/python -c "import anthropic,mcp;print('anthropic',anthropic.__version__,'mcp ok')" 2>&1 | tail -1; du -sh $ST/venv_ant | cut -f1
df -h /workspace | tail -1
