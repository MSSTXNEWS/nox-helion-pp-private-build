cd /workspace/nox/state/k1x_build; for n in sd.cpp ik_llama.cpp; do echo "== $n"; grep -i -E 'error|fatal|could not|not found|missing' $n.log | tail -6 | cut -c1-220; done
ls /workspace/nox/build_k1x/llama.cpp/build/bin | grep -E '^llama-(cli|server|bench)$' | tr '\n' ' '
which cmake nvcc; nvcc --version | tail -1
