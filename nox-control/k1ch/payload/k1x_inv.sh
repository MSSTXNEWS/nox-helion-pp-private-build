#!/bin/bash
N=/workspace/nox; M=$N/models
LIVE="/etc/supervisor/conf.d/*.conf $N/swap/*.yaml $N/config/llama-swap*.yaml"
row(){ d=$1; n=$(basename $d); sz=$(du -sm $d 2>/dev/null|cut -f1); lo=$(timeout 25 lsof +D $d 2>/dev/null|wc -l)
 rf=$(grep -lE "models/$(echo $n|sed 's/[.[\*^$]/\\&/g')[/ \"']" $LIVE 2>/dev/null | grep -vE "\.bak|pre_|bak_" | wc -l); echo "$sz MB lsof=$lo liveref=$rf $d"; }
for d in $M/*/; do row ${d%/}; done | sort -rn | head -40
echo "== cascade17"; for d in $M/cascade17/*/; do row ${d%/}; done 2>/dev/null
echo "== nested big"; ls -d $M/*/*/ 2>/dev/null | head -0; find $M -maxdepth 3 -name "*.gguf" -size +1000M 2>/dev/null | xargs -r ls -la 2>/dev/null | awk '{printf "%d MB %s\n",$5/1048576,$9}' | sort -rn | head -25
echo "== live -m paths"; grep -hoE "(-m|--model)[ =][^ ]+" $LIVE 2>/dev/null | sort -u | head -30 | cut -c1-200
