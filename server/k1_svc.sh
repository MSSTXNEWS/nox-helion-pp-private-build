supervisorctl status 2>&1 | awk '$2=="RUNNING"{print $1}' | tr '\n' ' '; echo
echo ---C
for f in /etc/supervisor/conf.d/*.conf; do n=$(sed -n 's/^\[program:\(.*\)\]/\1/p' $f | head -1); c=$(grep -m1 '^command' $f | cut -c9-150); echo "$c" | grep -qiE "channel|web_server|cl_lanes|bridge|tunnel|caddy|8091|k1send|inbox" && echo "$n: $c"; done
echo ---P; ps -eo pid,ppid,args | grep -E "web_server.py|cl_lane|drive_channel|k1_cmd|claude_chan" | grep -v grep | cut -c1-150
