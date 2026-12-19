import re,json
t=open('/home/claude/inventory_download_vs_integrate.md',encoding='utf-8').read().split('\n')
rows={'A':[],'B':[]}
for l in t:
    m=re.match(r'^\|\s*(А|A|Б)-(\d\d)\s*\|(.*)\|\s*$',l)
    if m:
        c=[x.strip() for x in m.group(3).split('|')]
        if len(c)>=7:
            k='A' if m.group(1)in ("А","A") else 'B'
            rows[k].append(dict(n=int(m.group(2)),canon=c[0],what=c[1],lic=c[2],where=c[3],block=c[4],gate=c[5],p=c[6]))
print(len(rows['A']),len(rows['B']))
json.dump(rows,open('inv.json','w'),ensure_ascii=False)
for k in rows:
    import collections
    print(k,collections.Counter(r['p'] for r in rows[k]),collections.Counter(r['gate'].split()[0] for r in rows[k]))
