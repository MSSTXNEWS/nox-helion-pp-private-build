set -e
R=""; for c in /workspace/nox/state/lanes_repo /workspace/nox/state/k1integ_src; do git -C $c remote -v >/dev/null 2>&1 && git -C $c fetch -q origin claude/k1-inbox 2>/dev/null && git -C $c cat-file -e origin/claude/k1-inbox:nox-control/k1ch/webfinal2/wf2.part.09 2>/dev/null && R=$c && break; done
echo REPO=$R
D=/workspace/nox/state/wf2; rm -rf $D; mkdir -p $D
for i in 00 01 02 03 04 05 06 07 08 09; do git -C $R show origin/claude/k1-inbox:nox-control/k1ch/webfinal2/wf2.part.$i >> $D/wf2.tgz; done
echo SHA=$(sha256sum $D/wf2.tgz|cut -c1-64)
test "$(sha256sum $D/wf2.tgz|cut -c1-64)" = 3d76ca2a1cc0e4e9d9ba0a771e264113ae5acfdcba08558f0ab087ae4c935b44
B=/workspace/nox/backups/web_pre_int2_20261220; mkdir -p $B
tar czf $B/web_pre.tgz -C /workspace/nox/webserve . && sha256sum $B/web_pre.tgz|cut -c1-16
tar xzf $D/wf2.tgz -C /workspace/nox/webserve
echo IDX=$(sha256sum /workspace/nox/webserve/index.html|cut -c1-12) SW=$(sha256sum /workspace/nox/webserve/sw.js|cut -c1-12)
curl -s -o /dev/null -w "app=%{http_code}\n" http://127.0.0.1:18091/app/
curl -s http://127.0.0.1:18091/app/sw.js|sha256sum|cut -c1-12
cat /workspace/nox/state/WEB_CHAT_URL.txt
rm -f $D/wf2.tgz
