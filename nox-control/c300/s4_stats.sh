echo "K1: s4_stats"
N=/workspace/nox; L=$N/state/chat_fast.log
echo "log_lines=$(wc -l < $L) size=$(stat -c %s $L)"
python3 - <<'PY'
import re,statistics as S
L="/workspace/nox/state/chat_fast.log"
rows=[];cur=None
for ln in open(L,errors="ignore"):
    m=re.match(r"(\d\d):(\d\d):\d\d msgs=(\d+) chars=(\d+)",ln)
    if m: cur={"h":int(m.group(1)),"msgs":int(m.group(3)),"chars":int(m.group(4))};rows.append(cur);continue
    m=re.search(r"первый токен ([\d.]+)",ln)
    if m and cur is not None: cur["ttft"]=float(m.group(1))
def st(v):
    v=sorted(v); 
    return "n=%d med=%.2f p25=%.2f p75=%.2f p90=%.2f max=%.1f"%(len(v),v[len(v)//2],v[len(v)//4],v[int(len(v)*.75)],v[min(len(v)-1,int(len(v)*.9))],v[-1]) if v else "n=0"
t=[r["ttft"] for r in rows if "ttft" in r]
print("TTFT all",st(t)); print("no_first_token=%d of %d"%(sum(1 for r in rows if "ttft" not in r),len(rows)))
for lo,hi in((0,3000),(3000,3600),(3600,99999)): print("chars %d-%d"%(lo,hi),st([r["ttft"] for r in rows if "ttft" in r and lo<=r["chars"]<hi]))
for lo,hi in((0,3),(3,99)): print("msgs %d-%d"%(lo,hi),st([r["ttft"] for r in rows if "ttft" in r and lo<=r["msgs"]<hi]))
last=[r["ttft"] for r in rows[-200:] if "ttft" in r]; print("last200",st(last))
PY
for f in $N/logs/body*.log $N/state/body*.log $N/ops/body*.log /tmp/llama*8104*.log; do [ -s "$f" ] && echo "bodylog=$f"; done 2>/dev/null | head
B=$(ls -t $N/logs/*8104*.log $N/state/*8104*.log $N/logs/body*.log 2>/dev/null | head -1); echo "B=$B"
[ -n "$B" ] && { grep -E "prompt eval time|^ *eval time" "$B" | tail -n 16 | cut -c1-200; grep -c "cache-reuse\|cache_reuse" "$B"; }
echo END
