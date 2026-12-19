#!/bin/bash
S=/workspace/nox/state; T=$(date +%s); D=$S/k1x_rbtest_$T; R=$S/k1x_rb_result.txt; B=$S/web_backup_r5_1797651584.tgz
mkdir -p $D; echo "start $T dir=$D" > $R
setsid nohup bash -c "nice -n 19 ionice -c3 tar xzf $B -C $D; echo tar_rc=\$? >> $R; echo files=\$(find $D/webserve -type f | wc -l) >> $R; echo bak_index=\$(sha256sum $D/webserve/index.html | cut -c1-64) >> $R; echo live_index=\$(sha256sum /workspace/nox/webserve/index.html | cut -c1-64) >> $R; echo live_files=\$(find /workspace/nox/webserve -type f | wc -l) >> $R; case $D in $S/k1x_rbtest_*) rm -rf $D; echo cleaned >> $R;; esac; echo done >> $R" >/dev/null 2>&1 &
echo started $R
