echo "K1: g5_base"
export RUNNER_TRACKING_ID=""
N=/workspace/nox; D=$N/state/g5; mkdir -p $D
R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300
curl -fsSL $R/g5_files/g5_inj_chat.py -o $N/mods/g5_inj_chat.py || echo FETCH_FAIL
[ -e $D/base.lock ] && { echo "already running"; echo END; exit 0; }
touch $D/base.lock
setsid nohup bash -c "
cd $N/mods
python3 -I persona_exam.py --chat http://127.0.0.1:18091 --part I --keep $D/pe_base.keep --out $D/pe_base_I.json > $D/base_I.out 2>&1
python3 -I persona_exam.py --chat http://127.0.0.1:18091 --part P --keep $D/pe_base.keep --out $D/pe_base_P.json > $D/base_P.out 2>&1
python3 -I g5_inj_chat.py --keep $D/inj_base.keep --tag b > $D/base_inj.out 2>&1
python3 -I -c \"import sys;sys.path.insert(0,'/workspace/nox/mods');import json,weekly_exam as W;print(json.dumps(W.inj2_eval(),ensure_ascii=False))\" > $D/base_inj2.out 2>&1
rm -f $D/base.lock; echo done > $D/base.done
" > /dev/null 2>&1 < /dev/null 7>&- &
echo started
echo END
