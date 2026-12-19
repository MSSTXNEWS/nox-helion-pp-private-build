import json,fcntl,shutil,time,os,sys
N='/workspace/nox'; B=N+'/state/proposals/contracts/ready_safe_batch.jsonl'; C=N+'/state/proposals/canon_gap/cards.jsonl'
if os.path.exists(N+'/channel/STOP'): print('STOP'); sys.exit(0)
have=set()
for l in open(B):
    try: have.add(json.loads(l)['task_id'])
    except: pass
cards=[]
for l in open(C):
    try: d=json.loads(l)
    except: continue
    tid='canon_gap:'+d['card_id']
    if tid in have: continue
    cards.append({'task_id':tid,'title':d.get('title','')[:120],'carrier':'organs/swarm/safe_handlers.py','handler':'code_check','apply_allowed':True,'status':'READY_SAFE','src':'k1x_feed_20261219'})
shutil.copy(B,B+'.bak_k1x_%d'%int(time.time()))
n=int(sys.argv[1]) if len(sys.argv)>1 else 300
batch=cards[:n]
with open(B,'a') as f:
    fcntl.flock(f,fcntl.LOCK_EX); f.write(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in batch)); f.flush(); os.fsync(f.fileno()); fcntl.flock(f,fcntl.LOCK_UN)
print('appended',len(batch),'remaining',len(cards)-len(batch),'total_lines',sum(1 for _ in open(B)))
