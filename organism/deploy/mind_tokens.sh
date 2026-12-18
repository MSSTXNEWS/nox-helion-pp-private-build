#!/bin/bash
# Stage 2: client-layer token floor for roles mind/think/analyze in nox_svc.common.role_call (proxy config NOT touched).
# Evidence (K1, sv-mind-1): analyze max_tokens=80 -> content_len 0 (reasoning only); 1800 -> content 206 chars. Empty content -> (None,"empty_content"), never a fake OK.
# --dry-run (default): patch a temp copy, py_compile. --apply: backup common.py.pre_mind_tokens, patch, import check. Rollback: --rollback.
cd /workspace/nox 2>/dev/null || { echo no_root; exit 1; }
[ -e channel/STOP ] && { echo STOP; exit 0; }
C=/workspace/nox/services/nox_svc/common.py; ACT=${1:---dry-run}
[ "$ACT" = "--rollback" ] && { [ -f $C.pre_mind_tokens ] && mv $C.pre_mind_tokens $C && echo restored || echo no_backup; exit 0; }
grep -q NOX_MIND_TOKENS $C && { echo already_patched; exit 0; }
T=$C; if [ "$ACT" = "--apply" ]; then cp $C $C.pre_mind_tokens; else T=/tmp/common_tokens_try.py; cp $C $T; fi
python3 - "$T" <<'PY' || { echo PATCH_FAILED; exit 2; }
import sys
f=sys.argv[1]; s=open(f).read()
a='    if not reserves()["ok"]: return None, "reserves"\n    st, body = http("http://127.0.0.1:8200/v1/chat/completions",'
b='    try: return json.loads(body)["choices"][0]["message"]["content"], "ok"\n    except Exception as e: return None, f"parse:{e}"\n'
assert s.count(a)==1 and s.count(b)==1, "anchors"
s=s.replace(a,'    if not reserves()["ok"]: return None, "reserves"\n    if role in ("mind", "think", "analyze"):  # NOX_MIND_TOKENS: reasoning roles return empty content under small limits\n        max_tokens = max(max_tokens, 1800); timeout = max(timeout, 90)\n    st, body = http("http://127.0.0.1:8200/v1/chat/completions",')
s=s.replace(b,'    try:\n        c = json.loads(body)["choices"][0]["message"]["content"]\n        return (c, "ok") if (c or "").strip() else (None, "empty_content")\n    except Exception as e: return None, f"parse:{e}"\n')
open(f,"w").write(s)
PY
python3 -m py_compile $T && echo compile_ok
[ "$ACT" = "--apply" ] || { echo dry-run_only; exit 0; }
python3 -c "import sys; sys.path.insert(0,'/workspace/nox/services'); import nox_svc.common, nox_svc.life" && echo import_ok || { mv $C.pre_mind_tokens $C; echo ROLLED_BACK; exit 3; }
echo "patched; restart nox_svc_life. rollback: bash $0 --rollback"
