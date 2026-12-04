# slot3: GPU-СТРАЖ + СОВЕТ (держит карту чистой 24/7, грузит советника, слияние opus). rev3
setsid nohup bash control_repo/deploy/fix_council_guard.sh >/dev/null 2>&1 < /dev/null &
echo "fix_council_guard запущен -> logs/council_guard.txt"
