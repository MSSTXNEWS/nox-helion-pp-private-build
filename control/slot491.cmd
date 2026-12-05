set -eu
umask 077
r=/workspace/nox/control_reports
test -d "$r" && test ! -L "$r" || exit 78
python3 -I -B - <<'PY'
import datetime as dt, json, os, re, shutil, tempfile
from pathlib import Path
R=Path('/workspace/nox'); P=R/'control_reports'; H=Path('/dev/shm/nox-verified-stage')
def doc(p,max_bytes=1048576):
    try:
        if p.resolve()!=p or not p.is_file() or p.stat().st_size>max_bytes:return {}
        x=json.loads(p.read_bytes())
        return x if isinstance(x,dict) else {}
    except (OSError,ValueError):return {}
def fresh(d,seconds=3600):
    try:
        a=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(d['checked_at'].replace('Z','+00:00'))).total_seconds()
        return 0<=a<=seconds
    except (KeyError,AttributeError,TypeError,ValueError):return False
hw=doc(P/'NOX-EXEC4-K1-PASSPORT-486.json')
dl=doc(P/'NOX-K1-download-489.json')
allowed=['body','opus-35b','glm-47','coder-30b','devstral-small-2-24b','qwen25-coder-7b','nemotron-code-7b','prompt-guard','mt-ru-en','mt-en-ru','nemotron-nano-4b']
staged={}
if H.resolve()==H and H.is_dir():
    for d in list(H.iterdir())[:100]:
        x=doc(d/'proof.json');a=x.get('alias');h=x.get('sha256');rev=x.get('revision');n=x.get('bytes')
        if a not in allowed or not isinstance(h,str) or not re.fullmatch(r'[a-f0-9]{64}',h) or not isinstance(rev,str) or not re.fullmatch(r'[a-f0-9]{40}',rev) or d.name!=a+'-'+rev[:12] or type(n) is not int or n<=0:continue
        f=d/Path(x.get('source_file','')).name
        try:
            if f.resolve()==f and f.is_file() and f.stat().st_size==n:staged[a]=dict(bytes=n,status='staged_receipt_present_not_runtime_ready')
        except OSError:pass
plan=dict(schema='nox.placement.plan.v1',checked_at=dt.datetime.now(dt.timezone.utc).isoformat(),
    status='plan_only',active_profile_changed=False,weights_loaded_by_this_job=False,
    qualified_k1_hardware=bool(hw.get('status')=='OBSERVED' and hw.get('target_identity')=='LOCAL_HOSTNAME_AND_GPU_MATCH' and fresh(hw,7200)),
    disk_free_bytes=shutil.disk_usage(R).free, verified_ram_staging_evidence=staged,
    download_status=(dl.get('status') if fresh(dl) else 'not_observed'),
    lanes=[
      dict(device='GPU',roles=['body'],mode='one_resident_holder_preserve_current',admit='measured_exact_runtime_and_peak'),
      dict(device='GPU',roles=['opus-35b','glm-47','coder-30b','devstral-small-2-24b'],mode='on_demand_one_expert_lease',admit='quality_and_capacity_no_chat_contention'),
      dict(device='RAM',roles=['shared_verified_weights','kv_and_staging_budget'],mode='bounded_no_persistent_weight_spool',admit='size_hash_full_package_and_shared_cgroup_headroom'),
      dict(device='CPU',roles=['control','STOP','reporting','routing','mt-ru-en','mt-en-ru','prompt-guard','nemotron-nano-4b'],mode='control_always_models_on_demand',admit='exact_runtime_cpu_quota_and_complete_package')],
    next_gate=['verify_chat_and_STOP','verify_K1_runner_isolation','fixed_input_latency_quality_baseline','admit_one_candidate_with_rollback'])
with tempfile.NamedTemporaryFile('w',dir=P,delete=False) as t:
    temp=Path(t.name);json.dump(plan,t,sort_keys=True);t.write('\n');t.flush();os.fsync(t.fileno())
try:os.replace(temp,P/'NOX-K1-placement-plan-491.json')
finally:temp.unlink(missing_ok=True)
print(json.dumps(plan,sort_keys=True))
PY
