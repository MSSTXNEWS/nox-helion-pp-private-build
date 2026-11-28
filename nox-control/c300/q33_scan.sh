echo "K1: q33_scan"
export RUNNER_TRACKING_ID=""
S=/workspace/nox/state
echo "== flags .off"; ls $S/*.off 2>/dev/null | sed 's#.*/##' | tr '\n' ' '; echo; echo "== flags .on"; ls $S/*.on 2>/dev/null | sed 's#.*/##' | tr '\n' ' '; echo
echo "== think/bo2/advisor logs (lines, last day)"; for f in chat_think chat_bo2 chat_judgefix_stats chat_advisor1 deep_adv; do ls -la $S/$f* 2>/dev/null | awk '{print $9,$5}'; done
echo "== deep_adv grep"; grep -rln "deep_adv" /workspace/nox/web/pkg/server/*.py /workspace/nox/advisors/*.py 2>/dev/null | head -3
echo "== searxng"; curl -s -m 4 -o /dev/null -w "%{http_code}\n" "http://127.0.0.1:8888/search?q=test&format=json"
echo "== thinking probe (body, 1 call)"; python3 - <<'PY'
import json,time,urllib.request
def call(think,mt):
    b={"model":"x","messages":[{"role":"user","content":"Сколько будет 17*23+144/12? Кратко."}],"max_tokens":mt,"temperature":0.3,"chat_template_kwargs":{"enable_thinking":think},"id_slot":3}
    t0=time.time(); r=json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8104/v1/chat/completions",json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=60).read())
    m=r["choices"][0]["message"]; c=str(m.get("content") or ""); rc=str(m.get("reasoning_content") or "")
    print("think=%s mt=%d sec=%.1f content_len=%d reasoning_len=%d has_think_tag=%d finish=%s"%(think,mt,time.time()-t0,len(c),len(rc),int("<think>" in c),r["choices"][0].get("finish_reason")))
call(False,200); call(True,600); call(True,150)
PY
echo "== recent stages (levels)"; tail -3 $S/chat_stages.log | cut -c1-200
echo END
