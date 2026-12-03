echo "== slot4 САМОРАБОТА NOX: установка+старт =="; R=/workspace/nox; D=$(ls -d $R/repo/deploy/razum /workspace/*/deploy/razum 2>/dev/null | head -1); echo "src=$D"; [ -z "$D" ] && { git -C "$(pwd)" rev-parse --show-toplevel >/dev/null 2>&1 && D="$(git rev-parse --show-toplevel)/deploy/razum"; }
bash "$D/selfwork_install.sh"; sleep 2
echo "-- topology (код-модели) --"; NOX_ROOT=$R python3 $R/razum/brain_boot.py 2>&1 | tail -2; NOX_ROOT=$R python3 $R/razum/selfwork.py models | head -30
echo "-- первый прогон по zadachi_open (фон, лог state/selfwork/selfwork.log) --"; (NOX_ROOT=$R nohup python3 $R/razum/selfwork.py once > $R/logs/selfwork_once.out 2>&1 &); sleep 5
NOX_ROOT=$R python3 $R/razum/selfwork.py status; tail -n 8 $R/state/selfwork/selfwork.log 2>/dev/null
