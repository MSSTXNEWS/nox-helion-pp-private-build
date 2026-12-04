set -eu
file=/workspace/nox/control_repo/publish/06-design/channel.json
test -f "$file" && test ! -L "$file"
test "$(cat "$file")" = '{"schema":"nox.publish-lane.v1","channel":"06-design","batch":"nox-lanes-v1-20261204","mode":"staging","receipt_slot":97}'
printf 'PUBLISH_LANE_OK=%s BATCH=%s\n' '06-design' 'nox-lanes-v1-20261204'
