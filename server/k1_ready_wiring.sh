N=/workspace/nox
echo ==TSV; f=$(ls $N/state/READY_WIRING_CHECK_20261219.tsv $N/config/READY_WIRING_CHECK_20261219.tsv 2>/dev/null|head -1); echo $f; head -3 "$f"; echo; wc -l "$f"
awk -F'\t' 'NR>1{c[$NF]++} END{for(k in c)print c[k],k}' "$f" | sort -rn | head -12
echo ==NOT; grep -viE 'ok|wired|pass|done' "$f" | head -40 | cut -c1-200
echo ==JSON; python3 - <<'PY'
import json,glob
p=glob.glob('/workspace/nox/config/READY_INTEGRATION_20261219.json')[0]
d=json.load(open(p)); print(type(d).__name__, list(d)[:15] if isinstance(d,dict) else len(d))
PY
ls $N/config/ready_integration.d | head -20; ls $N/config/ready_integration.d | wc -l
