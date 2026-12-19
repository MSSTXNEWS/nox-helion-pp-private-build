for p in /usr/local/bin /opt /root/.nvm /usr/local/lib/node_modules /workspace/nox/venv; do ls $p 2>/dev/null | head -5 | sed "s,^,$p: ,"; done
command -v nodejs deno bun; for d in /opt /root /usr/local /workspace; do timeout 20 find $d -maxdepth 4 \( -name node -o -name nodejs \) -type f 2>/dev/null | head -3; done
python3 -c "import sys;print(sys.version)"; pip list 2>/dev/null | grep -i -E "nodejs|tinycss|esprima|js2py" | head
timeout 15 curl -sI https://nodejs.org/dist/v20.18.0/node-v20.18.0-linux-x64.tar.xz | head -1
