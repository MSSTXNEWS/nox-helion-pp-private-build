# slot469: вынос ХОЛОДНОГО совета (glm-47, opus-35b) с диска по refetch-манифесту. По одной модели; sha+HEAD+not-in-use; без verified — отказ.
cd /workspace/nox || exit 0
T=control_repo/tools/nox_refetch.py; REP=control_reports/slot469.txt
[ -f "$T" ] || { echo "HOLD: нет $T"; exit 0; }
python3 -m py_compile "$T" || { echo "HOLD: py_compile"; exit 0; }
mkdir -p control_reports; : > "$REP"
{ echo "DISK_BEFORE: $(df -BG /workspace | tail -1)"
  echo "== MANIFEST BUILD"; timeout 780 python3 -I "$T" build glm-47 opus-35b 2>&1 | cut -c1-300
  for m in glm-47 opus-35b; do
    echo "== EVICT $m"; python3 -I "$T" evict "$m" 2>&1 | cut -c1-300
  done
  echo "DISK_AFTER: $(df -BG /workspace | tail -1)"
  echo "MANIFEST: /workspace/nox/state/refetch_manifest.json"
  python3 -I -c "
import json;m=json.load(open('state/refetch_manifest.json'))['entries']
for n,e in m.items():
    print('ENTRY',n,'verified=%s evicted=%s rev=%s gb=%s'%(e['verified'],e.get('evicted'),e['revision'],e['total_gb']))
    for f in e['files']: print('   sha256',f['local_sha256'],f['file'])
"
} 2>&1 | tee -a "$REP"
echo "$(date -u +%FT%TZ) slot469 вынос cold: см. $REP" >> control_reports/express_up.txt
