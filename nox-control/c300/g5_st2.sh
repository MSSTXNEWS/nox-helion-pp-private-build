echo "K1: g5_st2"
D=/workspace/nox/state/g5; wc -l $D/*.keep; date -u +%H:%M; cat $D/injb.out 2>/dev/null | cut -c1-1500
echo END
