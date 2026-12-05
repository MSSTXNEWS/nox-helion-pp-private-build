set -eu
umask 077
r=/workspace/nox
test -d "$r/control_reports" && test ! -L "$r/control_reports" || exit 78
rep=$r/control_reports/slot469-guarded.txt
t=$(mktemp "$r/control_reports/.cold-469.XXXXXXXX")
trap 'rm -f -- "$t"' EXIT
helper=$r/ops/nox_storage_ops.py
receipt=$r/control_reports/NOX-PC-VAULT-RECEIPT.json
result=0
{
  date -u +%FT%TZ
  df -B1 --output=size,used,avail,pcent /workspace/nox | tail -1
  if [ ! -s "$receipt" ] || [ -L "$receipt" ]; then
    echo "HOLD: no verified Windows copy, originals preserved"
    result=75
  elif [ ! -f "$helper" ] || [ -L "$helper" ] || ! printf '%s  %s\n' a027e7a8aa9f671f09cf73836585b88a6c84f532607c4680f69ecb11a0bef2f3 "$helper" | sha256sum --strict -c --quiet; then
    echo "HOLD: guarded cleanup helper not verified, originals preserved"
    result=75
  else
    echo "Verified-only cleanup is handled by the existing NOX PC vault job; no duplicate removal run."
  fi
} >"$t"
mv -fT -- "$t" "$rep"
cat "$rep"
exit "$result"
