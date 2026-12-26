N=/workspace/nox
find $N/models -type f -size +300M -printf '%s %P\n' | awk '{printf "%dM %s\n",$1/1048576,$2}' | sort -k2
for b in $N/bin/llama-server $N/src/llama.cpp/build/bin/llama-server; do [ -x $b ] && { echo $b; LD_LIBRARY_PATH=$(dirname $b) $b --version 2>&1 | grep -i version | head -2; }; done
git -C $N/src/llama.cpp log -1 --format='%cd %h' 2>/dev/null
echo ---; supervisorctl status | awk '$2!="RUNNING"{print $1,$2}'
