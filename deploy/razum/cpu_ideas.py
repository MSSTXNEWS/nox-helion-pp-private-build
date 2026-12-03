"""Optional CPU draft model for two creative proposals on an owner's creative turn."""
import json
import os
import urllib.request

ALIAS = "ideas-qwen35-08b"
MODEL = "unsloth/Qwen3.5-0.8B-GGUF"
REVISION = "6ab461498e2023f6e3c1baea90a8f0fe38ab64d0"
WEIGHT = "Qwen3.5-0.8B-Q4_K_M.gguf"
SIZE = 532517120
SHA256 = "bd258782e35f7f458f8aced1adc053e6e92e89bc735ba3be89d38a06121dc517"


def propose(question):
    from supercontext import _allowed_url, packed
    url=os.getenv("NOX_CPU_IDEAS_URL","").rstrip("/")
    if not _allowed_url(url):
        return None
    payload={"model":ALIAS,"messages":[{"role":"system","content":"Предложи две существенно разные идеи по задаче. "
        "Финальный ответ: JSON-массив двух коротких строк. Это предложения для обсуждения."},
        {"role":"user","content":question[:600]}],"chat_template_kwargs":{"enable_thinking":False},
        "max_tokens":220,"temperature":0.6,"stream":False}
    req=urllib.request.Request(url+"/v1/chat/completions",data=packed(payload).encode(),headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=12) as reply:
            answer=json.load(reply)
        choice=answer["choices"][0]
        if answer.get("model")!=ALIAS or answer.get("truncated") or choice.get("finish_reason") in ("length","content_filter"):
            return None
        ideas=json.loads(choice["message"]["content"])
        if not isinstance(ideas,list) or len(ideas)!=2 or not all(isinstance(i,str) and 4<=len(i.strip())<=320 for i in ideas):
            return None
        if ideas[0].strip().casefold()==ideas[1].strip().casefold():
            return None
        return {"model":ALIAS,"revision":REVISION,"suggestions":ideas,"authority":"draft_only"}
    except (OSError,KeyError,IndexError,ValueError,TypeError):
        return None
