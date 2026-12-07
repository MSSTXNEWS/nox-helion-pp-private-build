# NOX PASSPORT V12.7 · only source->typed binary index and read-back.
# Polled by existing nox_control_poll, no second dispatcher, no GPU/model mutations.
set -eu
umask 077
R=/workspace/nox
D="$R/control_repo/deploy"
test -d "$R/control_repo/.git" || { echo "HOLD: K1 control repo missing"; exit 2; }
test -d "$R/state" || { echo "HOLD: owner state missing"; exit 2; }
test -f "$D/nox_supercode_v12_contract.json" || { echo "HOLD: ID registry missing"; exit 2; }
test -f "$D/nox_passport_runtime_v12_7.py" || { echo "HOLD: passport module missing"; exit 2; }
mkdir -p "$R/control_reports"
echo "NOX PASSPORT -- source validation"
timeout 180 python3 -I "$D/nox_passport_runtime_v12_7.py" --verify --deploy "$D" > "$R/control_reports/NOX_PASSPORT_VALIDATE_V12_7.json"
cat "$R/control_reports/NOX_PASSPORT_VALIDATE_V12_7.json"
echo "NOX PASSPORT -- compile and readback in derived state (NOT S03)"
timeout 180 python3 -I "$D/nox_passport_runtime_v12_7.py" --install --deploy "$D" --root "$R"
echo "NOX PASSPORT -- machine lookup of model, organ, micro role"
timeout 180 python3 -I "$D/nox_passport_runtime_v12_7.py" --lookup ORG-BLOOD --deploy "$D" | head -c 1100
echo
timeout 180 python3 -I "$D/nox_passport_runtime_v12_7.py" --lookup MIC-020 --deploy "$D" | head -c 1100
echo
echo "NOX_PASSPORT_DELIVERY: CODE_COMPILED_AND_READBACK; NO_NATIVE_INFERENCE_CLAIM"
