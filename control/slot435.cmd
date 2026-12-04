# slot435: убрать gpt-oss-120b из NOX_LOAD_SKIP в state/nox_compute.env (бэкап + проверка). Файлы весов не трогаем.
f=/workspace/nox/state/nox_compute.env
[ -f "$f" ] || { echo "нет $f"; exit 0; }
cp -p "$f" "$f.bak-pre120b-$(date +%Y%m%dT%H%M%S)"
sed -i -E '/NOX_LOAD_SKIP/{s/gpt-oss-120b,//g;s/,gpt-oss-120b//g;s/:-gpt-oss-120b\}/:-}/g}' "$f"
bash -n "$f" && echo "syntax ok"
echo "осталось упоминаний: $(grep -c 'gpt-oss-120b' "$f")"
grep -n NOX_LOAD_SKIP "$f" | cut -c1-200
