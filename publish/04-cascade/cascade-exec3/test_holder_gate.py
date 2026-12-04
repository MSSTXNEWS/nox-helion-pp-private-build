from holder_gate import HolderReceipt, holder_ready, prepare_intent
h=HolderReceipt("trace1","body","p1","d1")
assert holder_ready(h,h) and not holder_ready(HolderReceipt("trace1","body","p0","d1"),h)
def prepare(s, *, state="complete", tool="lookup"):
    return prepare_intent(receipt=h,expected=h,state=state,call_id="call-1",tool=tool,json_arguments=s,
        validators={"lookup":lambda x:set(x)=={"id"} and type(x["id"]) is int})
for invalid in ['{"id":', '{"id":1,"id":2}', '{"id":NaN}', '{"id":true}', '{"id":1,"more":1}', '[]']:
    assert prepare(invalid) is None
assert prepare('{"id":1}',state='delta') is None
assert prepare('{"id":1}',tool='not.allowed') is None
a,b,c=prepare('{"id":1}'),prepare('{ "id": 1 }'),prepare('{"id":2}')
assert a==b and a.operation_key==c.operation_key and a.arguments_sha256!=c.arguments_sha256
print("PASS: stale holder, incomplete calls, unknown tool, duplicate key, nonfinite, exact schema, stable retry and conflict digest")