#!/bin/bash
N=/workspace/nox; S=$N/state/k1l; mkdir -p $S $N/bin_l; P=$N/venv_pkg/bin/pip
export PATH=$N/state/k1x_build/node/bin:$PATH
nohup nice -n 19 ionice -c3 bash -c '
N='$N'; S='$S'; P='$P'
for p in lightrag-hku smolagents trafilatura letta mem0ai graphiti-core opentelemetry-exporter-otlp opentelemetry-instrumentation; do
  before=$($P show ${p%%[=<>]*} 2>/dev/null | grep -i ^Version | cut -d" " -f2)
  $P install -q $p > $S/pip_$p.log 2>&1; rc=$?
  v=$($P show $p 2>/dev/null | grep -i ^Version | cut -d" " -f2); l=$($P show $p 2>/dev/null | grep -i ^License | cut -c1-40)
  printf "%s\t%s\trc=%s\t%s\n" "$p" "$v" $rc "$l" >> $S/pip_receipts.tsv
done
# OpenHands отдельным venv (тяжёлый)
python3 -m venv $N/venv_openhands && $N/venv_openhands/bin/pip -q install openhands-ai > $S/pip_openhands.log 2>&1; printf "openhands-ai\t%s\trc=%s\n" "$($N/venv_openhands/bin/pip show openhands-ai | grep ^Version)" $? >> $S/pip_receipts.tsv
# бинарники GitHub release: restic, gitleaks
for r in restic/restic gitleaks/gitleaks; do
  u=$(curl -s https://api.github.com/repos/$r/releases/latest | python3 -c "import sys,json;d=json.load(sys.stdin);print(d[\"tag_name\"]);[print(a[\"browser_download_url\"]) for a in d[\"assets\"] if (\"linux_amd64\" in a[\"name\"] or \"linux_x64\" in a[\"name\"]) and not a[\"name\"].endswith((\".sbom.json\",\".sig\",\".txt\",\".pem\"))]" | head -2)
  tag=$(echo "$u" | head -1); url=$(echo "$u" | sed -n 2p); f=$N/bin_l/$(basename $url)
  curl -sL -o $f "$url"; printf "%s\t%s\t%s\t%s\n" $r $tag "$(sha256sum $f | cut -c1-64)" $f >> $S/bin_receipts.tsv
  case $f in *.bz2) bunzip2 -kf $f;; *.tar.gz) tar xzf $f -C $N/bin_l;; esac
done
# Uptime Kuma (MIT) и OTel через npm pack в pkg_l
mkdir -p $N/pkg_l; cd $N/pkg_l; npm pack uptime-kuma 2>&1 | tail -1 >> $S/npm_receipts.tsv
echo done > $S/pip_done
' > $S/pip.log 2>&1 &
echo started
