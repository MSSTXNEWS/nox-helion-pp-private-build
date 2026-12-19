#!/bin/bash
# ik_llama.cpp: CMake 3.22 не умеет CUDA20 -> cmake из pip в отдельном venv; sd.cpp: submodule + CUTLASS off
N=/workspace/nox; B=$N/build_k1x; D=$N/state/k1x_build; V=$N/state/k1l/venv_cmake; mkdir -p $N/state/k1l
[ -x $V/bin/cmake ] || { python3 -m venv $V && $V/bin/pip -q install cmake ninja > $N/state/k1l/pipcmake.log 2>&1; }
$V/bin/cmake --version | head -1
export PATH=$V/bin:/usr/local/cuda/bin:$PATH
nohup nice -n 19 ionice -c3 bash -c '
B='$B'; D='$D'
cd $B/ik_llama.cpp && rm -rf build_l && cmake -B build_l -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CUDA_ARCHITECTURES=75 -DGGML_CUDA=ON -DGGML_NATIVE=OFF -DLLAMA_CURL=OFF -DGGML_CUDA_FA_ALL_QUANTS=OFF > $D/ik_l.log 2>&1 && nice -n 19 cmake --build build_l -j12 --target llama-server llama-cli >> $D/ik_l.log 2>&1; echo "rc=$?" > $D/ik_l.status
cd $B/sd.cpp && git submodule update --init --recursive >> $D/sd_l.log 2>&1; rm -rf build_l; cmake -B build_l -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CUDA_ARCHITECTURES=75 -DSD_CUDA=ON -DSD_CUDA_CUTLASS_PATH="" >> $D/sd_l.log 2>&1 && nice -n 19 cmake --build build_l -j12 >> $D/sd_l.log 2>&1; echo "rc=$?" > $D/sd_l.status
' > $N/state/k1l/build.log 2>&1 &
echo started
