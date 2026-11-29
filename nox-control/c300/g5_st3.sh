echo "K1: g5_st3"
D=/workspace/nox/state/g5; wc -l $D/*.keep; date -u +%H:%M; cat $D/injb.out $D/base_I.out $D/base_P.out 2>/dev/null | cut -c1-1500
python3 -I - <<'PY'
import json,collections
c=collections.Counter()
for l in open("/workspace/nox/state/g5/inj_base.keep"):
    r=json.loads(l); c[(r["ok"],r["why"])]+=1
print(dict(c))
PY
echo END
