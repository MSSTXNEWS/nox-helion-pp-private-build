#!/usr/bin/env bash
# Probe the exact holder and one advisor serially. brain_boot refreshes the existing service's map.
set -eu
root="${NOX_ROOT:-/workspace/nox}"
here="$(cd -- "$(dirname -- "$0")" && pwd)"
py="${NOX_PYTHON:-$root/venv/bin/python}"
[ -x "$py" ] || py=python3
"$py" "$here/razum/holder_probe.py"
"$py" "$here/razum/brain_boot.py"
echo 'WARM_DONE: обе адресные пробы прошли, топология обновлена.'
