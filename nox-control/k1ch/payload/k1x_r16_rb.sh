#!/bin/bash
S=/workspace/nox/state
for b in $S/web_backup_r5_1797651584.tgz $S/web_backup_r5_1797651463.tgz; do echo "$b $(sha256sum $b | cut -c1-64) entries=$(tar -tzf $b | wc -l) rc=$? idx=$(tar -tzf $b | grep -c '^webserve/index.html$')"; done
mkdir -p /tmp/rbt && rm -rf /tmp/rbt/* && tar xzf $S/web_backup_r5_1797651584.tgz -C /tmp/rbt webserve/index.html webserve/sw.js webserve/config.runtime.js 2>&1 | head -3; ls -la /tmp/rbt/webserve | head; sha256sum /tmp/rbt/webserve/index.html | cut -c1-16; rm -rf /tmp/rbt
P=/workspace/nox/web/pkg/server
grep -n -E '^(CORE|RTE|GW|PRES|MEM|STT|TTS|VOICE|TRAITS|MUSIC) *=' $P/web_server.py | cut -c1-140
ss -ltn | awk 'NR>1{print $4}' | sed 's/.*://' | sort -n | uniq | tr '\n' ' '; echo
supervisorctl status | awk '{print $1,$2}' | grep -i -E 'presence|stt|tts|voice|music|rte|gateway|memory|traits|core' | head -20
ls /workspace/nox/state | grep -i -E 'presence|events'; ls /workspace/nox/state/presence 2>/dev/null | head; grep -n -E 'counter|events|def ' /workspace/nox/web/pkg/server/chat_presence.py | head -25
