#!/bin/bash
# только чтение: кто грузит модели
ps -eo pid,ppid,etimes,pcpu,args --sort=-pcpu | grep -iE 'selfloop|swarm|canon|llama|vllm' | grep -v grep | cut -c1-190 | head -30
echo "-- соединения к портам моделей по клиентам"
ss -tnp state established 2>/dev/null | grep -E '127\.0\.0\.1:(6020|5930|8104|8122|8190) ' | grep -oE 'users:\(\("[^"]+",pid=[0-9]+' | sort | uniq -c | sort -rn | head
command -v supervisorctl >/dev/null && supervisorctl status 2>/dev/null | grep -i RUNNING | cut -c1-90
