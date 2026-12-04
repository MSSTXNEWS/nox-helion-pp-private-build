set -eu
cd /workspace/nox/control_repo
path=deploy/nox_receipt_router.py
printf '%s  %s\n' 409840fff4944f7099ccb29b59caea7c83e7cea2edd33ecccd6b6f13e65c1428 "$path" | sha256sum --strict --check --quiet
python3 -I "$path" --self-test
python3 -I "$path" --install
