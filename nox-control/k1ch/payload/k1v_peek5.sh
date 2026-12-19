N=/workspace/nox
f=$(find $N/web/pkg -maxdepth 3 -name 'stt_ingress_v1.py' | head -1); echo $f; grep -n "8093\|def \|STT\|backend" $f | cut -c1-160 | head -20
echo == ports; for p in 8200 8290 8121 18992 8095 8096; do echo -n "$p:"; curl -s -m 2 -o /dev/null -w '%{http_code} ' http://127.0.0.1:$p/health; done
echo; supervisorctl status 2>&1 | grep -i -E 'tsearch|vl|decision|search|rag|embed|stt|tts' | head
find $N -maxdepth 3 \( -iname '*tsearch*' -o -iname '*tdecision*' -o -iname '*qwen3vl*' -o -iname '*qwen3-vl*' \) 2>/dev/null | head
ls $N/models | tr '\n' ' ' | head -c 1500
echo; ls $N/models/mx $N/models/embed $N/models/rag 2>&1 | head -20
