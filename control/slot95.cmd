set -eu
file=/workspace/nox/control_repo/publish/04-cascade/channel.json
test -f "$file" && test ! -L "$file"
test "$(cat "$file")" = '{"schema":"nox.publish-lane.v1","channel":"04-cascade","batch":"nox-lanes-v1-20261204","mode":"staging","receipt_slot":95}'
printf 'PUBLISH_LANE_OK=%s BATCH=%s\n' '04-cascade' 'nox-lanes-v1-20261204'
