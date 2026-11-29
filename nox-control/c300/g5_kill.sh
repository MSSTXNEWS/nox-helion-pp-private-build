echo "K1: g5_kill"
pkill -f "persona_exam.py --chat" ; pkill -f g5_inj_chat.py; pkill -f "g5/base" ; sleep 1
rm -f /workspace/nox/state/g5/base.lock /workspace/nox/state/g5/injb.lock
pgrep -af "persona_exam|g5_inj" | wc -l
curl -s -m 5 http://127.0.0.1:8104/slots | python3 -c "import sys,json;d=json.load(sys.stdin);print([ (s.get('id'),s.get('is_processing')) for s in d])" 2>&1 | head -3
nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader
pgrep -af "char_cycle|train_dpo|rel_gates" | wc -l
echo END
