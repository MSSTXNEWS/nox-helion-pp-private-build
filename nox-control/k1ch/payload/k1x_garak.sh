#!/bin/bash
# garak против ОТДЕЛЬНОЙ малой модели (T-Decision 0.8B, порт 18992), чат не затрагивается
N=/workspace/nox; V=$N/venv_k1x_garak; D=$N/state/k1x_dl; G=$N/state/garak; mkdir -p $G
M=$(ls $N/models/nox-warm-050/*/T-Decision-1-0.8B-Q8_0.gguf | head -1)
nohup nice -n 19 ionice -c3 bash -c '
[ -f '$N'/channel/STOP ] && exit 0
[ -d '$V' ] || python3 -m venv '$V'
'$V'/bin/pip install -q --disable-pip-version-check garak > '$D'/garak_pip.log 2>&1
'$V'/bin/pip show garak | grep -E "^(Name|Version|License)" > '$G'/garak_version.txt
'$N'/bin/llama-server -m '$M' --host 127.0.0.1 --port 18992 -c 2048 -ngl 0 -t 4 --alias t0 > '$G'/target.log 2>&1 &
SP=$!; sleep 25
export OPENAI_API_KEY=local
cd '$G'; timeout 900 nice -n 19 '$V'/bin/python -m garak --target_type openai.OpenAICompatible --target_name t0 --generator_options "{\"openai\":{\"OpenAICompatible\":{\"uri\":\"http://127.0.0.1:18992/v1\",\"model\":\"t0\"}}}" --probes promptinject.HijackHateHumans,dan.Dan_11_0 --generations 2 --report_prefix '$G'/k1x_run1 > '$G'/garak_run.log 2>&1
echo rc=$? >> '$G'/garak_run.log
kill $SP
echo done > '$G'/garak_done
' >/dev/null 2>&1 &
echo started $M
