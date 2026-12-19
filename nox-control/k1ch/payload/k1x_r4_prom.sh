#!/bin/bash
N=/workspace/nox
grep -A4 "program:nox_proposal_promoter" /etc/supervisor/conf.d/*.conf | grep -E "command|directory" | cut -c1-200
f=$(grep -A4 "program:nox_proposal_promoter" /etc/supervisor/conf.d/*.conf | grep -o "/workspace/nox/[A-Za-z0-9_/.-]*\.py" | head -1); echo "file=$f"
grep -nE "IsADirectory|read_text|open\(|rglob|os.walk|iterdir|glob" $f | head -14 | cut -c1-170
tail -c 600 $N/logs/pods/nox_proposal_promoter.log 2>/dev/null | cut -c1-300
