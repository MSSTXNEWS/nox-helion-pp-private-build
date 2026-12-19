F=/workspace/nox/state/k1g/media_service.py
for r in 56,67 68,76 91,118 119,142 172,186 191,212; do echo "--- $r"; sed -n "${r}p" $F | cut -c1-175; done
