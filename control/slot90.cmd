set -eu
now=$(date -u +%s)
if [ "$now" -ge 1796416200 ]; then printf '%s\n' 'NOX_BRIDGE_CHECK_EXPIRED'; exit 0; fi
printf 'NOX_BRIDGE_CHECK_20261204T2019Z server_utc='
date -u +%Y-%m-%dT%H:%M:%SZ
