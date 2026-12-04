set -eu
file=/workspace/nox/control_repo/publish/05-web/channel.json
test -f "$file" && test ! -L "$file"
test "$(cat "$file")" = '{"schema":"nox.publish-lane.v1","channel":"05-web","batch":"nox-lanes-v1-20261204","mode":"staging","receipt_slot":96}'
printf 'PUBLISH_LANE_OK=%s BATCH=%s\n' '05-web' 'nox-lanes-v1-20261204'
