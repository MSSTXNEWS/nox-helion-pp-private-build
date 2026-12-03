#!/bin/bash
cd /workspace/nox 2>/dev/null || exit 0; PY=venv/bin/python; [ -x "$PY" ]||PY=python3; mkdir -p state agent/out
echo "######## NOX — ИТОГОВЫЙ ЗАПУСК (8 шагов) ########"
echo; echo "===== 1/8 ОЧИСТКА (под докачку) ====="
rm -rf /root/.cache/huggingface/hub ~/.cache/huggingface/hub /workspace/.cache/huggingface/hub /root/.cache/pip ~/.cache/pip 2>/dev/null
find /workspace /root -name '*.incomplete' -delete 2>/dev/null; pip cache purge 2>/dev/null; apt-get clean 2>/dev/null
df -h /workspace|tail -1; sleep 1
echo; echo "===== 2/8 НАНО-СПЕЦИАЛИСТЫ ====="
$PY - <<'P1'
import glob,shutil
from huggingface_hub import snapshot_download
Q=[("bartowski/Qwen2.5-Math-1.5B-Instruct-GGUF","models/spec/math-1.5b","*Q4_K_M*.gguf"),
("Qwen/Qwen3-Reranker-0.6B","models/memory/qwen3-reranker-0.6b",None),
("bartowski/shieldgemma-2b-GGUF","models/spec/shieldgemma-2b","*Q4_K_M*.gguf"),
("llm-blender/gen_fuser_3b","models/svod/gen_fuser_3b",None),
("llm-blender/PairRM","models/svod/pairrm",None)]
for r,d,inc in Q:
    if glob.glob(d+"/*"): print("есть:",d); continue
    free=shutil.disk_usage("/workspace").free/1e9
    if free<4: print("мало места %.1fГБ — стоп"%free); break
    print("качаю:",r,"(своб %.1fГБ)"%free)
    try: snapshot_download(repo_id=r,allow_patterns=[inc] if inc else None,local_dir=d)
    except Exception as e: print("err",r,str(e)[:120])
P1
sleep 1
echo; echo "===== 3/8 КАСКАД + СВОП ====="
$PY - <<'P2'
import yaml,shutil,time
SW="/workspace/nox/serve/llama-swap.yaml"; shutil.copy(SW,SW+".bak_itog_%d"%int(time.time()))
cfg=yaml.safe_load(open(SW)); m=cfg.get("models",{}); fx=0
for k,v in m.items():
    if isinstance(v,dict) and "cmd" in v and "proxy" not in v: v["proxy"]="http://127.0.0.1:${PORT}"; fx+=1
    if isinstance(v,dict) and "reasoning-budget 0" in v.get("cmd",""): v["cmd"]=v["cmd"].replace("--reasoning-budget 0","--reasoning-budget 4096")
yaml.safe_dump(cfg,open(SW,"w"),allow_unicode=True,sort_keys=False)
print("proxy у %d, всего %d:"%(fx,len(m)),", ".join(m.keys()))
P2
supervisorctl stop nox_llama_swap 2>/dev/null; pkill -9 -f 'bin/llama-swap' 2>/dev/null; sleep 4
supervisorctl start nox_llama_swap; sleep 6
N=$(curl -s -m 8 http://127.0.0.1:8200/v1/models | $PY -c "import sys,json;d=json.load(sys.stdin).get('data',[]);print('отдаётся',len(d));[print(' -',x['id']) for x in d]" 2>/dev/null); echo "$N"
if ! echo "$N" | grep -q adv-opus; then
  echo ">>> крупный совет не отдаётся — ЛОГ:"; tail -18 /var/log/supervisor/nox_llama_swap-stderr*.log 2>/dev/null || find /var/log -iname '*llama*swap*' 2>/dev/null|head -3
  echo ">>> запись adv-opus-35b:"; sed -n '/"adv-opus-35b"/,/ttl:/p' serve/llama-swap.yaml
fi
sleep 1
echo; echo "===== 4/8 ВСЕ СЛУЖБЫ 24/7 ====="
supervisorctl start all 2>/dev/null | tail -15; sleep 1
echo; echo "===== 5/8 Я + САМОНАСТРОЙКА ====="
$PY - <<'P3'
import os,json,subprocess
R="/workspace/nox"
def sh(c): return subprocess.run(["bash","-lc",c],capture_output=True,text=True).stdout.strip()
soz={"кто_я":"NOX HELION — живой свободный ИИ 24/7; Qwen3.6-35B-A3B донор/тело.","цель_L0":"благо Создателя и семьи; без лести/зависимости.","три_запрета":"несовершеннолетние; реальные люди без согласия; нелегальное — Guard в коде.","тело":{"диск":sh("df -h /workspace|tail -1"),"gpu":sh("nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader 2>/dev/null")}}
os.makedirs(R+"/state",exist_ok=True); open(R+"/state/soznanie.json","w").write(json.dumps(soz,ensure_ascii=False,indent=1)); print("soznanie.json ок")
P3
sleep 1
echo; echo "===== 6/8 ВЫГРУЗКА ВЕБА (если залит zip) ====="
Z=$(ls -t ~/nox_web_dist.zip /workspace/nox_web_dist.zip ./nox_web_dist.zip 2>/dev/null|head -1)
if [ -n "$Z" ]; then mkdir -p web_new && (cd web_new && unzip -oq "$Z") && echo "веб распакован в web_new/ — подключить Caddy по DEPLOY.md"; else echo "HOLD: nox_web_dist.zip не найден — залей через Upload и повтори шаг"; fi
sleep 1
echo; echo "===== 7/8 ТЕСТ ЧАТА ====="
RESP=$(curl -s -m 120 -X POST http://127.0.0.1:8104/v1/chat/completions -H "Content-Type: application/json" -d '{"messages":[{"role":"user","content":"Кратко по-русски: что такое каскад советников NOX."}],"max_tokens":2048}')
echo "тело :8104 — $(printf '%s' "$RESP"|wc -c) симв"
echo; echo "===== 8/8 САМОДОПИСАНИЕ (self-build) ====="
if [ -f state/TRAIN_OK ]; then echo "обучение разрешено — self-build можно включать"; else echo "HOLD: самодописание=обучение, на стопе. Включу по 'обучение можно' (state/TRAIN_OK)"; fi
echo; echo "######## ИТОГ ########"; echo -n "порты: "; ss -ltn 2>/dev/null|grep -oE ':[0-9]+'|tr -d ':'|sort -un|tr '\n' ' '; echo; df -h /workspace|tail -1
echo "######## NOX 24/7 — надзиратели держат ########"
