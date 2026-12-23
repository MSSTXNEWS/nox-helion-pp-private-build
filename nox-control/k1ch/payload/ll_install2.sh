#!/bin/bash
# live_loop 2: раскладка в staging + каталог навыков + venv SDK + кандидаты. Живое не меняет.
set -u; export PYTHONDONTWRITEBYTECODE=1
S="$(cd "$(dirname "$0")" && pwd)/live_loop"; ST=/workspace/nox/staging; H=$ST/live_loop; mkdir -p "$H"
for f in ll_wcp.py ll_skills.py ll_hook.py skills_catalog.py candidates.py harness.py body_state.py body_writer.py e2e_live.py swarm_selfwrite.py swarm_queue.example.json canon_config.py canon_config.jsonl leader_activate.sh; do
  cmp -s "$S/$f" "$H/$f" && echo "same $f" || { cp "$S/$f" "$H/$f" && echo "wrote $f"; }
done
rm -f "$H/wcp.py"
echo "== leader guard"; env -u NOX_ROLE -u NOX_NODE bash "$H/leader_activate.sh" --dry-run; echo "rc=$? (ожидается 3)"; bash -n "$H/leader_activate.sh" && echo syntax-ok
echo "== wcp"; timeout 20 python3 -I -B -c 'import sys,json;sys.path.insert(0,sys.argv[1]);import ll_wcp
for q in ("Что канон требует прежде чем сказать готово","Как настроить бэкап и модерацию"):
    p,m=ll_wcp.build(q);print(json.dumps(dict(m,core_ids=[x.split()[0] for x in p.get("constitution",[])]),ensure_ascii=False))' "$H"
echo "== skills"; timeout 60 nice -n 10 python3 -I -B "$H/skills_catalog.py"
timeout 20 python3 -I -B -c 'import sys;sys.path.insert(0,sys.argv[1]);import ll_skills
for q in ("Как составить план маркетинговой кампании","проверь договор","столица Франции"): print(q,"->",[(n,s["name"]) for n,s in ll_skills.search(q)])' "$H"
echo "== venv"; V=$ST/venv_anthropic
[ -x "$V/bin/python" ] || timeout 60 /workspace/nox/venv/bin/python -m venv --without-pip "$V"
SP=$("$V/bin/python" -I -c 'import sysconfig;print(sysconfig.get_paths()["purelib"])')
{ echo $ST/vendor/anthropic-sdk-python/src; /workspace/nox/venv/bin/python -I -c 'import sys;print("\n".join(p for p in sys.path if p.endswith(("site-packages","dist-packages"))))'; } > "$SP/nox_offline.pth"
env -i timeout 30 "$V/bin/python" -I -B -c 'import anthropic;print("SDK import OK",anthropic.__version__)' 2>&1 | tail -2
echo "== candidates"; timeout 60 python3 -I -B "$H/candidates.py"
(cd "$H" && sha256sum leader_activate.sh)
