echo "K1: t1_probe10"
F=/tmp/unsloth_compiled_cache/UnslothDPOTrainer.py
for fn in "def _compute_ref_log_probs" "def compute_loss" "def _compute_loss"; do a=$(grep -n "$fn" $F | head -1 | cut -d: -f1); echo "=== $fn @$a"; [ -n "$a" ] && sed -n "$a,$((a+${N:-0}+48))p" $F | cut -c1-170; done
a=$(grep -n "class _UnslothDPOTrainer" $F | cut -d: -f1); echo "=== cls@$a"; grep -n -E "max_rows_per_chunk|UNSLOTH_.*CHUNK|chunks *=|use_logits|get_train_dataloader|_get_train_sampler|group_by_length|train_sampling" $F | sed -n 1,30p | cut -c1-150
echo END
