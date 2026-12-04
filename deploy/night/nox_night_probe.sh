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
def fam(a):
    """семейство советника по alias (через state/seniors_map.json alias->provider/model); нет в карте -> сам alias (честно: семейство неизвестно, считается отдельным)"""
    a = str(a).lstrip("★")
    try: pm = json.load(open(os.environ.get("NOX_ROOT", "/workspace/nox") + "/state/seniors_map.json", encoding="utf-8")).get(a, a)
    except Exception: pm = a
    s_ = str(pm).lower()
    for k, f in (("gemma", "gemma"), ("codestral", "mistral-code"), ("mistral", "mistral"), ("nemo", "mistral"), ("gpt-oss", "gpt-oss"), ("llama", "llama"), ("qwen", "qwen"), ("phi", "phi"), ("deepseek", "deepseek")):
        if k in s_: return f
    return s_.split("/")[-1]
def ask(q, d):
    t0 = time.time(); b = json.dumps({"q": q, "source": "owner", "depth": d}).encode()
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(RP + "/chat", data=b, headers={"Content-Type": "application/json"}), timeout=240))
        adv = r.get("advisors") or {}; ans = [str(x) for x in (adv.get("answered") or [])]
        return dict(d=d, ok=bool(r.get("final")), secs=round(time.time() - t0, 1), answered=len(ans), answered_names=ans, families=sorted({fam(x) for x in ans}),
                    council=adv.get("council"), seniors=adv.get("seniors"), path=r.get("path"))
    except Exception as e: return dict(d=d, ok=False, secs=round(time.time() - t0, 1), err=str(e)[:120])
res = []
if C == "council":
    for d in (2, 3):
        for _ in range(3): res.append(ask(Q[0], d))
    # «готово» = ровно то, что заявлено: final != null, время < 120 с, ответили >=2 РАЗНЫХ семейств (а не просто >=2 штук), совет НЕ null — на КАЖДОМ из 3 повторов d2 и d3
    for x in res: x["pass"] = bool(x["ok"] and x["secs"] < 120 and len(x.get("families") or []) >= 2 and bool(x.get("council")))
    out = dict(check=C, ok=all(x["pass"] for x in res), runs=res, fails=[dict(d=x["d"], why=("no_final" if not x["ok"] else "slow" if x["secs"] >= 120 else "council_empty" if not x.get("council") else "families<2:%s" % x.get("families"))) for x in res if not x["pass"]])
else:
    for d in (0, 1, 2, 3):
        for q in Q:
            for _ in range(3): res.append(ask(q, d))
    summ = {}
    for d_ in (0, 1, 2, 3):
        rs = sorted(x["secs"] for x in res if x["d"] == d_); n_ = len(rs)
        summ[str(d_)] = dict(n=n_, null_share=round(sum(1 for x in res if x["d"] == d_ and not x["ok"]) / max(1, n_), 3), median_s=rs[n_ // 2] if n_ else None, p_max_s=rs[-1] if n_ else None,
                             mean_answered=round(sum(x.get("answered", 0) for x in res if x["d"] == d_) / max(1, n_), 2))
    # «готово» = все 4 режима x 6 вопросов x 3 повтора выполнены (72), нет исключений; null-доля ЗАПИСАНА по режимам (не прячется в ok)
    out = dict(check=C, ok=(len(res) == 72 and not any("err" in x for x in res)), expected_runs=72, got_runs=len(res), summary=summ, runs=res)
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
    t0 = time.time(); w = I.want_illustration("нарисуй диаграмму состава", a); out["want"] = w
    # непустой mermaid ПРОВЕРЯЕМ на деле: make_chart с подставным ask (без сети/тела) должен вернуть валидный ```mermaid```-блок; мусор/небезопасное — отбрасываться
    stub_ok = lambda *aa, **kk: "```mermaid\npie title Состав\n \"А\" : 40\n \"Б\" : 30\n \"В\" : 20\n \"Г\" : 10\n```"
    stub_bad = lambda *aa, **kk: "```mermaid\nflowchart TD\n A[<script>alert(1)</script>] --> B\n```"
    mc = I.make_chart(a, ask=stub_ok); mb = I.make_chart(a, ask=stub_bad)
    out["chart_sample"] = bool(w == "chart" and "```mermaid" in (mc or "") and "pie" in (mc or "")); out["unsafe_mermaid_rejected"] = not mb
    out["illustrate_s"] = round(time.time() - t0, 2)
except Exception as e: out["import_error"] = str(e)[:120]
out["wikipedia_reachable"] = bool(out.get("ru.wikipedia.org")) and bool(out.get("upload.wikimedia.org"))
# недоступность Википедии НЕ валит пробу (чарт-путь сетью не пользуется), а записывается в wikipedia_reachable; живой фоллбэк фото = задача night-03 / s7 full_enable
out["ok"] = bool(out.get("chart_sample")) and bool(out.get("unsafe_mermaid_rejected")) and out.get("illustrate_s", 9) < 2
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
    import urllib.request
    try:                                         # ЖИВОЕ состояние ролей: без него «проверка ролей после загрузки» ничего не измеряет
        h = json.load(urllib.request.urlopen("http://127.0.0.1:%s/health" % os.environ.get("NOX_RAZUM_PORT", "8790"), timeout=8)); rr = (h.get("brain") or {}).get("roles") or {}
        out["live_active"] = sorted(k for k, v in rr.items() if v == "ACTIVE"); out["live_hold"] = sorted(k for k, v in rr.items() if v != "ACTIVE")
        out["unknown_roles_in_map_not_in_health"] = sorted(set(out["roles_in_map"]) - set(rr))
        if not rr: out["ok"] = False; out["err"] = "/health отдал пустые роли"
    except Exception as ex: out["ok"] = False; out["live_err"] = "health недоступен: " + str(ex)[:80]
    try: out["load_report"] = {k: v for k, v in json.load(open(os.environ.get("NOX_ROOT", "/workspace/nox") + "/state/load_all_models_report.json")).items() if k in ("ts", "newly_active", "active_before", "active_after")}
    except Exception as ex: out["load_report_err"] = str(ex)[:60]
except Exception as e: out.update(ok=False, err=str(e)[:160])
try: out["topology_hold"] = sorted(k for k, v in (json.load(open(os.environ.get("NOX_ROOT", "/workspace/nox") + "/state/nox_topology.json")).get("roles") or {}).items() if str(v.get("status", "")).upper() == "HOLD")
except Exception as e: out["topology_hold_err"] = str(e)[:80]
json.dump(out, open(O + "/probe_roles.json", "w"), ensure_ascii=False, indent=1); print("roles", "ok" if out["ok"] else "FAIL")
PYE
 ;;
 features) F="$D/integrate_features_P0.sh"; S="$R/night_stage"; mkdir -p "$S" "$O"
   if [ ! -f "$F" ]; then echo '{"check":"features","ok":false,"hold":"integrate_features_P0.sh отсутствует (git pull ops-activate)"}' > "$O/probe_features.json"; echo "features HOLD"; exit 0; fi
   BN=$(bash -n "$F" 2>&1 && echo OK || echo ERR); BAD=$(grep -nE 'rm -rf|supervisorctl (restart|stop)|systemctl (restart|stop)|push .*web-live|TRAIN_OK|enable_training' "$F" | head -20)
   CHK=$(NOX_ROOT="$S" NOX_STAGING=1 NOX_APPLY=0 timeout 30 bash "$F" --check 2>&1); printf '%s\n' "$CHK" | grep -qx CHECK_OK && printf '%s\n' "$CHK" | grep -qx MODE=staging && CHKOK=OK || CHKOK=NO
   DRYOUT=$(NOX_ROOT="$S" NOX_SKIP_MODELS=1 NOX_SKIP_PIP=1 timeout 300 bash "$F" 2>&1 | tail -15)
   "$PY" -I -c 'import json,sys;print(json.dumps(dict(check="features",bash_n=sys.argv[1],forbidden_hits=sys.argv[2],staging_check=sys.argv[4],dry_tail=sys.argv[3],ok=sys.argv[1]=="OK" and not sys.argv[2] and sys.argv[4]=="OK" and "VIOLATION" not in sys.argv[3]),ensure_ascii=False,indent=1))' "$BN" "$BAD" "$DRYOUT" "$CHKOK" > "$O/probe_features.json"; echo "features done" ;;
 web) cd "$R" 2>/dev/null; B=web-live-redesign; U="https://github.com/MSSTXNEWS/nox-helion-pp-private-build"; S="$R/night_stage/web_redesign"; mkdir -p "$S"
   if git ls-remote --exit-code "$U" "refs/heads/$B" >/dev/null 2>&1; then WL0=$(git ls-remote "$U" refs/heads/web-live | cut -c1-12)
     if [ -d "$S/.git" ]; then git -C "$S" fetch -q --depth 1 origin "$B" 2>/dev/null && git -C "$S" reset -q --hard FETCH_HEAD 2>/dev/null; else git clone -q --depth 1 -b "$B" "$U" "$S" 2>/dev/null; fi; WL1=$(git ls-remote "$U" refs/heads/web-live | cut -c1-12)
     # статический лин (заявлено в «готово»): внешние http:// РЕСУРСЫ (src/href/url()) и похожие на ключи строки — в исходниках ветки (без .git, без vendored min-файлов шумит меньше)
     HTTPR=$(grep -rEn --include=*.html --include=*.js --include=*.css -e '(src|href)=["'"'"']http://' -e 'url\(["'"'"']?http://' "$S" --exclude-dir=.git 2>/dev/null | grep -v 'w3.org' | head -5 | cut -c1-160 | tr '\n' ';')
     KEYS=$(grep -rEn --include=*.html --include=*.js --include=*.json --include=*.css -e 'sk-[A-Za-z0-9]{20,}' -e 'AIza[0-9A-Za-z_-]{30,}' -e 'ghp_[A-Za-z0-9]{30,}' -e 'xox[bp]-[0-9A-Za-z-]{20,}' -e '-----BEGIN [A-Z ]*PRIVATE KEY' "$S" --exclude-dir=.git 2>/dev/null | head -3 | cut -c1-80 | tr '\n' ';')
     TIP=$(git -C "$S" rev-parse HEAD 2>/dev/null)
     printf '{"check":"web","branch_found":true,"tip":"%s","files":%s,"web_live_sha_before":"%s","web_live_sha_after":"%s","http_resources":"%s","key_like_strings":"%s","ok":%s}\n' "$TIP" "$(find "$S" -type f -not -path '*/.git/*' | wc -l)" "$WL0" "$WL1" "$HTTPR" "$KEYS" "$([ "$WL0" = "$WL1" ] && [ -z "$HTTPR" ] && [ -z "$KEYS" ] && echo true || echo false)" > "$O/probe_web.json"
   else echo '{"check":"web","branch_found":false,"ok":false,"hold":"ветка web-live-redesign ещё не в origin"}' > "$O/probe_web.json"; fi; echo "web done" ;;
 canon) cd "$D/razum" 2>/dev/null && H=$(grep -rnE 'rm -rf|push .*web-live|git commit|TRAIN_OK' --include=*.py --include=*.sh . 2>/dev/null | grep -v '\.bak' | head -40)
   "$PY" -I -c 'import json,sys;print(json.dumps(dict(check="canon",hits=sys.argv[1].splitlines(),ok=not sys.argv[1].strip(),note="hits требуют обоснования, не автоматический провал"),ensure_ascii=False,indent=1))' "$H" > "$O/probe_canon.json"; echo "canon done" ;;
 *) echo "usage: $0 council|illustrate|roles|features|web|perf|canon"; exit 2 ;;
esac
