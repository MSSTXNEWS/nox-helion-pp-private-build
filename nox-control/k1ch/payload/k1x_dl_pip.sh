#!/bin/bash
# фон: запускает pip-установку в venv_pkg (НЕ боевой), ограничения на пины
N=/workspace/nox; P=$N/venv_pkg/bin; D=$N/state/k1x_dl; mkdir -p $D; B=$N/swap/conf_backup
nohup nice -n 19 ionice -c3 bash -c '
P='$P'; D='$D'; B='$B'
$P/pip freeze > $B/venv_pkg_freeze_pre_k1x_$(date +%s).txt
$P/pip freeze | grep -iE "^(torch|transformers|numpy|onnxruntime|json-repair|llm-guard|llm_guard|pydantic|tokenizers|huggingface-hub)==" > $D/constraints.txt
echo "json-repair==0.44.1" >> $D/constraints.txt
cat $D/constraints.txt | tr "\n" " "; echo
for pk in presidio-analyzer presidio-anonymizer gliner flashrank bm25s rerankers fastembed usearch duckdb lancedb dbos fastmcp dspy langgraph huey tenacity apscheduler prometheus-client psutil py-spy pyzmq opentelemetry-sdk litellm; do
  s=$(date +%s); out=$($P/pip install -q -c $D/constraints.txt --disable-pip-version-check "$pk" 2>&1 | tail -2 | tr "\n" " " | cut -c1-200); rc=$?
  v=$($P/pip show "$pk" 2>/dev/null | awk "/^Version/{v=\$2}/^License/{l=\$0}END{print v}")
  lic=$($P/python - "$pk" <<PY
import sys,importlib.metadata as m
try:
  md=m.metadata(sys.argv[1]); print((md.get("License-Expression") or md.get("License") or [c for c in md.get_all("Classifier",[]) if "License" in c][:1] or "?")[:60] if False else (md.get("License-Expression") or (md.get("License") or "")[:60] or ([c for c in (md.get_all("Classifier") or []) if "License" in c] or ["?"])[0]))
except Exception as e: print("?")
PY
)
  printf "%s\t%s\t%s\t%s\t%s\n" "$pk" "${v:-MISSING}" "$lic" "$(( $(date +%s)-s ))s" "$out" >> $D/pip_receipts.tsv
done
$P/pip check > $D/pip_check.txt 2>&1; echo done > $D/pip_done
' > $D/pip_run.log 2>&1 &
echo started
