echo "K1: t1_probe9"
F=$(ls -t /workspace/nox/ops/dpo/unsloth_compiled_cache/UnslothDPOTrainer.py /workspace/nox/ops/dpo/*/UnslothDPOTrainer.py /tmp/unsloth_compiled_cache/UnslothDPOTrainer.py /workspace/nox/unsloth_compiled_cache/UnslothDPOTrainer.py 2>/dev/null | head -1)
[ -z "$F" ] && F=$(find /workspace/nox /tmp /root -name UnslothDPOTrainer.py -not -path "*/site-packages/*" 2>/dev/null | head -1)
echo "file=$F size=$(wc -c < $F) lines=$(wc -l < $F)"
grep -n -E "def (_precompute_ref_logps|compute_ref_log_probs|_compute_ref_log_probs|compute_loss|_compute_loss|get_train_dataloader|_prepare_dataset|concatenated_forward|__init__|training_step)|selective_log_softmax|unsloth_efficient|chunk|logits_to_keep|autocast" $F | cut -c1-150 | head -60
a=$(grep -n "def _precompute_ref_logps" $F | head -1 | cut -d: -f1); [ -n "$a" ] && sed -n "$((a)),$((a+75))p" $F | cut -c1-170
echo END
