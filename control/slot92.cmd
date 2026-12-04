set -eu
file=/workspace/nox/control_repo/publish/01-backend/channel.json
test -f "$file" && test ! -L "$file"
test "$(cat "$file")" = '{"schema":"nox.publish-lane.v1","channel":"01-backend","batch":"nox-lanes-v1-20261204","mode":"staging","receipt_slot":92}'
printf 'PUBLISH_LANE_OK=%s BATCH=%s\n' '01-backend' 'nox-lanes-v1-20261204'
