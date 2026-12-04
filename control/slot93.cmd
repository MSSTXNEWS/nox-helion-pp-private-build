set -eu
file=/workspace/nox/control_repo/publish/02-models/channel.json
test -f "$file" && test ! -L "$file"
test "$(cat "$file")" = '{"schema":"nox.publish-lane.v1","channel":"02-models","batch":"nox-lanes-v1-20261204","mode":"staging","receipt_slot":93}'
printf 'PUBLISH_LANE_OK=%s BATCH=%s\n' '02-models' 'nox-lanes-v1-20261204'
