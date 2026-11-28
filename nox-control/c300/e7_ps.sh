echo "K1: e7_ps"; N=/workspace/nox; date -u +%H:%M; ps -eo pid,etimes,args | grep -E "weekly_exam|persona_exam|stop_test" | grep -v grep | cut -c1-120
ls -la --time-style=+%H:%M $N/state/core/exam_run.out $N/state/core/weekly_exam.json | cut -c20-120; head -c 300 $N/state/core/exam_run.out; echo END
