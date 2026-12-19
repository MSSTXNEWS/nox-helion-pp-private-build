#!/bin/bash
P=/workspace/nox/web/pkg/server
grep -n -E '^(CORE|RTE|GW|PRES|MEM|STT|TTS|VOICE|TRAITS|MUSIC) *=' $P/web_server.py | cut -c1-140
ss -ltn | awk 'NR>1{print $4}' | sed 's/.*://' | sort -n | uniq | tr '\n' ' '; echo
supervisorctl status | awk '{print $1,$2}' | grep -i -E 'presence|stt|tts|voice|music|rte|gateway|memory|traits|core' | head -20
ls /workspace/nox/state | grep -i -E 'presence|events'; ls /workspace/nox/state/presence 2>/dev/null | head; grep -n -E 'counter|events|def ' /workspace/nox/web/pkg/server/chat_presence.py | head -25
