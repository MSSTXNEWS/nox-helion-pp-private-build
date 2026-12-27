# read-only: what is growing on /workspace
df -h /workspace | tail -1
echo "--- new files >200M, last 120 min"
find /workspace -xdev -type f -mmin -120 -size +200M -printf '%s %TH:%TM %u %p\n' 2>/dev/null | sort -rn | head -15 | awk '{printf "%.1fG %s %s %s\n",$1/1073741824,$2,$3,$4}'
echo "--- top dirs"
du -xh --max-depth=2 /workspace 2>/dev/null | sort -rh | head -12
echo "--- download-like processes"
ps -eo pid,etime,comm | grep -Ei 'wget|curl|aria2|huggingface|hf$|rclone|rsync|git-lfs' || echo none
