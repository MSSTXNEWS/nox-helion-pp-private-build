set -eu
file=/workspace/nox/control_repo/publish/08-tests/channel.json
test -f "$file" && test ! -L "$file"
test "$(cat "$file")" = '{"schema":"nox.publish-lane.v1","channel":"08-tests","batch":"nox-lanes-v1-20261204","mode":"staging","receipt_slot":99}'
printf 'PUBLISH_LANE_OK=%s BATCH=%s\n' '08-tests' 'nox-lanes-v1-20261204'
