set -eu
file=/workspace/nox/control_repo/publish/09-ops/channel.json
test -f "$file" && test ! -L "$file"
test "$(cat "$file")" = '{"schema":"nox.publish-lane.v1","channel":"09-ops","batch":"nox-lanes-v1-20261204","mode":"staging","receipt_slot":100}'
printf 'PUBLISH_LANE_OK=%s BATCH=%s\n' '09-ops' 'nox-lanes-v1-20261204'
