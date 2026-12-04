set -eu
umask 077
r=/workspace/nox/control_reports
test -d "$r" && test ! -L "$r" || exit 78
test "$(date -u +%s)" -lt 1796429940 || exit 75
file=$r/NOX-PC-TEST-438.txt
if [ -e "$file" ] || [ -L "$file" ]; then
  test -f "$file" && test ! -L "$file" || exit 78
else
  t=$(mktemp "$r/.pc-test-438.XXXXXXXX")
  trap 'rm -f -- "$t"' EXIT
  printf 'source=NOX-K1\nslot=438\nsaved_utc=%s\n' "$(date -u +%FT%TZ)" > "$t"
  ln -- "$t" "$file"
fi
printf '%s\n' 'NOX PC STORE: source file created; Windows receipt not yet verified'
cat "$file"
sha256sum -- "$file"
