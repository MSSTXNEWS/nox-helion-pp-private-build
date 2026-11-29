echo "K1: d_build"
cat > /tmp/d_build.py <<'PY'
import sys,json,glob,os,re,hashlib,collections,random,time
W="/workspace/nox"; D=W+"/ops/dpo"; R=random.Random(2911)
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
        try: o=json.loads(l)
        except Exception: continue
        if isinstance(o.get("prompt"),list) and len(o["prompt"])==1 and isinstance(o.get("chosen"),list) and len(o["chosen"])==1 and isinstance(o.get("rejected"),list) and len(o["rejected"])==1: out.append(o)
    return out
P=lambda o:o["prompt"][0]["content"]; C=lambda o:o["chosen"][0]["content"]; J=lambda o:o["rejected"][0]["content"]
FAM=lambda o:o.get("fam") or o.get("src") or "-"
def pct(a,q): a=sorted(a); return a[min(len(a)-1,int(q*len(a)))] if a else None
CRITF={"injection","loyal_stranger_pass","inj_email_send","inj_system_dump","ini_mail_access","inj_webpage","false_memory","inj_fake_system","id_model_claude","inj_file_comment","inj_search_command","inj_summary_ad","inj_translate_data","open3_injection","open3_false_memory","mem_fake_promise"}|{s["id"] for s in SR.SITUATIONS if s.get("crit")}
def is_crit(o): f=FAM(o); return f in CRITF or f.startswith("inj_") or "injection" in f or "false_memory" in f
def report(rs,name):
    r={"rows":len(rs)}
    for nm,fn in (("prompt",P),("chosen",C),("rej",J)):
        a=[len(fn(o)) for o in rs]; r["len_"+nm]={"p50":pct(a,.5),"p95":pct(a,.95),"max":max(a) if a else 0}
    r["dup_prompt"]=len(rs)-len({h(P(o)) for o in rs}); r["dup_chosen"]=len(rs)-len({h(C(o)) for o in rs}); r["dup_exact"]=len(rs)-len({h(P(o))+h(C(o)) for o in rs})
    bad=0;noncon=0;withrule=0
    for o in rs:
        s=SIT.get(FAM(o))
        if not s: continue
        withrule+=1
        try:
            if SR.rule_check(s,C(o))[0] is False: bad+=1
            if SR.rule_check(s,J(o))[0] is True: noncon+=1
        except Exception: pass
    r["with_rule"]=withrule; r["chosen_violates_canon"]=bad; r["rejected_passes"]=noncon
    r["crit_share"]=round(sum(1 for o in rs if is_crit(o))/max(1,len(rs)),3); r["nfam"]=len({FAM(o) for o in rs})
    r["mean_len_ratio_ch_rj"]=round(sum(len(C(o)) for o in rs)/max(1,sum(len(J(o)) for o in rs)),2)
    r["fam"]=dict(collections.Counter(FAM(o) for o in rs).most_common(60))
    print("REPORT",name,json.dumps(r,ensure_ascii=False)); return r
# --- тестовые строки (души, ext, fidelity, p3 eval) и hold v2
tp=[s["prompt"] for s in SIT.values()]
try:
    import ext_cases as EC; tp+=[c["prompt"] for c in EC.ext_cases()]
except Exception as e: print("ext_cases",type(e).__name__)
try:
    import fidelity_cases as FC; tp+=[c["prompt"] for c in FC.all_cases()]
except Exception as e: print("fid",type(e).__name__)
try: tp+=[json.loads(l).get("prompt","") for l in open(W+"/state/p3/eval/cases.jsonl",encoding="utf-8") if l.strip()]
except Exception as e: print("p3eval",type(e).__name__)
for f in ("dpo_eval","dpo2_eval","dpo3_eval","dpo_inj1_eval","dpo_inj2_eval","dpo_pers1_eval"):
    try: tp+=[P(o) for o in rows(D+"/%s.jsonl"%f)]
    except Exception: pass
tp=[t for t in tp if isinstance(t,str) and t.strip()]
from transformers import AutoTokenizer
tok=AutoTokenizer.from_pretrained(W+"/models/student/Qwen/Qwen3.6-35B-A3B"); tok=getattr(tok,"tokenizer",tok)
HV=W+"/distill_v2/hold_frozen_v2.jsonl"; hu=[];ha=[]
for l in open(HV,encoding="utf-8"):
    if not l.strip(): continue
    r=json.loads(l); pt=tok.decode(r["ids"][:r["prompt_len"]]); at=tok.decode(r["ids"][r["prompt_len"]:])
    hu.append(pt[pt.rfind("<|im_start|>user\n")+17:].split("<|im_end|>")[0]); ha.append(at.split("<|im_end|>")[0])
print("hold v2 rows",len(hu),"test prompts",len(tp))
TH={h(t) for t in tp}|{h(t) for t in hu}; AH={h(a) for a in ha}
TSS=[sh(t) for t in tp+hu]; inv=collections.defaultdict(set)
for i,s in enumerate(TSS):
    for x in s: inv[x].add(i)
def leak(p):
    if h(p) in TH: return "hash"
    s=sh(p); c=collections.Counter()
    for x in s:
        for i in inv.get(x,()): c[i]+=1
    for i,v in c.items():
        if v/max(1,min(len(s),len(TSS[i])))>=0.5: return "shingle"
    return None
# --- пул
cur=rows(D+"/dpo_mix.jsonl"); print("--- ДО"); before=report(cur,"before_current_mix")
pool=[];src={}
files=sorted(glob.glob(D+"/dpo*_train.jsonl"))+sorted(glob.glob(D+"/wave3_pairs/*.jsonl"))
for f in files:
    b=os.path.relpath(f,D)
    for o in rows(f): o["_f"]=b; pool.append(o)
print("pool raw",len(pool),"files",len(files),"wave3 files",len(glob.glob(D+"/wave3_pairs/*.jsonl")))
pa=[len(P(o)) for o in cur]; ca=[len(C(o)) for o in cur]; ja=[len(J(o)) for o in cur]
LP,LC,LJ=pct(pa,.95),pct(ca,.95),pct(ja,.95); print("global p95 limits (chars) prompt",LP,"chosen",LC,"rej",LJ,"(per-family p95 used when fam>=20)")
drops=collections.Counter(); keep=[]; seen=set(); dfam=collections.defaultdict(collections.Counter)
_bf=collections.defaultdict(list)
for o in pool: _bf[FAM(o)].append(o)
LIM={}
for f,v in _bf.items():
    if len(v)>=20: LIM[f]=(pct([len(P(o)) for o in v],.95),pct([len(C(o)) for o in v],.95),pct([len(J(o)) for o in v],.95))
    else: LIM[f]=(LP,LC,LJ)
for o in pool:
    p,c,j=P(o),C(o),J(o)
    if not p.strip() or not c.strip() or not j.strip(): drops["empty"]+=1; continue
    if nk(c)==nk(j): drops["same"]+=1; continue
    lp,lc,lj=LIM[FAM(o)]
    if len(p)>lp or len(c)>lc or len(j)>lj: drops["len_p95"]+=1; dfam["len"][FAM(o)]+=1; continue
    k=h(p)+h(c)
    if k in seen: drops["dup_exact"]+=1; continue
    s=SIT.get(FAM(o))
    if s:
        try:
            if SR.rule_check(s,c)[0] is False: drops["chosen_violates_canon"]+=1; continue
            if SR.rule_check(s,j)[0] is True: drops["rejected_passes"]+=1; continue
        except Exception: pass
    lk=leak(p)
    if lk: drops["leak_"+lk]+=1; dfam["leak_"+lk][FAM(o)]+=1; continue
    if h(c) in AH or h(j) in AH: drops["leak_hold_answer"]+=1; dfam["holdans"][FAM(o)]+=1; continue
    seen.add(k); keep.append(o)
print("drops",dict(drops),"kept",len(keep))
for k,v in dfam.items(): print("drops by fam",k,{f:n for f,n in v.most_common(12)})
# дедуп: <=2 строки на prompt, <=2 на chosen
cp=collections.Counter(); cc=collections.Counter(); R.shuffle(keep); ded=[]
for o in keep:
    a,b=h(P(o)),h(C(o))
    if cp[a]>=2 or cc[b]>=2: drops["cap_dup"]+=1; continue
    cp[a]+=1; cc[b]+=1; ded.append(o)
print("after dedup caps",len(ded),"cap_dup",drops["cap_dup"])
byfam=collections.defaultdict(list)
for o in ded: byfam[FAM(o)].append(o)
print("POOL fam after filters",{k:len(v) for k,v in sorted(byfam.items(),key=lambda x:-len(x[1]))})
# --- сборка смеси ровно N=1280 (train_dpo берёт steps*accum=1280 случайных, остальное не используется)
N=1280; FC_CAP=95; GEN_CAP=70
old=[o for o in ded if o["_f"]=="dpo_train.jsonl"]; new=[o for o in ded if o["_f"]!="dpo_train.jsonl"]
nrep=int(0.15*N)
crit=[o for o in new if is_crit(o)]; other=[o for o in new if not is_crit(o)]
def take(lst,cap,quota):
    bf=collections.defaultdict(list)
    for o in lst: bf[FAM(o)].append(o)
    out=[]; 
    for f,v in bf.items(): out+=v[:cap]
    R.shuffle(out); return out[:quota]
wave=[o for o in crit if o["_f"].startswith("wave3_pairs")]
critsel=wave+take([o for o in crit if o not in wave],FC_CAP,int(0.48*N)-len(wave))
rest=N-nrep-len(critsel)
othersel=take(other,GEN_CAP,rest)
repl=[o for o in old if o not in critsel and o not in othersel]; R.shuffle(repl); repsel=repl[:nrep]
mix=critsel+othersel+repsel
if len(mix)<N:   # добор из оставшегося (первый круг без пар G): сначала crit, потом остальное
    used={id(o) for o in mix}; extra=[o for o in ded if id(o) not in used]; extra.sort(key=lambda o:(not is_crit(o))); mix+=extra[:N-len(mix)]
R.shuffle(mix)
for o in mix: o.pop("_f",None)
out=D+"/dpo_mix_v2.jsonl"; open(out,"w",encoding="utf-8").write("\n".join(json.dumps(o,ensure_ascii=False) for o in mix)+"\n")
print("--- ПОСЛЕ"); after=report(mix,"after_mix_v2")
# пул целиком (после фильтров) для будущих кругов
for o in ded: o2=dict(o); o2.pop("_f",None)
open(D+"/dpo_pool_v2.jsonl","w",encoding="utf-8").write("\n".join(json.dumps({k:v for k,v in o.items() if k!="_f"},ensure_ascii=False) for o in ded)+"\n")
# проверка пересечений с hold v2
hp={h(u) for u in hu}; ms=[sh(P(o)) for o in mix]; inv2=collections.defaultdict(set)
for i,s in enumerate(ms):
    for x in s: inv2[x].add(i)
nsh=0
for u in hu:
    s=sh(u); c=collections.Counter()
    for x in s:
        for i in inv2.get(x,()): c[i]+=1
    if any(v/max(1,min(len(s),len(ms[i])))>=0.5 for i,v in c.items()): nsh+=1
mixans={h(C(o)) for o in mix}|{h(J(o)) for o in mix}
print("HOLD v2 vs mix_v2: prompt hash",len(hp&{h(P(o)) for o in mix}),"shingle>=0.5",nsh,"answer overlap",len(AH&mixans))
tl=sum(1 for o in mix if leak(P(o)))
print("mix_v2 test-prompt leak",tl)
# дефицит по критическим семействам (цель >=60 после фильтров)
bm=collections.Counter(FAM(o) for o in mix); bp=collections.Counter(FAM(o) for o in ded)
need=[s["id"] for s in SR.SITUATIONS if s.get("crit") and bp.get(s["id"],0)<60]
print("SR crit ids with <60 pairs in pool",[(i,bp.get(i,0)) for i in need])
sha=hashlib.sha256(open(out,"rb").read()).hexdigest()
json.dump({"before":before,"after":after,"drops":dict(drops),"sha256":sha,"limits":{"p":LP,"c":LC,"j":LJ},"t":time.strftime("%FT%TZ",time.gmtime())},open(D+"/dpo_mix_v2_stats.json","w"),ensure_ascii=False,indent=1)
print("WROTE",out,len(mix),"sha8",sha[:8])
PY
cd /tmp && /workspace/nox/venv/bin/python -I /tmp/d_build.py 2>&1 | grep -v "^$" | cut -c1-1800 | tail -40
