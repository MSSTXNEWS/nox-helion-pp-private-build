echo "K1: m10_probe1"
N=/workspace/nox
grep -rIl "Вечерний итог\|не закончили тему" $N --include=*.py 2>/dev/null | head
echo ---; ls $N/state/mind 2>/dev/null | head -40
echo ---; ls $N/svc/mem $N/svc 2>/dev/null | head -40
echo ---; for f in initiative_v2.json initiative_ledger.json; do echo "$f:"; head -c 1500 $N/state/mind/$f; echo; done
echo ---; curl -s -m3 127.0.0.1:18220/health | head -c 400
echo ---; ls $N/state/web_conv | wc -l; ls $N/state/web_conv | head -3
echo ---; ls $N/state/core | head -40
echo END
