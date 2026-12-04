set -eu
file=/workspace/nox/control_repo/publish/10-docs/channel.json
test -f "$file" && test ! -L "$file"
test "$(cat "$file")" = '{"schema":"nox.publish-lane.v1","channel":"10-docs","batch":"nox-lanes-v1-20261204","mode":"staging","receipt_slot":101}'
n=92
for lane in 01-backend 02-models 03-memory 04-cascade 05-web 06-design 07-data 08-tests 09-ops; do
  report="/workspace/nox/control_reports/slot${n}.txt"
  head -n 1 "$report" | grep -Eq '^# slot[0-9]+[.]cmd +[^ ]+ [^ ]+ +rc=0 '
  grep -Fqx "PUBLISH_LANE_OK=$lane BATCH=nox-lanes-v1-20261204" "$report"
  n=$((n+1))
done
printf '%s\n' 'PUBLISH_LANES_VERIFIED=10'
printf 'PUBLISH_LANE_OK=%s BATCH=%s\n' '10-docs' 'nox-lanes-v1-20261204'
