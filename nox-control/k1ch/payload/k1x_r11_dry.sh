#!/bin/bash
K1X_OUT=/tmp/web_server.py.k1x python3 /workspace/nox/state/lanes_repo/nox-control/k1ch/payload/k1x_r11_routes.py && grep -n -B1 -A2 'health_routes' /tmp/web_server.py.k1x | head -14
