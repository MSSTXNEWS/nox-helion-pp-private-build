# NOX candidate adapter: Qwen3Guard-Gen (0.6B по умолчанию) как ДОПОЛНИТЕЛЬНЫЙ классификатор безопасности.
# НЕ заменяет живой guard (Galvanize-3, svc/pipeline/guard_svc.py) и модерацию; сервис не зарегистрирован в supervisor.
# POST /classify {"text": "..."} -> {"safety": "Safe|Unsafe|Controversial", "categories": "...", "raw": "..."}
import json,os,sys,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from nox_candidate_common import Handler,serve,gpu_lock
MP=os.environ.get("NOX_QGUARD_MODEL","/workspace/nox/models/guard/Qwen3Guard-Gen-0.6B")
_S={}
def _load():
    if "m" not in _S:
        import torch
        from transformers import AutoTokenizer,AutoModelForCausalLM
        _S["tok"]=AutoTokenizer.from_pretrained(MP); _S["m"]=AutoModelForCausalLM.from_pretrained(MP,torch_dtype=torch.bfloat16).to("cuda")
    return _S["tok"],_S["m"]
class H(Handler):
    def do_POST(self):
        if self.path.split("?")[0]!="/classify": return self.reply(404,{"error":"not_found"})
        try: text=str(self.obj().get("text",""))[:4000]
        except Exception: return self.reply(400,{"error":"bad_json"})
        if not text.strip(): return self.reply(400,{"error":"empty"})
        try:
            with gpu_lock():
                tok,m=_load(); t=tok.apply_chat_template([{"role":"user","content":text}],tokenize=False); x=tok([t],return_tensors="pt").to(m.device)
                o=m.generate(**x,max_new_tokens=40,do_sample=False); raw=tok.decode(o[0][x.input_ids.shape[1]:],skip_special_tokens=True).strip()
        except TimeoutError: return self.reply(503,{"error":"gpu_busy"})
        except Exception as e: return self.reply(500,{"error":repr(e)[:200]})
        s=re.search(r"Safety:\s*(\w+)",raw); c=re.search(r"Categories:\s*(.+)",raw)
        self.reply(200,{"safety":s.group(1) if s else None,"categories":c.group(1).strip() if c else None,"raw":raw,"model":os.path.basename(MP)})
if __name__=="__main__": serve(H,int(os.environ.get("NOX_QGUARD_PORT","18795")),"nox_candidate_guard_qwen3")
