#!/bin/bash
N=/workspace/nox; B=$N/build_k1x; D=$N/state/k1x_build; export LD_LIBRARY_PATH=
echo "before $(df -BG $N | tail -1 | awk '{print $4}')"
IK=$(cat $D/ik_llama.cpp.commit | cut -c1-14 | tr ' ' _); 
for t in ik_llama.cpp:ik:llama-server sd.cpp:sd:sd-server; do
  src=${t%%:*}; rest=${t#*:}; tag=${rest%%:*}; exe=${rest#*:}
  O=$N/bin_l/${tag}_k1l; mkdir -p $O; cp -a $B/$src/build_l/bin/. $O/
  echo "== $tag: $(ls $O | wc -l) files, $(du -sm $O | cut -f1) MB"
  sha256sum $O/$exe | cut -c1-64
  if [ "$tag" = ik ]; then (cd $O && timeout 20 ./$exe --version 2>&1 | head -3); (cd $O && timeout 20 ldd ./$exe | grep -c "not found"); else (cd $O && timeout 20 ./$exe --help 2>&1 | head -2; timeout 20 ldd ./$exe | grep -c "not found"); fi
done
# удалить только свои build_l (промежуточные объекты) после проверки копий
for t in ik_llama.cpp:ik sd.cpp:sd; do src=${t%%:*}; tag=${t#*:}
  if [ -x $N/bin_l/${tag}_k1l/$( [ $tag = ik ] && echo llama-server || echo sd-server ) ]; then rm -rf $B/$src/build_l && echo "removed $B/$src/build_l"; fi
done
rm -rf $N/state/k1l/venv_cmake/lib/python3.10/site-packages/__pycache__ 2>/dev/null
echo "after $(df -BG $N | tail -1 | awk '{print $4}')"; du -sm $N/bin_l $B/ik_llama.cpp $B/sd.cpp | cat
