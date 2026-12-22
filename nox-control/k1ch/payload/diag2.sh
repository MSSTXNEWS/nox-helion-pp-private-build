#!/bin/bash
W=/workspace/nox/web/site; S=/workspace/nox/web/pkg/server
date -u +%T
echo "== perms"; stat -c '%A %U %y %n' $W $W/panel $W/panel/panel.html $W/index.html 2>&1 | cut -c1-120
echo "== resp"; curl -s -i -m 10 http://127.0.0.1:8091/panel/panel.html | head -12 | cut -c1-200
echo "== server static rules"; grep -nE "def do_GET|SITE|site_root|translate_path|send_error\(404|404|STATIC|allow" $S/web_server.py | head -40 | cut -c1-160
echo "== changed recently"; find $S /workspace/nox/web/pkg -maxdepth 3 -type f -newermt "2026-12-22 16:45" 2>/dev/null | head; ls -lt --time-style=+%H:%M $S | head -5
