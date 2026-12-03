#!/bin/bash
# NOX apply_speedups: безопасные рантайм-ускорения llama.cpp (Turing sm_75) из deploy/upgrades/SPEEDUPS.md.
# Порядок: .bak живых файлов -> правка -> проверка синтаксиса (bash -n / yaml) -> откат из .bak при ошибке. Идемпотентно.
# Env (для тестов): NOX_ROOT, NOX_AS (advisor_serve.sh), NOX_SW (llama-swap.yaml), NOX_LLAMA_BIN (llama-server), NOX_SPEEDUPS_LOG.
# НЕ включает GGML_CUDA_FORCE_MMQ. -fa/-ngl не трогает. Рестарт swap не делает (живое не роняем).
export NOX_ROOT="${NOX_ROOT:-/workspace/nox}"
exec python3 -I - "$@" <<'PY'
import os, re, sys, glob, time, shutil, subprocess
R = os.environ.get("NOX_ROOT", "/workspace/nox")
AS = os.environ.get("NOX_AS", R + "/ops/advisor_serve.sh")
SW = os.environ.get("NOX_SW", R + "/serve/llama-swap.yaml")
LOG = os.environ.get("NOX_SPEEDUPS_LOG", R + "/state/apply_speedups.log")
os.makedirs(os.path.dirname(LOG), exist_ok=True)
_lines = []
def log(s):
    s = time.strftime("%F %T ") + s; _lines.append(s); print(s)
def flush():
    with open(LOG, "w", encoding="utf-8") as f: f.write("\n".join(_lines) + "\n")
def sh(c, t=30):
    try: return subprocess.run(["bash", "-c", c], capture_output=True, text=True, timeout=t)
    except Exception as e: return None

log("=== apply_speedups start ===")
# 1. БЭКАП ПЕРЕД ПРАВКОЙ (оригинал .bak сохраняется один раз; плюс снимок с меткой времени)
ts = int(time.time()); baks = {}
for f in (AS, SW):
    if os.path.isfile(f):
        if not os.path.exists(f + ".bak"): shutil.copy2(f, f + ".bak")
        shutil.copy2(f, f"{f}.bak_speedups_{ts}"); baks[f] = f + f".bak_speedups_{ts}"
        log(f"backup: {f} -> {f}.bak (+ .bak_speedups_{ts})")
    else:
        log(f"HOLD: нет файла {f}")
if AS not in baks:
    log("HOLD: advisor_serve.sh отсутствует - ускорения не применены"); flush(); sys.exit(0)

text = open(AS, encoding="utf-8").read()
# бинарь llama-server: env -> из скрипта -> PATH
binp = os.environ.get("NOX_LLAMA_BIN")
if not binp:
    m = re.search(r'(\S*llama-server)\b', re.sub(r'(?m)^\s*#.*$', '', text))
    cand = m.group(1).strip("\"'") if m else None
    if cand and "$" in cand:
        v = re.search(r'\$\{?(\w+)', cand)
        mm = re.search(r'(?m)^\s*(?:export\s+)?%s=["\']?([^\s"\']+)' % re.escape(v.group(1)), text) if v else None
        cand = mm.group(1) if mm else None
    binp = cand if cand and os.path.exists(cand) else (shutil.which("llama-server") or (cand if cand and os.path.exists(cand) else None))
helptxt = ""
if binp:
    r = sh(f'"{binp}" --help 2>&1', 40)
    helptxt = (r.stdout + r.stderr) if r else ""
log(f"llama-server: {binp or 'НЕ НАЙДЕН'}; help={len(helptxt)}b")
def sup(flag): return bool(helptxt) and flag in helptxt

# yaml-команды: есть ли везде -fa on (V-квант требует FA)
swtxt = open(SW, encoding="utf-8").read() if os.path.isfile(SW) else ""
fa_ok = bool(re.search(r'(^|\s)-fa\s+on\b|--flash-attn\s+on', text) or re.search(r'-fa\s+on', swtxt))

# 2. ПРАВКА advisor_serve.sh
want = []   # (проверка-флаг, [токены], имя)
if re.search(r'(^|\s)(-ctk|--cache-type-k)\b', text): log("skip KV q8_0: уже задан -ctk в скрипте (идемпотентно)")
elif not (sup("--cache-type-k") or sup("-ctk")): log("SKIP KV q8_0: бинарь не поддерживает -ctk/-ctv (или не найден) - нужна пересборка llama.cpp")
elif not fa_ok: log("SKIP KV q8_0: не найден -fa on (квант V требует FlashAttention)")
else: want.append("-ctk q8_0 -ctv q8_0")
if re.search(r'--cache-reuse\b', text): log("skip cache-reuse: уже задан")
elif not sup("--cache-reuse"): log("SKIP --cache-reuse 256: бинарь не поддерживает флаг")
else: want.append("--cache-reuse 256")
new = text
if want:
    ins = " ".join(want)
    lines = text.split("\n"); done = False
    for i, ln in enumerate(lines):
        if re.match(r'\s*#', ln): continue
        m = re.search(r'(\S*llama-server\S*)', ln)
        if m and not ln.strip().startswith(("echo", "which", "command -v", "[", "if [")):
            lines[i] = ln[:m.end()] + " " + ins + ln[m.end():]; done = True; break
    if done:
        new = "\n".join(lines)
        if "# nox-speedups" not in new: new = new.rstrip("\n") + "\n# nox-speedups: " + ins + " (" + time.strftime("%F") + ")\n"
    else:
        log("SKIP: в advisor_serve.sh не найдена строка запуска llama-server - флаги не добавлены")
if new != text:
    open(AS, "w", encoding="utf-8").write(new)
    r = sh(f'bash -n "{AS}"')
    if r is None or r.returncode != 0:
        shutil.copy2(baks[AS], AS); log("ROLLBACK advisor_serve.sh из .bak: ошибка синтаксиса " + (r.stderr.strip() if r else ""))
    else:
        log("APPLIED advisor_serve.sh: " + " ".join(want) + " (вступит при следующем запуске модели через swap)")
elif not want: log("advisor_serve.sh: менять нечего")

# 3. MTP для тела (отдельная запись, основное тело не трогаем)
def mtp_gguf():
    out = []
    for d in glob.glob(R + "/models/body/unsloth/Qwen3.6-35B-A3B-MTP-GGUF") + glob.glob(R + "/models/body-mtp"):
        for p in glob.glob(d + "/**/*UD-Q4_K_M*.gguf", recursive=True): out.append(p)
    ok = []
    for p in sorted(out):
        if os.path.exists(p + ".incomplete") or os.path.exists(p + ".part"): continue
        m = re.search(r'-(\d+)-of-(\d+)\.gguf$', p)
        if m:
            if m.group(1) != "1".zfill(len(m.group(1))): continue
            base = p[:m.start()]
            if not all(os.path.exists(f"{base}-{str(i).zfill(len(m.group(1)))}-of-{m.group(2)}.gguf") for i in range(1, int(m.group(2)) + 1)): continue
        ok.append(p)
    return ok[0] if ok else None
mp = mtp_gguf()
if not mp:
    log("HOLD MTP: нет body-mtp GGUF (unsloth/Qwen3.6-35B-A3B-MTP-GGUF UD-Q4_K_M) на диске - нужна пересборка llama.cpp sm_75 + MTP-GGUF")
elif not sup("draft-mtp"):
    log("HOLD MTP: llama-server не знает --spec-type draft-mtp - нужна пересборка llama.cpp sm_75 (свежий master с PR #22673/#23269)")
elif not os.path.isfile(SW):
    log("HOLD MTP: нет llama-swap.yaml")
else:
    try:
        import yaml
        cfg = yaml.safe_load(open(SW, encoding="utf-8")) or {}
        models = cfg.setdefault("models", {})
        if "body-mtp" in models: log("skip MTP: запись body-mtp уже есть")
        else:
            models["body-mtp"] = {"cmd": f"{AS} --host 127.0.0.1 --port ${{PORT}} -m {mp} -c 16384 --parallel 1 -fa on --jinja --no-mmproj --spec-type draft-mtp --spec-draft-n-max 3",
                                  "proxy": "http://127.0.0.1:${PORT}", "ttl": 300}
            tmp = SW + ".new"; yaml.safe_dump(cfg, open(tmp, "w", encoding="utf-8"), allow_unicode=True, sort_keys=False)
            yaml.safe_load(open(tmp, encoding="utf-8")); os.replace(tmp, SW)
            log("APPLIED MTP: отдельная запись body-mtp (--parallel 1, draft-mtp n-max 3); body не тронут; для совета с параллелью MTP НЕ включать; замер A/B обязателен")
    except Exception as e:
        if baks.get(SW): shutil.copy2(baks[SW], SW)
        log(f"ROLLBACK llama-swap.yaml из .bak: {e}")
log("NOT APPLIED по решению: GGML_CUDA_FORCE_MMQ (хуже на больших батчах), -ngl/-fa не менялись")
log("=== apply_speedups end ===")
flush()
PY
