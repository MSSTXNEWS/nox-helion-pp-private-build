#!/bin/bash
# live_loop: разведка 8, библиотека vendor, только чтение
V=/workspace/nox/staging/vendor; ls $V; du -sh $V
for d in $V/*/; do n=$(basename $d); L=$(ls $d | grep -iE "^(license|copying)" | head -3 | tr '\n' ' '); echo "$n | lic=[$L] $(head -c 160 $d$(echo $L | cut -d' ' -f1) 2>/dev/null | tr -s ' \n' ' ') | SKILL=$(find $d -name SKILL.md | wc -l) hooks=$(find $d -name hooks.json | wc -l) mcp=$(find $d -name '.mcp.json' | wc -l)"; done
echo "== skill licenses"; find $V -name SKILL.md -printf '%h\n' | while read h; do ls "$h" | grep -iqE "^license" && echo x; done | wc -l
find $V -name SKILL.md | head -5; S=$(find $V -name SKILL.md | head -1); head -12 "$S"
find $V -path '*skills*' -iname 'LICENSE*' | head -3 | while read f; do echo "== $f"; head -c 300 "$f" | tr -s ' \n' ' '; echo; done
echo "== py"; /workspace/nox/venv/bin/python -V; python3 -V; /workspace/nox/venv/bin/python -I -c 'import importlib.util as u;print({m:bool(u.find_spec(m)) for m in ["httpx","pydantic","anyio","distro","jiter","sniffio","typing_extensions","docstring_parser","anthropic","mcp"]})'
ls -d $V/anthropic-sdk-python/src/anthropic 2>/dev/null
grep -A14 "^dependencies" $V/anthropic-sdk-python/pyproject.toml
