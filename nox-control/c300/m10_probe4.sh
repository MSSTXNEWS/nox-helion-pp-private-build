echo "K1: m10_probe4"
N=/workspace/nox
F=$N/svc/living/living_svc.py
diff <(curl -fsSL https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/main/nox-control/c300/n_src/living_svc.py) $F | cut -c1-420 | head -60
grep -n "def day_stats" -A12 $F | cut -c1-300
grep -n "evening" $F | cut -c1-400
supervisorctl status 2>/dev/null | grep -i -E "living|mem|canon"
ls $N/svc/living; curl -s -m3 127.0.0.1:18215/health
echo END
