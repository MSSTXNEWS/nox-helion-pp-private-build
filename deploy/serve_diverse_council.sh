#!/bin/bash
# РАЗНОРОДНЫЙ совет: тело и :8097 = Qwen3.6-35B (одна семья -> «совет говорит сам с собой»). Поднимаем 2-3 МАЛЫХ советника ДРУГИХ семейств
# одновременно (влезают рядом с телом), без llama-swap, без kill гвардов, без -ngl (билд сам вписывает слои). Откат: перезапуск reroute_live_advisor.sh.
cd /workspace/nox 2>/dev/null || exit 1
PY=/workspace/nox/venv/bin/python; [ -x "$PY" ] || PY=python3
OUT=/workspace/nox/logs/diverse_council.txt; mkdir -p /workspace/nox/logs; exec >"$OUT" 2>&1
echo "=== DIVERSE COUNCIL $(date -u +%FT%TZ) ==="
BIN=/workspace/nox/bin/llama-server
FREE=$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits 2>/dev/null | awk '{s+=$1} END{printf "%.1f", s/1024}'); FREE=${FREE:-0}
echo "-- свободный VRAM: ${FREE} ГБ --"

echo "-- инвентарь + выбор (по семействам из имён файлов) --"
PLAN=/workspace/nox/state/diverse_plan.json
FREE_GB=$FREE $PY - <<'PYEOF' || echo "plan-error"
import os, re, glob, json
free = float(os.environ.get("FREE_GB") or 0)
FAM = [("qwq","qwq"),("deepseek","deepseek"),("llama","llama"),("mistral","mistral"),("mixtral","mistral"),("gemma","gemma"),("phi","phi"),
       ("glm","glm"),("yi-","yi"),("yi_","yi"),("command-r","command-r"),("cohere","command-r"),("granite","granite"),("olmo","olmo"),
       ("smollm","smollm"),("internlm","internlm"),("falcon","falcon"),("nemotron","nemotron"),("minicpm","minicpm"),("codestral","mistral"),("qwen","qwen")]
SKIP = re.compile(r"mmproj|embed|rerank|bge|skywork|nli|clip|vocab|whisper|tts|draft", re.I)
def fam(s):
    s = s.lower()
    for k, v in FAM:
        if k in s: return v
    return "other"
def groups():
    seen = {}
    import fnmatch
    allg = []
    for root, dirs, files in os.walk("/workspace/nox/models"):
        if "/_to_delete" in root or "/flux" in root: continue                  # карантин и image-gen не советники
        for f in files:
            if f.endswith(".gguf"): allg.append(os.path.join(root, f))
    for p in sorted(allg):
        b = os.path.basename(p)
        m = re.search(r"-(\d+)-of-(\d+)\.gguf$", b)
        if m and m.group(1) != "00001" and int(m.group(1)) != 1: continue      # шарды: берём первый, размер суммируем
        if SKIP.search(p): continue
        sz = os.path.getsize(p)
        if m:
            pre = p[:m.start()]; sz = sum(os.path.getsize(x) for x in glob.glob(pre + "-*-of-*.gguf"))
        seen[p] = sz / 2**30
    return seen
inv = [{"path": p, "gb": round(g, 1), "family": fam(p), "body": "/models/body/" in p} for p, g in groups().items()]
print("  всего gguf:", len(inv))
for x in sorted(inv, key=lambda x: (x["family"], x["gb"])): print("  %-9s %6.1f ГБ  %s" % (x["family"], x["gb"], x["path"]))
budget = max(free - 3.0, 0)           # 3 ГБ запас
big = [x for x in inv if x["family"] != "qwen"]
small = sorted([x for x in big if 2 <= x["gb"] <= 10], key=lambda x: -x["gb"])   # <=14B в кванте ~ <=10 ГБ; крупнее из малых — сильнее
chosen, fams, used = [], set(), 0.0
for x in small:
    if x["family"] in fams or len(chosen) >= 3: continue
    if used + x["gb"] + 1.5 > budget: continue      # +1.5 ГБ KV при -c 8192
    chosen.append(x); fams.add(x["family"]); used += x["gb"] + 1.5
mode = "small-diverse"
if not chosen:                                       # только крупные: ОДНА разносемейная большая; :8097 остаётся сильным Qwen
    bigs = sorted([x for x in big if x["gb"] > 10], key=lambda x: x["gb"])
    if bigs: chosen = [bigs[0]]; mode = "one-big-diverse (авто-вписывание слоёв, частично CPU)"
    else: mode = "none (нет моделей других семейств)"
SLOTS = ["glm", "coder", "qwq", "cascade"]
pref = lambda x: ("glm" if x["family"] == "glm" else "qwq" if x["family"] in ("qwq",) or "r1" in x["path"].lower() else "coder" if re.search("coder|code|deepseek", x["path"].lower()) else None)
plan, free_slots = [], list(SLOTS)
for x in chosen:
    s = pref(x)
    if s not in free_slots: s = free_slots[0] if free_slots else None
    if not s: continue
    free_slots.remove(s); plan.append(dict(x, slot=s, port=8181 + len(plan)))
print("  режим:", mode, "| бюджет %.1f ГБ" % budget)
for x in plan: print("  ВЫБРАН: слот=%s порт=%d семейство=%s %.1fГБ %s" % (x["slot"], x["port"], x["family"], x["gb"], x["path"]))
os.makedirs(os.path.dirname("/workspace/nox/state/diverse_plan.json"), exist_ok=True)
json.dump(plan, open("/workspace/nox/state/diverse_plan.json", "w"), ensure_ascii=False)
PYEOF

echo "-- запуск выбранных советников --"
ENVV=""; POOL="opus"; UP=""
while IFS=$'\t' read -r SLOT PORT GGUF FAMILY; do
  [ -n "$SLOT" ] || continue
  if curl -s -m3 -o /dev/null http://127.0.0.1:$PORT/health; then echo "  :$PORT уже жив ($SLOT)"; else
    setsid nohup $BIN -m "$GGUF" --host 127.0.0.1 --port $PORT --alias "$SLOT-$FAMILY" -c 8192 > /workspace/nox/logs/div_$PORT.log 2>&1 < /dev/null &
    for i in $(seq 1 60); do sleep 5; curl -s -m3 http://127.0.0.1:$PORT/health | grep -q ok && break; done
  fi
  if curl -s -m3 http://127.0.0.1:$PORT/health | grep -q ok; then
    echo "  OK   :$PORT $SLOT [$FAMILY] $(grep -ciE 'offloaded' /workspace/nox/logs/div_$PORT.log 2>/dev/null) offload-строк: $(grep -iE 'offloaded .* layers' /workspace/nox/logs/div_$PORT.log | tail -1)"
    ENVV="$ENVV NOX_$(echo $SLOT | tr a-z A-Z)_URL=http://127.0.0.1:$PORT"; POOL="$POOL,$SLOT"; UP="$UP $SLOT:$FAMILY"
  else
    echo "  FAIL :$PORT $SLOT [$FAMILY] -> ошибки:"; grep -iE "error|CUDA|out of memory|failed" /workspace/nox/logs/div_$PORT.log | tail -4
  fi
done < <($PY -c "import json;[print('\t'.join([x['slot'],str(x['port']),x['path'],x['family']])) for x in json.load(open('/workspace/nox/state/diverse_plan.json'))]" 2>/dev/null)
POOL="$POOL,body"
echo "-- пул: $POOL | живые разносемейные:$UP --"

echo "-- мозг: opus=:8097 (сильный Qwen), остальные слоты = другие семейства --"
export NOX_BODY_URL=http://127.0.0.1:8104 NOX_OPUS_URL=http://127.0.0.1:8097
for kv in $ENVV; do export "$kv"; done
export NOX_COUNCIL_POOL="$POOL" NOX_VRAM_GB=40 NOX_ADVISOR_DEADLINE=240 NOX_SVOD_GRACE=60 NOX_SVOD_MOA=opus \
       NOX_SVOD_SELECT=1 NOX_SELFCONSIST=3 NOX_VERIFY=1
$PY control_repo/deploy/razum/brain_boot.py >/dev/null 2>&1
# topology мог пометить слоты down (скан портов не знает наших алиасов) -> явно поднимаем их в topology; откат = следующий brain_boot
$PY - <<'PYEOF'
import json, os
f = "/workspace/nox/state/nox_topology.json"
try:
    t = json.load(open(f)); a = t.setdefault("advisors", {})
    for k, v in os.environ.items():
        if k.startswith("NOX_") and k.endswith("_URL") and k[4:-4].lower() in ("glm", "coder", "qwq", "cascade", "opus"):
            n = k[4:-4].lower(); p = int(v.rsplit(":", 1)[1])
            a[n] = {"status": "up", "url": v, "model": n, "via": "direct", "kind": "resident", "vram_gb": 8, "port": p, "why": "diverse_council"}
    json.dump(t, open(f, "w"), ensure_ascii=False)
    print("  topology: UP =", [k for k, v in a.items() if v.get("status") == "up"])
except Exception as e: print("  topology patch skip:", e)
PYEOF

RZDIR=/workspace/nox/razum; [ -f "$RZDIR/razum_service.py" ] || RZDIR=/workspace/nox/deploy/razum
cp -f control_repo/deploy/razum/*.py "$RZDIR/" 2>/dev/null
fuser -k 8790/tcp 2>/dev/null; sleep 1
( cd "$RZDIR" && nohup "$PY" razum_service.py > /workspace/nox/logs/razum.log 2>&1 & )   # env уже экспортирован выше
sleep 8

echo "-- ТЕСТ СОВЕТА depth=3 --"
A=$(curl -s -m420 -X POST localhost:8790/chat -H 'Content-Type: application/json' -d '{"q":"в чём смысл жизни, кратко но глубоко","source":"owner","depth":3}')
printf '%s' "$A" | $PY -c "import sys,json;d=json.load(sys.stdin);adv=d.get('advisors') or {};print('  path       :',d.get('path'));print('  ОТВЕТИЛИ   :',adv.get('answered'));print('  РАЗЛОЖИЛ   :',(d.get('decomp') or '')[:160]);print('  selected   :',d.get('selected'));print('  selfconsist:',d.get('selfconsist'));print('  verified   :',d.get('verified'));print('  РЕФАЙН     :',d.get('refined'));print('  stages     :',{k:v for k,v in (d.get('stages') or {}).items() if k in ('select','moa','fuse','final')});print('  ОТВЕТ      :',(d.get('final') or '')[:700])" 2>/dev/null || { echo '  (сырой ответ):'; printf '%s' "$A" | head -c 500; }
echo
echo "=== ГОТОВО $(date -u +%FT%TZ) ==="
