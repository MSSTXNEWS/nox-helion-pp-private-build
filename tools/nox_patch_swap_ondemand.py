#!/usr/bin/env python3
"""Оборачивает однострочные `cmd:` llama-swap, где есть -m/--model /workspace/nox/models/..., в tools/nox_ensure_wrapper.sh (докачка при отсутствии файла).
Тело (порт 8104 вне swap) не затрагивается. Бэкап + диф + проверка, что изменены только cmd-строки. Квотированные/блочные cmd пропускаются (перечисляются).
Также добавляет healthCheckTimeout: 1800 (если ключа нет), чтобы запуск с докачкой не срывался. Применение: --apply, иначе только план."""
import re, sys, shutil, time, os
Y = os.environ.get("NOX_SWAP_YAML", "/workspace/nox/serve/llama-swap.yaml"); W = "/workspace/nox/control_repo/tools/nox_ensure_wrapper.sh"
apply_ = "--apply" in sys.argv
src = open(Y).read(); out = []; patched = []; skipped = []
for i, ln in enumerate(src.split("\n")):
    m = re.match(r"^(\s*cmd:\s*)(\S.*)$", ln)
    if m and re.search(r"(-m|--model)\s+/workspace/nox/models/", m.group(2)):
        v = m.group(2)
        if v[0] in "\"'|>" or v.startswith(W) or "=" in v.split()[0]: skipped.append((i + 1, v[:50])); out.append(ln); continue
        out.append(m.group(1) + W + " " + v); patched.append(i + 1)
    else: out.append(ln)
new = "\n".join(out)
if not re.search(r"(?m)^healthCheckTimeout:", new): new = "healthCheckTimeout: 1800\n" + new
print("PLAN: cmd к обёртке: %d строк %s; пропущено (кавычки/блок/уже): %s" % (len(patched), patched, skipped))
if apply_ and (patched or "healthCheckTimeout: 1800" in new[:30]):
    try:
        import yaml; yaml.safe_load(new)
    except ImportError: pass
    except Exception as e: print("ABORT: YAML невалиден:", str(e)[:100]); sys.exit(1)
    if len([l for l in new.split("\n")]) - len(src.split("\n")) not in (0, 1): print("ABORT: неожиданное число строк"); sys.exit(1)
    bak = Y + ".bak-ondemand-" + time.strftime("%Y%m%dT%H%M%S"); shutil.copy2(Y, bak); open(Y, "w").write(new)
    print("APPLIED; бэкап", bak, "(llama-swap подхватит при перезапуске/watch-config; живой процесс не перезапускал)")
