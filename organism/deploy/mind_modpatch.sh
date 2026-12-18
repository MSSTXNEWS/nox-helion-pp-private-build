#!/bin/bash
# Stage A: слой модерации в nox_svc.common.role_call (вызовы служб NOX). Прокси/config.yaml НЕ трогаются. Backup common.py.pre_moderation, авто-откат при ошибке импорта.
# --dry-run (по умолчанию): патч временной копии + compile. --apply. --rollback.
cd /workspace/nox 2>/dev/null || { echo no_root; exit 1; }
[ -e channel/STOP ] && { echo STOP; exit 0; }
C=/workspace/nox/services/nox_svc/common.py; ACT=${1:---dry-run}
[ "$ACT" = "--rollback" ] && { [ -f $C.pre_moderation ] && mv $C.pre_moderation $C && echo restored || echo no_backup; exit 0; }
grep -q NOX_MODERATION $C && { echo already_patched; exit 0; }
if [ "$ACT" = "--apply" ]; then T=$C; cp $C $C.pre_moderation; else T=/tmp/common_mod_try.py; cp $C $T; fi
python3 - "$T" <<'PY' || { echo PATCH_FAILED; [ "$ACT" = "--apply" ] && mv $C.pre_moderation $C; exit 2; }
import sys
f=sys.argv[1]; s=open(f).read()
a='    st, body = http("http://127.0.0.1:8200/v1/chat/completions",'
b='        return (c, "ok") if c and c.strip() else (None, "empty")'
assert s.count(a)==1 and s.count(b)==1, "anchors"
s=s.replace(a,'''    try:  # NOX_MODERATION: вход через guard :8120, fail-closed (guard недоступен -> блок)
        from .nox_organism_core.extras import moderation as _M
        from .nox_organism_core.common import Paths as _P
        _pp = _P(); _in = _M.gate(_pp, "input", _M.last_user_text(messages))
        if not _in["allowed"]: return None, "moderation_input"
    except ImportError: _M = None
'''+a,1)
s=s.replace(b,'''        if not (c and c.strip()): return None, "empty"
        if _M is not None:  # NOX_MODERATION: выход
            _out = _M.gate(_pp, "output", c, prompt=_M.last_user_text(messages))
            if not _out["allowed"]: return None, "moderation_output"
        return c, "ok"''',1)
open(f,"w").write(s)
PY
python3 -m py_compile $T && echo compile_ok
[ "$ACT" = "--apply" ] || { echo dry-run_only; exit 0; }
python3 -c "import sys; sys.path.insert(0,'/workspace/nox/services'); import nox_svc.common, nox_svc.life" && echo import_ok || { mv $C.pre_moderation $C; echo ROLLED_BACK; exit 3; }
echo "patched; restart nox_svc_life. rollback: bash $0 --rollback"
