echo "K1: tp2"; export RUNNER_TRACKING_ID=""
# Создатель 29.11 02:28 МСК: «сейчас запускай» — обучение характера. Снимаю паузу, запускаю круг (данные: inj2 + pers1 + основной + replay).
N=/workspace/nox; D=$N/ops/dpo; ST=$N/state/p3; A=$N/agent/autotrain
rm -f $N/state/train_window.off $ST/dpo_pause_owner $ST/dpo_vram_abort
for f in $ST/dpo_pending.hold_owner $ST/dpo_pending.hold_q27b; do [ -f $f ] && mv $f $ST/dpo_pending; done; touch $ST/dpo_pending
echo "pending=1 lockfree=$(flock -n $D/char_cycle2.lock true && echo 1 || echo 0)"
cd $D && setsid nohup bash $D/char_cycle.sh >> $A/char_cycle.log 2>&1 < /dev/null &
for i in $(seq 1 16); do sleep 30; pgrep -f 'train_dpo.py' >/dev/null && break; done
grep -h 'mix rows' $D/run7.log 2>/dev/null | tail -1
UM=$(nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader,nounits); echo "vram $UM 8104=$(curl -s -o /dev/null -m 5 -w %{http_code} http://127.0.0.1:8104/health) trainer=$(pgrep -fc train_dpo.py) ncmoe=$(pgrep -af llama-server | grep -- '--port 8104' | grep -oE -- '--n-cpu-moe [0-9]+')"
tail -3 $A/char_cycle.log | cut -c1-140 | tr -cd '[:print:]\n'; echo END
