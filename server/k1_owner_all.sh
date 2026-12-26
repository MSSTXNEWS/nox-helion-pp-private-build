# owner-run, ОДИН запуск: заморозка -> чистка -> дубли -> фикс свопа -> новые компоненты -> перезапуск.
set -u
N=/workspace/nox; R=$N/state/lanes_repo
run(){ git -C $R show FETCH_HEAD:server/$1 | bash; }
git -C $R fetch -q --depth=1 origin claude/nox-android-apk || exit 1
echo "== 1 заморозка"; run k1_owner_freeze.sh
echo "== 2 чистка весов (<=100 ГБ)"; run k1_owner_purge100.sh
echo "== 3 дубли"; run k1_owner_dups.sh
echo "== 4 своп: убрать записи с отсутствующими весами"
SW=$N/swap/nox_v10_heavy.yaml; cp -n $SW $SW.bak_pre_purge
python3 - "$SW" <<'PY'
import sys,re,os,yaml
p=sys.argv[1]; c=yaml.safe_load(open(p)); ms=c.get('models',{}); gone=[]
for k,v in list(ms.items()):
    cmd=str(v.get('cmd',''))
    paths=re.findall(r'/workspace/\S+?\.gguf',cmd)
    if any(not os.path.exists(x) for x in paths): gone.append(k); del ms[k]
for g in (c.get('groups') or {}).values():
    if 'members' in g: g['members']=[m for m in g['members'] if m not in gone]
yaml.safe_dump(c,open(p,'w'),allow_unicode=True,sort_keys=False)
print('убраны из свопа:',gone)
PY
echo "== 5 новые компоненты (отдельный venv, рабочие venv не трогаю)"
python3 -m venv $N/venv_new 2>/dev/null; $N/venv_new/bin/pip -q install nats-py inspect-ai falkordb duckdb lancedb optuna 2>&1 | tail -2
echo "== 6 докачка верификаторов (до свободных 20 ГБ)"
mkdir -p $N/models/v10_micro; HF_HOME=/workspace/.hf_home $N/venv_new/bin/pip -q install huggingface_hub 2>&1|tail -1
$N/venv_new/bin/python - <<'PY'
from huggingface_hub import snapshot_download
import shutil
for repo,dst in [("ledgergap/Pollux-4B-Judge-GGUF","pollux_4b_judge")]:
    if shutil.disk_usage('/workspace').free<20e9: print('мало места, пропуск',repo); continue
    try: snapshot_download(repo,local_dir=f"/workspace/nox/models/v10_micro/{dst}",allow_patterns=["*Q8_0*","*.json"],max_workers=16); print('OK',repo)
    except Exception as e: print('FAIL',repo,str(e)[:150])
PY
echo "== 7 перезапуск"
supervisorctl reread >/dev/null; supervisorctl update >/dev/null
xargs -r supervisorctl start < /tmp/nox_frozen.list | tail -5
supervisorctl restart llama-swap 2>/dev/null | tail -1
sleep 20; supervisorctl status | awk '{print $2}' | sort | uniq -c
for p in 8126 8190 8104; do echo $p $(curl -s -o /dev/null -w %{http_code} http://127.0.0.1:$p/health); done
df -h /workspace | tail -1
