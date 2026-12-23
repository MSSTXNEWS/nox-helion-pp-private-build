"""Сборка принятого роем в единый пакет в staging: повторный прогон теста в песочнице, манифест, отчёт.
В живую систему ничего не кладёт: это делает только лидер."""
import hashlib, json, os, time
import swarm_selfwrite as s

def run():
    root = s.R + "/staging/integrated"; os.makedirs(root + "/modules", exist_ok=True)
    try: man = json.load(open(root + "/manifest.json"))
    except (OSError, ValueError): man = {}
    for key in os.listdir(s.OUT):
        r = s.read_receipt(key)
        if r.get("status") != s.PASS: continue
        try:
            code = open(s.OUT + "/" + key + "/candidate.py", encoding="utf-8").read()
            test = open(s.OUT + "/" + key + "/test_candidate.py", encoding="utf-8").read()
        except OSError: continue
        sha = hashlib.sha256((code + test).encode()).hexdigest()
        if man.get(key, {}).get("sha") == sha: continue
        ok, log = (False, s.screen(code)) if s.screen(code) else s.sandbox(code, test)
        name = key.lower().replace("-", "_") + ".py"
        if ok:
            with open(root + "/modules/" + name, "w", encoding="utf-8") as f: f.write(code)
        man[key] = {"sha": sha, "module": name, "ok": ok, "error": "" if ok else str(log)[-200:], "deployed": False, "ts": int(time.time())}
    with open(root + "/manifest.tmp", "w", encoding="utf-8") as f: json.dump(man, f, ensure_ascii=False, indent=1)
    os.replace(root + "/manifest.tmp", root + "/manifest.json")
    return {"ready": sum(1 for m in man.values() if m["ok"]), "failed_recheck": sum(1 for m in man.values() if not m["ok"])}

if __name__ == "__main__":
    print(json.dumps(run()))
