import json,collections,re,csv
p='/workspace/nox/state/task_admin/registry.json'
d=json.load(open(p))
def items(d):
    if isinstance(d,list):return d
    for k in('tasks','items','registry','entries'):
        if isinstance(d.get(k),(list,dict)):
            v=d[k];return v if isinstance(v,list) else [dict(v[i],id=i) if isinstance(v[i],dict) else {'id':i} for i in v]
    return [dict(v,id=k) if isinstance(v,dict) else {'id':k} for k,v in d.items()]
it=items(d);print('top',type(d).__name__,list(d)[:8] if isinstance(d,dict) else '', 'n=',len(it))
st=collections.Counter();fam=collections.Counter();both=collections.Counter()
w=csv.writer(open('/workspace/nox/state/mind/taskadmin_ids.csv','w'))
for x in it:
    i=str(x.get('id') or x.get('task_id') or x.get('key') or '');s=str(x.get('status') or x.get('state') or '?')
    f=re.sub(r'[-_:]?[A-Za-z]*\d.*','',i) or i[:12]
    st[s]+=1;fam[f]+=1;both[(f,s)]+=1;w.writerow([i,s,f])
print('status',dict(st));print('families',fam.most_common(30))
print('uniq ids',len({str(x.get("id") or x.get("task_id")) for x in it}))
