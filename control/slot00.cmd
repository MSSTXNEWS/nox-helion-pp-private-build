# Bounded read-only K1 queue preflight. Existing private receipt route; no restart.
cd /workspace/nox || exit 1
[ "$(date -u +%s)" -le 1796391000 ] || { echo "HOLD: request expired"; exit 0; }
[ "$(git -C control_repo hash-object deploy/nox_control_receipt.py)" = "00c64fe642c2d0316d5417e5000fbfb6ec29e27a" ] || { echo "HOLD: receipt source changed"; exit 0; }
NOX_ROOT=/workspace/nox python3 -I control_repo/deploy/nox_control_receipt.py --nonce canon300-k1-recheck-20261204t1254z --publish
