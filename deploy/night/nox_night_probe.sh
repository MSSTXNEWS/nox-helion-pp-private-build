#!/bin/bash
# NOX night probe: READ-ONLY проверки «готово» для ночного бэклога. Ничего не меняет в живом; пишет только state/night/probe_<check>.json.
# Использование: bash nox_night_probe.sh council|illustrate|roles|features|web|perf|canon      (NOX_ROOT=/workspace/nox)
export NOX_ROOT="${NOX_ROOT:-/workspace/nox}"; R="$NOX_ROOT"; D="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
O="$R/state/night"; mkdir -p "$O" 2>/dev/null; C="${1:-}"; RP="http://127.0.0.1:${NOX_RAZUM_PORT:-8790}"
PY=python3; [ -x "$R/venv/bin/python" ] && PY="$R/venv/bin/python"
case "$C" in
 council|perf) CHECK="$C" RP="$RP" O="$O" "$PY" -I - <<'PYE'
import json, os, time, urllib.request
C, RP, O = os.environ["CHECK"], os.environ["RP"], os.environ["O"]
Q = ["что такое сознание простыми словами", "сравни два подхода к кэшированию и выбери", "спроектируй план миграции базы данных", "почему небо голубое", "привет", "объясни разницу между TCP и UDP"]
def ask(q, d):
    t0 = time.time(); b = json.dumps({"q": q, "source": "owner", "depth": d}).encode()
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(RP + "/chat", data=b, headers={"Content-Type": "application/json"}), timeout=240))
        adv = r.get("advisors") or {}
        return dict(d=d, ok=bool(r.get("final")), secs=round(time.time() - t0, 1), answered=len(adv.get("answered") or []), path=r.get("path"))
    except Exception as e: return dict(d=d, ok=False, secs=round(time.time() - t0, 1), err=str(e)[:120])
res = []
if C == "council":
    for d in (2, 3):
        for _ in range(3): res.append(ask(Q[0], d))
    out = dict(check=C, ok=all(x["ok"] for x in res) and all(x["secs"] < 120 for x in res), runs=res)
else:
    for d in (0, 1, 2, 3):
        for q in Q:
            for _ in range(3): res.append(ask(q, d))
    out = dict(check=C, ok=not any("err" in x for x in res), runs=res)
json.dump(out, open(O + "/probe_%s.json" % C if C == "council" else O + "/perf_baseline.json", "w"), ensure_ascii=False, indent=1); print(C, "ok" if out["ok"] else "FAIL")
PYE
 ;;
 illustrate) O="$O" D="$D" "$PY" -I - <<'PYE'
import json, os, sys, time, urllib.request
O, D = os.environ["O"], os.environ["D"]; sys.path.insert(0, D + "/razum")
out = dict(check="illustrate")
for h in ("ru.wikipedia.org", "upload.wikimedia.org"):
    t0 = time.time()
    try: urllib.request.urlopen(urllib.request.Request("https://" + h, method="HEAD", headers={"User-Agent": "NOX-probe"}), timeout=6); out[h] = True
    except Exception as e: out[h] = "http-answer" if hasattr(e, "code") else False
    out[h + "_s"] = round(time.time() - t0, 1)
try:
    import illustrate as I
    a = "Состав: 40% А, 30% Б, 20% В, 10% Г. " * 12
    t0 = time.time(); w = I.want_illustration("нарисуй диаграмму состава", a); out["want"] = w; out["chart_sample"] = bool(w)
    out["illustrate_s"] = round(time.time() - t0, 2)
except Exception as e: out["import_error"] = str(e)[:120]
out["ok"] = bool(out.get("chart_sample")) and out.get("illustrate_s", 9) < 2
json.dump(out, open(O + "/probe_illustrate.json", "w"), ensure_ascii=False, indent=1); print("illustrate", "ok" if out["ok"] else "FAIL")
PYE
 ;;
 roles) O="$O" D="$D" "$PY" -I - <<'PYE'
import json, os, sys
O, D = os.environ["O"], os.environ["D"]; sys.path.insert(0, D + "/razum")
out = dict(check="roles")
try:
    import roles
    mm = json.load(open(D + "/model_map.json", encoding="utf-8")); out["roles_in_map"] = sorted({roles.classify(e) for e in mm})
    out["entries"] = len(mm); out["ok"] = True
except Exception as e: out.update(ok=False, err=str(e)[:160])
try: out["topology_hold"] = sorted(k for k, v in (json.load(open(os.environ.get("NOX_ROOT", "/workspace/nox") + "/state/nox_topology.json")).get("roles") or {}).items() if str(v.get("status", "")).upper() == "HOLD")
except Exception as e: out["topology_hold_err"] = str(e)[:80]
json.dump(out, open(O + "/probe_roles.json", "w"), ensure_ascii=False, indent=1); print("roles", "ok" if out["ok"] else "FAIL")
PYE
 ;;
 features) F="$D/integrate_features_P0.sh"; S="$R/night_stage"; mkdir -p "$S" "$O"
   if [ ! -f "$F" ]; then echo '{"check":"features","ok":false,"hold":"integrate_features_P0.sh отсутствует (git pull ops-activate)"}' > "$O/probe_features.json"; echo "features HOLD"; exit 0; fi
   BN=$(bash -n "$F" 2>&1 && echo OK || echo ERR); BAD=$(grep -nE 'rm -rf|supervisorctl (restart|stop)|systemctl (restart|stop)|push .*web-live|TRAIN_OK|enable_training' "$F" | head -20)
   DRYOUT=$(NOX_ROOT="$S" NOX_SKIP_MODELS=1 NOX_SKIP_PIP=1 timeout 300 bash "$F" 2>&1 | tail -15)
   "$PY" -I -c 'import json,sys;print(json.dumps(dict(check="features",bash_n=sys.argv[1],forbidden_hits=sys.argv[2],dry_tail=sys.argv[3],ok=sys.argv[1]=="OK" and not sys.argv[2]),ensure_ascii=False,indent=1))' "$BN" "$BAD" "$DRYOUT" > "$O/probe_features.json"; echo "features done" ;;
 web) cd "$R" 2>/dev/null; B=web-live-redesign; U="https://github.com/MSSTXNEWS/nox-helion-pp-private-build"; S="$R/night_stage/web_redesign"; mkdir -p "$S"
   if git ls-remote --exit-code "$U" "refs/heads/$B" >/dev/null 2>&1; then WL0=$(git ls-remote "$U" refs/heads/web-live | cut -c1-12)
     [ -d "$S/.git" ] || git clone -q --depth 1 -b "$B" "$U" "$S" 2>/dev/null; WL1=$(git ls-remote "$U" refs/heads/web-live | cut -c1-12)
     printf '{"check":"web","branch_found":true,"files":%s,"web_live_sha_before":"%s","web_live_sha_after":"%s","ok":%s}\n' "$(find "$S" -type f -not -path '*/.git/*' | wc -l)" "$WL0" "$WL1" "$([ "$WL0" = "$WL1" ] && echo true || echo false)" > "$O/probe_web.json"
   else echo '{"check":"web","branch_found":false,"ok":false,"hold":"ветка web-live-redesign ещё не в origin"}' > "$O/probe_web.json"; fi; echo "web done" ;;
 canon) cd "$D/razum" 2>/dev/null && H=$(grep -rnE 'rm -rf|push .*web-live|git commit|TRAIN_OK' --include=*.py --include=*.sh . 2>/dev/null | grep -v '\.bak' | head -40)
   "$PY" -I -c 'import json,sys;print(json.dumps(dict(check="canon",hits=sys.argv[1].splitlines(),ok=not sys.argv[1].strip(),note="hits требуют обоснования, не автоматический провал"),ensure_ascii=False,indent=1))' "$H" > "$O/probe_canon.json"; echo "canon done" ;;
 *) echo "usage: $0 council|illustrate|roles|features|web|perf|canon"; exit 2 ;;
esac
