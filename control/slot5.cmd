echo "== slot5 пересборка llama.cpp (sm_75) =="; R=/workspace/nox; NOX_ROOT=$R bash $R/control_repo/deploy/rebuild_llamacpp.sh 2>&1 | tail -n 5
echo "-- llamacpp_build.log (версия/флаги) --"; grep -E "версия|флаг|HOLD|FAIL|ИНСТРУКЦИЯ|установлен" $R/state/llamacpp_build.log 2>/dev/null || echo "лога нет"
echo "== slot5 САМОРАБОТА: статус =="; R=/workspace/nox; NOX_ROOT=$R python3 $R/razum/selfwork.py status
echo "-- GPU --"; nvidia-smi --query-gpu=index,name,utilization.gpu,memory.used,memory.total --format=csv,noheader 2>&1 | head -8
echo "-- staging готово к ревью --"; ls -1t $R/state/selfwork/out 2>/dev/null | head -10
echo "-- tail лога --"; tail -n 25 $R/state/selfwork/selfwork.log 2>/dev/null || echo "лога нет: служба не стартовала (slot4)"
