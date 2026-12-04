from budget import Budget, Device
from concurrent.futures import ThreadPoolExecutor
clock=[100]
b=Budget(margin_mib=0, clock=lambda:clock[0])
b.update([Device("gpu0",49152,14336,100),Device("gpu1",49152,14336,100)])
assert b.reserve(20480,deadline=200) is None
assert b.reserve(10240,deadline=200,cap_mib=40960) is None
with ThreadPoolExecutor(max_workers=10) as ex:
    wins=list(ex.map(lambda _:b.reserve(8192,deadline=103,eligible=["gpu0"]),range(10)))
w=[a for a in wins if a]
assert len(w)==1 and b.accepts(w[0].token)
clock[0]=104
assert not b.accepts(w[0].token)
assert b.reserve(8192,deadline=200,eligible=["gpu0"]) is None
assert b.confirm_stopped(w[0].token) and not b.confirm_stopped(w[0].token)
assert b.reserve(8192,deadline=200,eligible=["gpu0"]) is None
b.update([Device("gpu0",49152,14336,104)])
assert b.reserve(8192,deadline=200)
clock[0]=110
assert b.reserve(1024,deadline=200) is None
print("PASS: clamp and per-GPU limits; 10 concurrent requests; expiry and fencing; stale/missing telemetry")
