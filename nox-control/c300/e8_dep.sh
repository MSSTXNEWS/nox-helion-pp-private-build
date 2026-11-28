echo "K1: e8_dep"; export RUNNER_TRACKING_ID=""; N=/workspace/nox
R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles/pub; W=$(mktemp -d)
curl -fsSL "$R/weekly_exam.py?cb=$(date +%s)" -o $W/w.py && python3 -m py_compile $W/w.py || { echo DL_FAIL; echo END; exit 0; }
grep -q gpu_circle_busy $W/w.py || { echo NOPATCH; echo END; exit 0; }
cp -a $N/mods/weekly_exam.py $N/mods/weekly_exam.py.bak_e8; cp $W/w.py $N/mods/weekly_exam.py; echo "md5=$(md5sum < $N/mods/weekly_exam.py | cut -c1-8)"
NOX_ROOT=$N python3 -I -c "import sys;sys.path.insert(0,'$N/mods');import weekly_exam as w;print('busy',w.gpu_circle_busy(),'vram_free',w.vram_free_gb())"
supervisorctl restart nox_weekly_exam 2>&1 | tail -1; sleep 3; supervisorctl status nox_weekly_exam | cut -c1-80
echo END
