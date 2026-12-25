cd /workspace/nox/web/pkg/server
echo == TURN_PATH; grep -n -E "def (handle_turn|run_turn|_turn|turn)\b|def .*(context|persona|core|conscious|cascade|memory|svod|wcp)[a-z_]*\(" chat_core.py | cut -c1-130 | head -50
echo == IMPORTS; grep -n -E "^ *(from|import) " chat_core.py | cut -c1-120 | head -40
echo == FLAGS; cd /workspace/nox; for f in state/*.on state/web/*.on; do printf '%s ' "${f##*/}"; done 2>/dev/null; echo
echo == LASTMETA; python3 - <<'P'
import glob,os,json
for p in sorted(glob.glob("state/web/web_conv/qa-q*.json"),key=os.path.getmtime)[-2:]:
    d=json.load(open(p)); ms=d.get("messages",d) if isinstance(d,dict) else d
    for m in ms[-1:]: print(json.dumps({k:v for k,v in m.items() if k!="content"},ensure_ascii=False)[:900])
P
echo == CANON; ls canon* docs/*[Cc][Aa][Nn]* 2>/dev/null | head -20
