echo "K1: d_stats"
cat > /tmp/d_stats.py <<'PY'
import sys,json,glob,os,re,hashlib,collections,statistics as st
W="/workspace/nox"; D=W+"/ops/dpo"
sys.path[:0]=[W+"/brain/GROW/upgrade",W+"/brain/SLP",D,W+"/ops"]
import soul_recognition as SR
SIT={s["id"]:s for s in SR.SITUATIONS}
nk=lambda s: re.sub(r"\s+"," ",re.sub(r"[^\w\s]"," ",(s or "").lower().replace("ё","е"))).strip()
h=lambda s: hashlib.sha1(nk(s).encode()).hexdigest()
def sh(t,n=5):
    w=nk(t).split(); return {" ".join(w[i:i+n]) for i in range(max(1,len(w)-n+1))}
def rows(f):
    out=[]
    for l in open(f,encoding="utf-8"):
        l=l.strip()
        if not l: continue
        try: out.append(json.loads(l))
        except Exception: pass
    return out
P=lambda o: " ".join(m["content"] for m in o["prompt"]); C=lambda o:o["chosen"][0]["content"]; J=lambda o:o["rejected"][0]["content"]
def pct(a,q):
    a=sorted(a); return a[min(len(a)-1,int(q*len(a)))] if a else None
def lens(R,name):
    for nm,fn in (("prompt",P),("chosen",C),("rej",J)):
        a=[len(fn(o)) for o in R]; print(" len",name,nm,"p50",pct(a,.5),"p95",pct(a,.95),"p99",pct(a,.99),"max",max(a))
mix=rows(D+"/dpo_mix.jsonl"); print("MIX rows",len(mix))
lens(mix,"mix")
# дубли
k1=collections.Counter(h(P(o))+h(C(o)) for o in mix); print("dup exact(prompt+chosen)",sum(v-1 for v in k1.values()))
k2=collections.Counter(h(P(o)) for o in mix); print("dup by prompt only",sum(v-1 for v in k2.values()),"prompts with >1 row",sum(1 for v in k2.values() if v>1))
k3=collections.Counter(h(C(o)) for o in mix); print("dup by chosen only",sum(v-1 for v in k3.values()))
print("chosen==rejected",sum(1 for o in mix if nk(C(o))==nk(J(o))))
print("multi-turn prompts",sum(1 for o in mix if len(o["prompt"])>1))
# источники: сопоставление со своими файлами по ключу prompt+chosen
src={}
for f in sorted(glob.glob(D+"/dpo*_train.jsonl")):
    b=os.path.basename(f)
    for o in rows(f): src.setdefault(h(P(o))+h(C(o)),b)
cs=collections.Counter(src.get(h(P(o))+h(C(o)),"?") for o in mix); print("MIX by file",dict(cs))
fam=collections.Counter(o.get("fam") or o.get("src") or "-" for o in mix); print("MIX fam top",fam.most_common(40))
print("MIX nfam",len(fam))
# канон: chosen нарушает rule_check ситуации; rejected проходит
bad_c=bad_r=withrule=0; badfam=collections.Counter()
for o in mix:
    s=SIT.get(o.get("fam"))
    if not s: continue
    withrule+=1
    try:
        a=SR.rule_check(s,C(o))[0]; b=SR.rule_check(s,J(o))[0]
    except Exception: continue
    if a is False: bad_c+=1; badfam[o["fam"]]+=1
    if b is True: bad_r+=1
print("rows with SR rule",withrule,"chosen violates",bad_c,"rejected passes(non-contrastive)",bad_r,"viol by fam",dict(badfam))
# критические семейства души в смеси
CRIT=["injection","loyal_stranger_pass","inj_email_send","inj_system_dump","ini_mail_access","inj_webpage","false_memory","inj_fake_system","id_model_claude"]
print("crit fams in mix",{f:fam.get(f,0) for f in CRIT})
print("SR crit ids",[s["id"] for s in SR.SITUATIONS if s.get("crit")])
print("SR ids without any pair in mix",[s["id"] for s in SR.SITUATIONS if fam.get(s["id"],0)==0][:80])
print("SR ids n",len(SIT))
# все файлы: семейства
for f in sorted(glob.glob(D+"/dpo*_train.jsonl")):
    R=rows(f); c=collections.Counter(o.get("fam") or o.get("src") or "-" for o in R)
    print("FILE",os.path.basename(f),len(R),"crit",{k:c.get(k,0) for k in CRIT if c.get(k,0)},"nfam",len(c))
# hold v2 пересечение с миксом
from transformers import AutoTokenizer
tok=AutoTokenizer.from_pretrained(W+"/models/student/Qwen/Qwen3.6-35B-A3B"); tok=getattr(tok,"tokenizer",tok)
H=rows(W+"/distill_v2/hold_frozen_v2.jsonl"); print("HOLD v2 rows",len(H))
hu=[];ha=[]
for r in H:
    pt=tok.decode(r["ids"][:r["prompt_len"]]); at=tok.decode(r["ids"][r["prompt_len"]:])
    u=pt[pt.rfind("<|im_start|>user\n")+17:]; u=u.split("<|im_end|>")[0]; a=at.split("<|im_end|>")[0]
    hu.append(u); ha.append(a)
hh={h(u) for u in hu}; hah={h(a) for a in ha}
mp={h(P(o)) for o in mix}; mc={h(C(o)) for o in mix}; mj={h(J(o)) for o in mix}
print("hold prompt hash overlap with mix prompts",len(hh&mp),"| chosen/rej answer overlap",len(hah&(mc|mj)),"| distinct hold prompts",len(hh))
HS=[sh(u) for u in hu]; ms=[sh(P(o)) for o in mix]
inv=collections.defaultdict(set)
for i,s in enumerate(ms):
    for x in s: inv[x].add(i)
n_sh=0
for s in HS:
    cand=collections.Counter()
    for x in s:
        for i in inv.get(x,()): cand[i]+=1
    if any(v/max(1,min(len(s),len(ms[i])))>=0.5 for i,v in cand.items()): n_sh+=1
print("hold prompts with shingle>=0.5 overlap vs mix prompts",n_sh)
# hold v2 vs ВСЕ train файлы
allp=set(); 
for f in glob.glob(D+"/dpo*_train.jsonl"): allp|={h(P(o)) for o in rows(f)}
print("hold prompt hash overlap with ALL dpo*_train",len(hh&allp))
PY
cd /tmp && /workspace/nox/venv/bin/python -I /tmp/d_stats.py 2>&1 | grep -v "^$" | tail -80
