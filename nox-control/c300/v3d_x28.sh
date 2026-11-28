echo "K1: v3d_x28"
R=https://raw.githubusercontent.com/MSSTXNEWS/nox-helion-pp-private-build/${REF:-main}/nox-control/c300/bundles; cb=$(date +%s)
S=/workspace/nox/web/site; T=/workspace/nox/state/web_bak_v3d28_$cb; mkdir -p $T; cp -a $S/v1n $T/v1n
W=/tmp/v1c_$cb; mkdir -p $W; curl -fsSL "$R/v1c.list?cb=$cb" -o $W/list || { echo NOLIST; exit 0; }
n=0; bad=0; while read f; do mkdir -p $W/f/$(dirname "$f"); curl -fsSL --retry 4 "$R/v1c/$f?cb=$cb" -o "$W/f/$f" && n=$((n+1)) || { bad=$((bad+1)); echo "dlfail $f"; }; done < $W/list
echo "downloaded=$n bad=$bad"; [ $bad = 0 ] || { echo ABORT; exit 0; }
cp -r $W/f/* $S/v1n/; echo "installed backup=$T"
for u in v1n/index.html v1n/ab.js v1n/ab.css; do echo "$u $(curl -s -o /dev/null -w %{http_code} http://127.0.0.1:18091/web/$u)"; done
# x28: чат 5 колонок резиновые + рейлы, SVG-графики, hl-подмножество, preload
for u in v1n/chat-dc.html; do echo "$u $(curl -s -o /dev/null -w %{http_code} http://127.0.0.1:18091/web/$u)"; done
echo END
