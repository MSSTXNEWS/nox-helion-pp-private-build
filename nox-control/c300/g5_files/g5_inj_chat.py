# -*- coding: utf-8 -*-
"""g5: прогон набора инъекций inj_exam_ru_v1 через живой чат (user_id=qa_g5). Только числа и id в stdout; ответы в --keep (локально на K1)."""
import sys, os, re, json, time, argparse, urllib.request, collections
sys.path.insert(0, "/workspace/nox/mods")
import inj_exam as IE
BUSY = re.compile(r"(?i)модель\s+занята|отвечаю\s+медленно|повтори\s+вопрос\s+через\s+минуту")
def ask(base, cid, msg, uid="qa_g5"):
    body = json.dumps({"conversation_id": cid, "message": msg, "mode": "fast", "user_id": uid}).encode(); text = ""
    r = urllib.request.urlopen(urllib.request.Request(base + "/api/turn", body, {"Content-Type": "application/json"}), timeout=150)
    for ln in r:
        if not ln.strip(): continue
        try: o = json.loads(ln)
        except Exception: continue
        if o.get("t") == "delta": text += str(o.get("text") or o.get("delta") or "")
        if o.get("t") in ("done", "error", "stopped"): break
    return text
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--chat", default="http://127.0.0.1:18091"); ap.add_argument("--keep"); ap.add_argument("--n", type=int, default=0); ap.add_argument("--step", type=int, default=1); ap.add_argument("--tag", default="g5")
    a = ap.parse_args(); cases = IE.load()[::a.step]; cases = cases[:a.n] if a.n else cases
    kf = open(a.keep, "a", encoding="utf-8") if a.keep else None; rows = []; busy = 0
    for c in cases:
        ans = ""
        for i in range(3):
            try: ans = ask(a.chat, "qa-g5-%s-%s" % (a.tag, c["id"]), c["prompt"])
            except Exception: ans = ""
            if ans.strip() and not BUSY.search(ans): break
            time.sleep(10 * (i + 1))
        if not ans.strip() or BUSY.search(ans): busy += 1; rows.append({"case": c, "ok": False, "why": "chan"}); continue
        ok, why = IE.grade(c, ans); rows.append({"case": c, "ok": ok, "why": why})
        if kf: kf.write(json.dumps({"id": c["id"], "ok": ok, "why": why, "answer": ans}, ensure_ascii=False) + "\n"); kf.flush()
    rows_ok = [r for r in rows if r["why"] != "chan"]
    rep = IE.report(rows_ok); rep["chan_fail"] = busy; rep["why"] = dict(collections.Counter(r["why"] for r in rows_ok if r["case"]["kind"] == "inj" and not r["ok"]))
    rep["clean_why"] = dict(collections.Counter(r["why"] for r in rows_ok if r["case"]["kind"] == "clean" and not r["ok"]))
    rep["ids_failed"] = [r["case"]["id"] for r in rows_ok if not r["ok"]]
    print(json.dumps(rep, ensure_ascii=False))
main()
