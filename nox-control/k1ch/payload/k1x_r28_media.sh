PID=$(ss -ltnp | grep ':8510 ' | grep -o 'pid=[0-9]*' | head -1 | cut -d= -f2); echo pid=$PID; tr '\0' ' ' < /proc/$PID/cmdline | cut -c1-200; echo; readlink /proc/$PID/cwd
F=$(tr '\0' '\n' < /proc/$PID/cmdline | grep -E '\.py$' | head -1); [ "${F#/}" = "$F" ] && F=$(readlink /proc/$PID/cwd)/$F; echo "src=$F lines=$(wc -l < $F)"
grep -n -E "path ==|path in|startswith|\.get\(['\"]|\[['\"][a-z_]+['\"]\]|def (do_|h_|_[a-z]+)|send_response|40[0-9]|50[0-9]|Content-Type" $F | cut -c1-165 | head -55
