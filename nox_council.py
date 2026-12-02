#!/usr/bin/env python3
# Агрегатор NOX: спросить советников параллельно -> свод одним голосом -> журнал (для ночного поглощения).
import json, os, sys, time, urllib.request, concurrent.futures as cf

N = "/workspace/nox"
JOURNAL = f"{N}/state/progress/council_journal.jsonl"
ADVISORS = {
    "glm": "http://127.0.0.1:8191/v1/chat/completions",
    "opus": "http://127.0.0.1:8192/v1/chat/completions",
}
FUSER = "opus"  # кто сводит (сильный рассуждающий); финал — голосом NOX

def ask(url, messages, max_tokens=512, temp=0.6, timeout=600):
    body = json.dumps({"messages": messages, "max_tokens": max_tokens,
                       "temperature": temp}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.load(r)
    return d["choices"][0]["message"].get("content", "").strip()

def council(question):
    # 1) параллельно спрашиваем советников
    cand = {}
    with cf.ThreadPoolExecutor(max_workers=len(ADVISORS)) as ex:
        futs = {ex.submit(ask, url, [{"role": "user", "content": question}]): name
                for name, url in ADVISORS.items()}
        for f in cf.as_completed(futs):
            name = futs[f]
            try: cand[name] = f.result()
            except Exception as e: cand[name] = f"<ошибка: {e}>"
    # 2) свод: сильный советник сводит лучшее в один ответ голосом NOX
    parts = "\n\n".join(f"[Советник {k}]:\n{v}" for k, v in cand.items())
    fuse_prompt = (
        f"Вопрос: {question}\n\nНиже ответы нескольких советников. "
        f"Сведи лучшее из них в ОДИН развёрнутый, умный ответ от первого лица, "
        f"своим голосом, без упоминания советников. Разреши противоречия, "
        f"добавь глубину, предложи что-то сверх ожиданий.\n\n{parts}")
    fused = ask(ADVISORS[FUSER], [{"role": "user", "content": fuse_prompt}], max_tokens=700)
    # 3) журнал (для ночного поглощения/дистилляции)
    rec = {"ts": time.time(), "q": question, "candidates": cand, "fused": fused}
    os.makedirs(os.path.dirname(JOURNAL), exist_ok=True)
    with open(JOURNAL, "a") as fp: fp.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return cand, fused

if __name__ == "__main__":
    q = sys.argv[1] if len(sys.argv) > 1 else "Объясни коротко, что делает NOX особенным."
    cand, fused = council(q)
    for k, v in cand.items():
        print(f"\n=== Советник {k} ===\n{v[:400]}")
    print(f"\n=== СВОД (голос NOX) ===\n{fused}\n")
    print(f"journal → {JOURNAL}")
