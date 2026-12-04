from types import SimpleNamespace
import subprocess
from shadow_admission import COMMAND, cap_from_environment, inspect, parse_devices

GPU1="GPU-11111111-2222-3333-4444-555555555555"
GPU2="GPU-22222222-3333-4444-5555-666666666666"
RAW=f"{GPU1}, 49152, 14336\n{GPU2}, 49152, 30000\n"
BASE={"ts":950,"advisors":{"opus":{"status":"up","kind":"swap","via":"swap","vram_gb":4,"vram_src":"est"}}}
now=[100]
calls=[]
def run(cmd, **kwargs):
    calls.append((cmd,kwargs))
    assert cmd==COMMAND and kwargs["timeout"]==3 and kwargs["check"] is True
    return SimpleNamespace(stdout=RAW)
def check(mib,gpu=GPU1,topology=BASE,runner=run,cap=None):
    return inspect("opus",gpu,mib,topology,runner=runner,cap=cap,clock=lambda:now[0],wall=lambda:1000)
assert cap_from_environment("48.500")==49664 and cap_from_environment(None) is None
for bad in ("NaN","-1","200GB","0"):
    try: cap_from_environment(bad)
    except ValueError: pass
    else: raise AssertionError(bad)
assert check(None)["reason"]=="full_runtime_footprint_required" and not calls
assert check(10240,gpu="0")["reason"]=="explicit_gpu_uuid_required" and not calls
assert check(10240,topology={**BASE,"ts":600})["reason"]=="stale_or_missing_topology" and not calls
assert check(10240,topology={**BASE,"ts":10**500})["reason"]=="stale_or_missing_topology" and not calls
assert check(20480)["status"]=="WOULD_WAIT"
assert check(20480,GPU2)["status"]=="WOULD_FIT"
assert check(10240,cap=40960)["status"]=="WOULD_WAIT"
assert check(10240,cap=204800)["status"]=="WOULD_FIT"
assert check(10240)["enqueued"] is False
assert check(10240,gpu="GPU-aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")["reason"]=="selected_gpu_not_observed"
for text in ("", "N/A", RAW+RAW, RAW.replace("14336","N/A"), RAW.replace("14336","60000")):
    try: parse_devices(text,100)
    except ValueError: pass
    else: raise AssertionError(text)
def timeout(*args,**kwargs): raise subprocess.TimeoutExpired(COMMAND,3)
assert check(10240,runner=timeout)["reason"]=="gpu_telemetry_unavailable"
def stale(*args,**kwargs):
    now[0]+=6
    return run(*args,**kwargs)
assert check(10240,runner=stale)["reason"]=="gpu_telemetry_stale"
print("PASS: topology/footprint/device gates, per-GPU cap, fail-closed malformed or delayed telemetry, no enqueue")
