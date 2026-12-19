import json,collections
c=collections.Counter()
for l in open('/workspace/nox/state/swarm/swarm_247_ledger.jsonl'):
  try:d=json.loads(l)
  except:continue
  if not d.get('ok'): c[(d.get('status'),d.get('verdict'),str(d.get('reason'))[:60])]+=1
print(c.most_common(10))