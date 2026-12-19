#!/bin/bash
# отдельные каталоги, боевой бинарь не трогаем
N=/workspace/nox; B=$N/build_k1x; D=$N/state/k1x_build; mkdir -p $B $D
export PATH=/usr/local/cuda/bin:$PATH
nohup nice -n 19 ionice -c3 bash -c '
B='$B'; D='$D'
build(){ name=$1; url=$2; extra="$3"; tg="$4"
  cd $B; [ -d $name ] || git clone --depth 1 $url $name >> $D/$name.log 2>&1
  cd $name; echo "commit $(git rev-parse --short HEAD) $(git log -1 --format=%cd)" > $D/$name.commit
  cmake -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CUDA_ARCHITECTURES=75 -DGGML_CUDA=ON -DGGML_NATIVE=OFF $extra >> $D/$name.log 2>&1 || { echo "cmake_fail" > $D/$name.status; return; }
  nice -n 19 cmake --build build -j20 $tg >> $D/$name.log 2>&1; echo "rc=$?" > $D/$name.status; }
build llama.cpp https://github.com/ggml-org/llama.cpp "-DLLAMA_CURL=OFF -DGGML_CUDA_FA_ALL_QUANTS=OFF" "--target llama-server llama-cli"
build ik_llama.cpp https://github.com/ikawrakow/ik_llama.cpp "-DLLAMA_CURL=OFF -DGGML_CUDA_FA_ALL_QUANTS=OFF" "--target llama-server llama-cli"
build sd.cpp https://github.com/leejet/stable-diffusion.cpp "-DSD_CUDA=ON" ""
echo all_done > $D/done
' > $D/run.log 2>&1 &
echo started
