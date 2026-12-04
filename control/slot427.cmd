set -eu
umask 077
r=/workspace/nox
src=$r/control_repo/publish/09-ops/nox-fast90
t=$(mktemp -d)
trap 'rm -rf -- "$t"' EXIT
cd "$t"
for f in inventory/capacity_inventory.py queue_summary/queue_counts.py; do
  test -f "$src/$f" && test ! -L "$src/$f" || exit 78
  cp -- "$src/$f" .
done
sha256sum --strict --check --quiet <<'NOX_MEASURE_427'
2180b8befa409d45946706f4b5ca8665c19a93b57efd9864ffab19d23984638b  capacity_inventory.py
6a35b7f6065525e83187ef0822b3de838c31b2daf69d1f7987f52888963bbe6a  queue_counts.py
NOX_MEASURE_427
capacity=0
queue=0
timeout 15s env -i HOME="$t" PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 python3 -IB capacity_inventory.py --volume "$r" || capacity=$?
timeout 15s env -i HOME="$t" PATH=/usr/local/bin:/usr/bin:/bin LANG=C.UTF-8 python3 -IB queue_counts.py --root "$r" || queue=$?
printf 'VERIFY NOX_INVENTORY capacity_rc=%s queue_rc=%s sustained_maximum=NOT_RUN\n' "$capacity" "$queue"
test "$capacity" = 0 && test "$queue" = 0
