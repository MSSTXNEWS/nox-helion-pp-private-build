#!/bin/bash
N=/workspace/nox; S=$N/state/k1l; D=$N/state/k1x_build
df -BG $N | tail -1 | awk '{print "free",$4}'
echo "== smoke"; cat $S/smoke.tsv; ls $S/smoke_done 2>&1
echo "== kuma"; cat $S/kuma.log | cut -c1-160 | tail -12; tail -3 $S/kuma_run.log | cut -c1-160
echo "== build"; cat $D/ik_l.status $D/sd_l.status 2>/dev/null; tail -1 $D/ik_l.log | cut -c1-120; tail -2 $D/sd_l.log 2>/dev/null | cut -c1-160
ls $N/build_k1x/ik_llama.cpp/build_l/bin 2>/dev/null | head -4
