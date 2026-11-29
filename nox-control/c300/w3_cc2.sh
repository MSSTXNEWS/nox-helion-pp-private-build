echo "K1: w3_cc2"
# Создатель 29.11 ~03:50 МСК: «Да, новый набор» — следующий круг обучения на dpo_mix_v2 (+пары по 9 пунктам души). Текущий круг не трогаем: замена файла атомарная (новый inode).
D=/workspace/nox/ops/dpo; C=$D/char_cycle.sh; cb=$(date +%s)
grep -q "dpo_mix_v2" $C && { echo "already=1"; echo END; exit 0; }
cp -a $C $C.bak_w3cc_$cb
awk '{print} /mix_data.py/ && /DATA=/ && !d {print "[ -s $D/dpo_mix_v2.jsonl ] && [ ! -f /workspace/nox/state/p3/mix_v2.off ] && DATA=$D/dpo_mix_v2.jsonl  # w3 29.11 Создатель"; d=1}' $C > $C.new
bash -n $C.new && grep -q dpo_mix_v2 $C.new && chmod --reference=$C $C.new && mv -f $C.new $C && echo "switched=1 backup=bak_w3cc_$cb" || { rm -f $C.new; echo "switched=0"; }
echo "mix_v2_rows=$(wc -l < $D/dpo_mix_v2.jsonl 2>/dev/null) pairs_files=$(ls $D/wave3_pairs/*.jsonl 2>/dev/null | wc -l)"
echo "trainer=$(pgrep -f train_dpo.py | wc -l) h8104=$(curl -s -o /dev/null -w %{http_code} http://127.0.0.1:8104/health)"
echo END
