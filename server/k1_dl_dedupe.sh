cd /workspace/nox/staging/catalog_dl || exit 0
ps aux | grep -c '[k]1_dl_catalog.py'
for d in */; do d=${d%/}; [ "$d" = "_status.jsonl" ] && continue
  repo=${d#*__}; base=${repo##*__}; sz=$(du -sm "$d" | cut -f1)
  hit=$(find /workspace/nox/models /workspace/nox/voice_models /workspace/nox/vendor /workspace/nox/data -maxdepth 4 -type d -iname "*${base}*" 2>/dev/null | head -1)
  if [ -n "$hit" ]; then echo "DUP ${sz}MB $d == $hit"; rm -rf -- "/workspace/nox/staging/catalog_dl/$d"; else echo "NEW ${sz}MB $d"; fi
done
df -h /workspace | tail -1
