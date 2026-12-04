set -eu
file=/workspace/nox/control_repo/publish/03-memory/channel.json
test -f "$file" && test ! -L "$file"
test "$(cat "$file")" = '{"schema":"nox.publish-lane.v1","channel":"03-memory","batch":"nox-lanes-v1-20261204","mode":"staging","receipt_slot":94}'
printf 'PUBLISH_LANE_OK=%s BATCH=%s\n' '03-memory' 'nox-lanes-v1-20261204'
