# Bounded read-only native probe; no service restart or model load.
cd /workspace/nox || exit 1
python3 control_repo/deploy/nox_control_receipt.py --nonce canon300-preflight-20261204 --publish
