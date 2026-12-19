N=/workspace/nox
timeout 40 nice -n 19 find $N -maxdepth 5 \( -iname '*ace*step*' -o -iname 'ace-step*' \) -not -path '*/node_modules/*' -not -path '*venv*' 2>/dev/null | head -12 | while read p; do echo "$(du -sh "$p" 2>/dev/null | cut -f1) $p"; done
ls $N/music 2>&1 | head -8 | tr '\n' ' '; echo
df -h $N | tail -1
