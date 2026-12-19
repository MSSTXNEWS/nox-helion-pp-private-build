for c in node nodejs bun deno npx esbuild; do echo "$c: $(command -v $c)"; done
ls /usr/local/bin /opt 2>/dev/null | head -30; ls ~/.nvm/versions/node 2>/dev/null; ls /workspace/nox/state 2>/dev/null | head -30
python3 -c "import tinycss2" 2>&1|tail -1; pip list 2>/dev/null | grep -i -E "css|esprima|js" | head
