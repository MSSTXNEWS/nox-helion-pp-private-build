"""Readiness of named inference routes. Model discovery alone is not a readiness check."""
import json
import os
import re
import sys
import urllib.request


def check(base, alias, a, b, timeout):
    payload={"model":alias, "messages":[{"role":"user","content":f"{a}+{b}=? Ответь только числом."}],
             "temperature":0, "max_tokens":32}
    req=urllib.request.Request(base+"/v1/chat/completions",data=json.dumps(payload).encode(),
                               headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=timeout) as reply:
        data=json.load(reply)
    if not isinstance(data, dict) or data.get("model") != alias or data.get("truncated") is True:
        return False
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return False
    choice = choices[0]
    if choice.get("finish_reason") not in (None, "stop") or not isinstance(choice.get("message"), dict):
        return False
    content = choice["message"].get("content")
    return isinstance(content, str) and bool(re.fullmatch(r"\s*"+str(a+b)+r"[.!]?\s*",content))


def main():
    base=os.environ.get("NOX_SWAP_URL","http://127.0.0.1:8200").rstrip("/")
    roles=[("ctx-14b-1m",7,6),(os.environ.get("NOX_WARM_ADVISOR","adv-qwen3-30b-a3b"),4,5)]
    if roles[0][0]==roles[1][0]:
        print("HOLD: нужен отдельный советник");return 1
    try:
        with urllib.request.urlopen(base+"/v1/models",timeout=8) as reply:
            models={r["id"] for r in json.load(reply)["data"]}
        for alias,a,b in roles:
            if alias not in models or not check(base,alias,a,b,220):
                print("HOLD: маршрут не прошёл содержательную пробу:",alias);return 1
            print("Проба пройдена:",alias,flush=True)
    except (OSError,TypeError,ValueError,KeyError,IndexError) as exc:
        print("HOLD:",type(exc).__name__);return 1
    return 0


if __name__=="__main__":
    sys.exit(main())
