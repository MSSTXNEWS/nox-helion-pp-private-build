set -eu
umask 077
r=/workspace/nox/control_reports
test -d "$r" && test ! -L "$r" || exit 78
python3 -I -B - <<'PY'
import datetime as dt, json, os, re, tempfile
from pathlib import Path
R=Path('/workspace/nox'); P=R/'control_reports'; C=R/'control_repo/deploy'
cpu=set('gen_fuser pairrm skywork-reward-small mdeberta-xnli deberta-zeroshot minicheck coder-1.5b nemotron-code-7b shieldgemma-2b llama-guard-3-1b prompt-guard gliner cedr-emotion silero-vad nemotron-nano-4b tlite-2.1 stewards-9b nemotron-cascade-8b qwen3-embed-4b qwen3-reranker-4b qwen3-4b-thinking-2507 arch-router-1.5b qwen3guard-4b query-expander-1.7b coderankembed-gguf qwen25-coder-7b mt5-xlsum dinov2-small sweep-next-edit-1.5b gliner25-multi llmlingua2-mbert compassverifier-3b'.split())
mixed=set('mt-ru-es mt-es-ru mt-ru-en mt-en-ru whisper-large-v3-turbo gigaam-v3 hy-mt1.5-7b qwen3-asr-1.7b-gguf'.split())
def read(p):
    if p.resolve()!=p or not p.is_file() or p.stat().st_size>1048576:raise ValueError('catalog_unavailable')
    return json.loads(p.read_bytes())
def budget():
    # Confirm the direct v2 cgroup and all visible ancestors; don't infer host quota.
    r=Path('/sys/fs/cgroup')
    rel=next((x[3:] for x in Path('/proc/self/cgroup').read_text().splitlines() if x.startswith('0::')),None)
    if not rel or not rel.startswith('/') or '..' in Path(rel).parts:return dict(status='unconfirmed')
    path=r/rel.lstrip('/')
    if not (path/'cpu.max').is_file():return dict(status='unconfirmed')
    affinity=len(os.sched_getaffinity(0)); cap=float(affinity)
    for p in (path,*path.parents):
        if p!=r and r not in p.parents:break
        q=p/'cpu.max'
        if q.is_file():
            a,b=q.read_text().split()
            if a!='max':cap=min(cap,int(a)/int(b))
        if p==r:break
    return dict(status='observed_for_collector_only',affinity=affinity,effective_cpu=cap,
        proposed_ceiling_threads=max(1,int(cap*.9)),production_parallelism='NOT_ADMITTED')
def main():
    m={x['name'] for x in read(C/'model_map.json')}
    excluded={x['name'] for x in read(C/'nox_v4/exclusion_policy.json')['retired_by_owner']}
    return dict(status='plan_only',source='exec4-v42',canonical_cpu_first_count=len(cpu),canonical_conditional_count=len(mixed),
        cpu_first=[dict(alias=n,state='hold_excluded' if n in excluded else 'catalogued_not_loaded' if n in m else 'missing_catalog_record') for n in sorted(cpu)],
        cpu_or_conditionally_gpu=[dict(alias=n,state='hold_excluded' if n in excluded else 'catalogued_not_loaded' if n in m else 'missing_catalog_record') for n in sorted(mixed)],
        observed_cpu_budget=budget(), control_cpu=['queue','events','STOP','reporting'],
        long_context=dict(hot='stable_prefix_pins_recent_delta',warm='bounded_retrieval_E5_INT8_rank_and_optional_compression',cold='consent_gated_source_history_and_KOMBANK',amp='no_unbounded_KV_no_lossy_archive'),
        acceptance=['owner_correction_survives_reload','project_isolation','fixed_budget_recall','chat_p95_under_load','STOP_latency'],
        loaded_by_this_job=False,runtime_configuration_changed=False)
try: out=main()
except (OSError,ValueError,TypeError,KeyError,StopIteration,ZeroDivisionError):out=dict(status='hold_preflight',loaded_by_this_job=False)
out['checked_at']=dt.datetime.now(dt.timezone.utc).isoformat()
with tempfile.NamedTemporaryFile('w',dir=P,delete=False) as t:
    temp=Path(t.name);json.dump(out,t,sort_keys=True);t.write('\n');t.flush();os.fsync(t.fileno())
try:os.replace(temp,P/'NOX-K1-cpu-context-plan-493.json')
finally:temp.unlink(missing_ok=True)
print(json.dumps(out,sort_keys=True))
PY
