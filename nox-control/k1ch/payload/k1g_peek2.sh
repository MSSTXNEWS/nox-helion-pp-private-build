#!/bin/bash
W=/workspace/nox/web/pkg/server
ls -la $W | head -20
grep -n -E 'graphics|_callback|def do_POST|def do_GET|POST_PRIVATE|GET_PUBLIC' $W/web_server.py $W/service_routes_v7.py | cut -c1-220 | head -40
sed -n 515,535p $W/service_routes_v7.py
sed -n 676,700p $W/service_routes_v7.py
grep -n -A12 'def _callback' $W/service_routes_v7.py | cut -c1-200
curl -s -m5 http://127.0.0.1:8188/object_info/UnetLoaderGGUF | head -c 600
