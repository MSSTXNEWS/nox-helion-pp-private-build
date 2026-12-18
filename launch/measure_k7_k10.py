#!/usr/bin/env python3
"""K7-K10 measurements, <=30 min each, STOP-aware, nice'd. Honest: when a tool/device is missing -> not_measured + what is needed. No estimates.
K7 FPS on real GPU; K8 axe+Lighthouse on branch build; K9/K10 comparison vs VK/Sber (public pages, Lighthouse only). Output state/k7_k10.json"""
import json, os, shutil, subprocess, sys, time
ROOT = os.environ.get("NOX_ROOT", "/workspace/nox"); STOP = f"{ROOT}/channel/STOP"; OUT = f"{ROOT}/state/k7_k10.json"
URL = os.environ.get("WEB_URL", "http://127.0.0.1:8080")
def have(*c): return {x: shutil.which(x) for x in c}
def run(c, t=1800):
    if os.path.exists(STOP): return 99, "STOP"
    try: p = subprocess.run(["nice", "-n", "15"] + c, capture_output=True, text=True, timeout=t); return p.returncode, p.stdout[-3000:] + p.stderr[-500:]
    except Exception as e: return 127, str(e)
R = {"ts": time.strftime("%FT%TZ", time.gmtime()), "tools": have("chromium", "chromium-browser", "google-chrome", "node", "npx", "lighthouse")}
chrome = R["tools"]["chromium"] or R["tools"]["google-chrome"] or R["tools"]["chromium-browser"]
if not (chrome and (R["tools"]["lighthouse"] or R["tools"]["npx"])):
    for k in ("K7", "K8", "K9", "K10"): R[k] = {"status": "not_measured", "need": "headless Chrome + lighthouse (npx) on K1; install requires owner-approved package download"}
else:
    lh = [R["tools"]["lighthouse"]] if R["tools"]["lighthouse"] else [R["tools"]["npx"], "--yes", "lighthouse"]
    def lhrun(url, name):
        o = f"/tmp/lh_{name}.json"; rc, out = run(lh + [url, "--output=json", f"--output-path={o}", f"--chrome-flags=--headless --no-sandbox --chrome-path={chrome}", "--quiet"], 1500)
        try: d = json.load(open(o)); return {"status": "measured", "perf": d["categories"]["performance"]["score"], "a11y": d["categories"]["accessibility"]["score"], "url": url}
        except Exception: return {"status": "failed", "rc": rc, "tail": out[-300:]}
    R["K8"] = lhrun(URL, "own"); R["K7"] = {"status": "not_measured", "need": "FPS requires a GPU-driven page trace (real GPU/Android); Lighthouse perf is NOT FPS"}
    R["K9"] = {"own": R["K8"], "vk": lhrun("https://vk.com", "vk")}; R["K10"] = {"own": R["K8"], "sber": lhrun("https://www.sberbank.ru", "sber"), "note": "public-page Lighthouse only; rubric for K9/K10 composite not available -> raw scores, no 'K=x' estimate"}
json.dump(R, open(OUT, "w"), ensure_ascii=False, indent=1); print(json.dumps(R, ensure_ascii=False)[:1500])
