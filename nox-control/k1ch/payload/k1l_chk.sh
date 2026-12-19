#!/bin/bash
N=/workspace/nox
for p in 8200 8290 8121 8081 8082 8384; do for path in /health /v1/models /; do echo "$p$path $(curl -s -m 8 -o /dev/null -w '%{http_code} %{time_total}s' http://127.0.0.1:$p$path)"; done; done
supervisorctl status nox_model_proxy nox_llama_swap nox_guard_q3 nox_bge_m3_embed caddy | cut -c1-90
uptime
