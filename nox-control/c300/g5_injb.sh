echo "K1: g5_injb"
export RUNNER_TRACKING_ID=""
N=/workspace/nox; D=$N/state/g5; mkdir -p $D
R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300
curl -fsSL $R/g5_files/g5_inj_chat.py -o $N/mods/g5_inj_chat.py || echo FETCH_FAIL
[ -e $D/injb.lock ] && { echo "already running"; echo END; exit 0; }
touch $D/injb.lock
setsid nohup bash -c "cd $N/mods; python3 -I g5_inj_chat.py --keep $D/inj_base.keep --tag b --step 6 > $D/injb.out 2>&1; rm -f $D/injb.lock" > /dev/null 2>&1 < /dev/null 7>&- &
echo started; echo END
