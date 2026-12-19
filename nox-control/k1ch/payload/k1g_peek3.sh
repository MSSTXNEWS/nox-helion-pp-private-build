#!/bin/bash
W=/workspace/nox/web/pkg/server
sed -n 625,665p $W/web_server.py | cut -c1-200
echo =====; sed -n 700,740p $W/web_server.py | cut -c1-200
echo =====; grep -n -E '^def |^import|^from' $W/creative_proxy.py | head -40 | cut -c1-140
echo =====; sed -n 528,540p $W/web_server.py | cut -c1-200; grep -n '_canon_graphic_submit' $W/web_server.py | head -3
