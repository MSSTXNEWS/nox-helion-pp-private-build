echo "K1: e7_only13"; export RUNNER_TRACKING_ID=""; N=/workspace/nox
R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles/pub; W=$(mktemp -d)
curl -fsSL "$R/weekly_exam.py?cb=$(date +%s)" -o $W/w.py && python3 -m py_compile $W/w.py || { echo DL_FAIL; echo END; exit 0; }
cp $W/w.py $N/mods/weekly_exam.py; supervisorctl restart nox_weekly_exam 2>&1 | tail -1
(setsid nohup env NOX_ROOT=$N python3 -I -c "
import sys,json; sys.path.insert(0,'$N/mods'); import weekly_exam as w
v,f,why=w.p13(True); print('P13',json.dumps(v,ensure_ascii=False)[:1500],f,why)" > $N/state/core/e7_p13.out 2>&1 &)
echo started; echo END
