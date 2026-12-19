import json,re,time,collections,pathlib
R=pathlib.Path('/workspace/nox')
canon=json.load(open(R/'state/lanes_repo/nox-control/k1ch/payload/canon_ids.json'))
reg=open(R/'state/task_admin/registry.json').read()
pat=re.compile(r'\b[A-Z][A-Z0-9]*(?:[-_][A-Z0-9]+)*-[A-Z]{0,2}\d{1,6}[a-z]?\b')
have=set(pat.findall(reg))
out=R/'state/proposals/canon_gap';out.mkdir(parents=True,exist_ok=True)
fam=collections.defaultdict(lambda:[0,0]);cards=[]
for c in canon:
    f=c['fam'];fam[f][0]+=1
    if c['id'] in have: fam[f][1]+=1;continue
    cards.append({'card_id':'CG-'+c['id'],'canon_id':c['id'],'family':f,'title':c['snip'],'defined_in_canon_table':c['defn'],
      'gate':c['gate'] or 'TBD(ContractForge)','proposed_status':'needs_contract','source':'NOX_CANON_UNIFIED_v32',
      'created':int(time.time()),'note':'карточка-предложение; в registry.json НЕ внесена; критерий PASS и путь определяет ContractForge/владелец'})
with open(out/'cards.jsonl','w') as w:
    for c in cards:w.write(json.dumps(c,ensure_ascii=False)+'\n')
s={'ts':int(time.time()),'canon_ids':len(canon),'registry_tokens':len(have),'covered':len(canon)-len(cards),'gap_cards':len(cards),
   'by_family':{k:{'canon':v[0],'in_registry':v[1],'gap':v[0]-v[1]} for k,v in sorted(fam.items(),key=lambda x:-x[1][0])}}
json.dump(s,open(out/'summary.json','w'),ensure_ascii=False,indent=1)
print(json.dumps({k:s[k] for k in('canon_ids','registry_tokens','covered','gap_cards')}))
print(' '.join(f"{k}:{v['canon']}/{v['gap']}" for k,v in list(s['by_family'].items())[:28]))
