import re,collections,json
L=open('/tmp/cn/c.md',encoding='utf-8').read().split('\n')
ID=re.compile(r'\b([A-Z][A-Z0-9]{0,9})-(\d{1,4})([a-z]?)\b')
defs=collections.defaultdict(list); refs=collections.defaultdict(list)
for i,l in enumerate(L,1):
    s=l.replace('\\','')
    m=re.match(r'^\s*(?:\|\s*|[-*]\s*|#+\s*)?\**\s*([A-Z][A-Z0-9]{0,9}-\d{1,4}[a-z]?)\b\**',s)
    if m and ('|' in s[:3] or s.lstrip().startswith(('-','*','#','**'))):
        defs[m.group(1)].append(i)
    for mm in ID.finditer(s):
        refs[mm.group(0)].append(i)
json.dump({'defs':defs,'refs':{k:v[:5] for k,v in refs.items()},'nref':{k:len(v) for k,v in refs.items()}},open('idx.json','w'))
fam=collections.Counter(k.split('-')[0] for k in refs)
print(len(refs),len(defs))
print(fam.most_common(60))
dup={k:v for k,v in defs.items() if len(v)>1}
print(len(dup))
fd=collections.Counter(k.split('-')[0] for k in dup)
print(fd.most_common(30))
