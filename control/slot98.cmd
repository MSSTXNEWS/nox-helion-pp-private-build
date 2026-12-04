set -eu
file=/workspace/nox/control_repo/publish/07-data/channel.json
test -f "$file" && test ! -L "$file"
test "$(cat "$file")" = '{"schema":"nox.publish-lane.v1","channel":"07-data","batch":"nox-lanes-v1-20261204","mode":"staging","receipt_slot":98}'
printf 'PUBLISH_LANE_OK=%s BATCH=%s\n' '07-data' 'nox-lanes-v1-20261204'
