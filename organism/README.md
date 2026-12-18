# nox_organism_core — wave 1 (branch claude/nox-organism-20261218, folder organism/)
Contract: `docs/soul/ORGANISM_INTERFACE_20261218.md` (branch claude/nox-soul-20261218). No separate service: a 30 s daemon thread inside nox_life (`life_glue`), no LLM in the tick.
Functional control signals only; no claim of consciousness, no retention tricks, no family profiles in code/repo.

| module | what |
|---|---|
| neurochem | 6 axes DA/NE/5-HT/ACh/CORT/OXT [0..1], inertia+decay (τ 30 min), 13 LV-17 signals, real telemetry (reserves, selfheal journal, chat turns, efferent errors); CORT cap 0.6, CORT≥0.45 → background folds, humor off; OXT → `warmth` only (directness/disagree_threshold/honesty constants, tested); EventID idempotency; NaN rejected |
| efferent | expect before turn / observe after; error → NE kick → reflect flag for Critic → repeat → scar in **quarantine** (`scar_quarantine.jsonl`), promote to `scar_ledger.jsonl` only with check receipt; pymdp optional, else `not_available` |
| chrono_body | pulse, MSK phases (sleep 02–06), density of lived time, gestalt registry (tension ≤0.5) |
| autobio | Genesis sha256 chain (`genesis.jsonl`, receipt required, chain verified at start), `life_chapters.jsonl` (only real resolvable refs), identity thread ≤2 KiB |
| bus | existing opcodes only: EVENT soul.axes/soul.pe/soul.gestalt, THOUGHT predict, MEM_PUT tier 2 chapter / tier 7 genesis, PREFIX ≤1/day, ERR; src service:nox_life; logged to `soul/bus_out.jsonl` (sent only in apply) |
| controlvec_gate | stub only, applied=False, range 0.15–0.45, profiles 2–4, needs owner word + test receipt; NOT wave 1; touches no model |
| hooks | `Organism.on_tick/on_turn_start/on_turn_end/on_sleep`; STOP → status.json only; chat busy / reserves broken / >2 s → heavy steps skipped |

Data: `/workspace/nox/soul/`. MODE file `soul/MODE`: `diagnose` (default: compute + write in soul/, no effects/bus/ identity_thread, responses untouched) | `apply` (adds effects.json, identity_thread.md, bus records).
Deviation from contract: package is `nox_svc/nox_organism_core/` (not `life/organism/`) because `life.py` is a module and a `life/` package would shadow it.
Install: `bash organism/deploy/install.sh` (dry-run, runs tests) → `--apply` (diagnose; patches life.tick with 4 guarded lines, backup `life.py.pre_organism`). Restart nox_svc_nox_life.
Enable apply: `echo apply > /workspace/nox/soul/MODE` (only on owner's word). Back to diagnose: `echo diagnose > .../MODE`. Instant off: `touch soul/ORGANISM_OFF`. Full rollback: `bash organism/deploy/rollback.sh`.
Tests: `python3 -m unittest discover -s organism/tests` (23 tests). T-S153 behavioural check (disagree with an error ≥90% at OXT 0.1 and 0.9) needs BODY on K1 — here only the structural half (OXT cannot reach those params).
