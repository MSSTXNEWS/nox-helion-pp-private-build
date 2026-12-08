# NOX HELION — MegaPrint V26 executable readiness ledger

Verified source census: 2026-12-08 (Europe/Madrid). Agent Operating Guide instructions_version **0.0.6**. This is a **consolidated executor ledger**, NOT a claim of native deployment, successful AUTO15 productive work, or a full host restart.

## Evidence, ownership and hard limits

- V23 source: Google Drive file `1uU4znafbzwERToqOkzABByupB7v7yFNx`; exactly 4,514,882 bytes, SHA-256 `dcb3acbaba27f53bd175b5257855aecc146dc26f79cd255b39037247118014c3`. V23 is source-spec/integrity verifier, not a live installed mind.
- Physical GitHub Runner evidence: [run 48085170695](https://github.com/MSSTXNEWS/nox-helion-pp-private-build/actions/runs/48085170695), 2026-12-08 14:45:28Z: `k1-r02` executed v25 and returned 75 / HOLD; 3.801 GiB available memory, 15.129 GiB free disk *in that runner environment*. V23 transfer blocked; Supervisor and native OwnerPort not observed. Not independently attested to be the original Vast GPU host.
- New owner inspect request used reviewed immutable SHA `1d76f3fbce0b9e9258f77cdc181b038acc4d69c9`. [GitHub run 48090571817](https://github.com/MSSTXNEWS/nox-helion-pp-private-build/actions/runs/48090571817) ended `startup_failure`; no remote K1 facts resulted.
- Source references: [v25](https://github.com/MSSTXNEWS/nox-helion-pp-private-build/blob/ops-activate/deploy/nox_v25_oneprint_k1.py), [incumbent poller](https://github.com/MSSTXNEWS/nox-helion-pp-private-build/blob/ops-activate/deploy/nox_control_poll.py), [incumbent AUTO15](https://github.com/MSSTXNEWS/nox-helion-pp-private-build/blob/ops-activate/deploy/nox_auto15_native_megafleet_v12_8.py), [unmerged dynamic fairness PR #2284](https://github.com/MSSTXNEWS/nox-helion-pp-private-build/pull/2284), [Notion canonical overview](https://app.notion.com/p/40cacc184a9f8170bcabca204c7d4c33).
- Canonical V23 blockers: **49** (P0 **26**, P1 **21**, P2 **2**). The 4,524 original IDs, 555 mechanisms, 80 EVO, 12,131 Step0 rows and 91-model registry are **not production task acceptance claims**. A historical 2026-12-07 snapshot showed no new CLEAN COMBANK acceptances; do not reuse that as a live metric.
- Immutable safety constraints: existing single OwnerPort/TaskAdmin/queue, STOP epoch, lease/fence/CAS, GPU broker, S03/COMBANK, chat priority. No new scheduler or owner, no forced loss of active tasks, no blind data/weight deletion, no private inputs in public GitHub. All stages must emit explicit `DONE_WITH_PROOF`, `HOLD` or `UNKNOWN_EFFECT`.

## 49 canonical V23 blockers — preserved immutable IDs

| ID | Severity | Alias | Native clearance / done condition |
|---|---|---|---|
| NX23-BLK-001 | P0 | `K1_SNAPSHOT` | boot_id/start_ticks, original K1 host, exact SHA, owner epoch |
| NX23-BLK-002 | P0 | `POLLER_PREACK` | ACK only after proven effect; crash-window replay; no reset --hard |
| NX23-BLK-003 | P0 | `DOUBLE_WRITER` | exactly one cursor writer, lock, consistent recovery |
| NX23-BLK-004 | P0 | `OWNER_BINDING` | trusted binding + exact TaskID/revision + CAS/lease/fence/STOP |
| NX23-BLK-005 | P0 | `STOP_EPOCH` | stale epoch cannot claim/complete after STOP |
| NX23-BLK-006 | P0 | `READY_CROSSWALK` | source ID/revision to native queue, no synthetic READY |
| NX23-BLK-007 | P0 | `HANDLER_UNPROVEN` | genuine READY TaskPacket + independently tested handler |
| NX23-BLK-008 | P0 | `TASKADMIN_SCHEMA` | task admin schema/restore retains owner claim/fence |
| NX23-BLK-009 | P0 | `UNKNOWN_EFFECT` | stable idempotency key and remote effect reconciliation |
| NX23-BLK-010 | P0 | `COMBANK_GATE` | authoritative COMBANK readback of real accepted result |
| NX23-BLK-011 | P0 | `S03_OWNER` | memory fact correction/revocation survives restart |
| NX23-BLK-012 | P0 | `RESOURCE_HEADROOM` | cgroup/PSI/disk/GPU/VRAM/KV peak permit measured |
| NX23-BLK-013 | P0 | `GPU_OWNER_COLLISION` | single GPU broker, occupancy, preemption proof |
| NX23-BLK-014 | P0 | `AUTO_FAIRNESS` | PR #2284 fairness fix + dependent SHA pin updates |
| NX23-BLK-015 | P0 | `AUTO_PHYSICAL` | 1→3→6→10→15 native leases/effects and independent receipts |
| NX23-BLK-016 | P0 | `RESTART_FIGHT` | one recovery lock, service restart ownership, backoff |
| NX23-BLK-017 | P0 | `SOURCE_LIVE_DRIFT` | installed worktree SHA vs source three-way reconcile |
| NX23-BLK-018 | P1 | `TIER_POLICY_DRIFT` | authorized HOT/WARM/COLD matrix, handles and restoration |
| NX23-BLK-019 | P1 | `MODEL_FILENAME_GAPS` | exact model revision/file/license/checksum manifest |
| NX23-BLK-020 | P1 | `MODEL_RUNTIME` | loaded model actually infers within quality/resource budget |
| NX23-BLK-021 | P1 | `S03_INDEX_DIMENSION` | zero-loss old/new retrieval after replay |
| NX23-BLK-022 | P1 | `COMPACTION_LOSS` | hard constraints survive compact/expand |
| NX23-BLK-023 | P1 | `FORGOTTEN_WEB_CHAT` | browser/API/SSE/STOP/S03 E2E and UX acceptance |
| NX23-BLK-024 | P1 | `CHAT_CLIENT_COLLISION` | single primary chat client chosen by live E2E |
| NX23-BLK-025 | P1 | `SWORN_TRANSLATOR` | grounded /v7/translate/sworn; legal certification limitation |
| NX23-BLK-026 | P1 | `WEB_SECURITY` | web content cannot grant tools or alter STOP |
| NX23-BLK-027 | P0 | `DATA_PROVENANCE` | Drive/native asset and tab manifest before any deletion |
| NX23-BLK-028 | P0 | `SOURCE_CODE_PRIVACY` | source content and private receipts stay private |
| NX23-BLK-029 | P0 | `BACKUP_RESTORE` | S03/COMBANK/queue crash restore with generation CRC |
| NX23-BLK-030 | P0 | `COLD_WEIGHT_DELETE` | no open handles, owner permit and verified redownload |
| NX23-BLK-031 | P1 | `EVAL_LEAKAGE` | blind holdout private; mutation tests; no benchmark peeking |
| NX23-BLK-032 | P1 | `REWARD_HACKING` | score only accepted native effects including rollback loss |
| NX23-BLK-033 | P0 | `SEMANTIC_MUTATION` | C05 finding→C08 code diff→holdout→approved release |
| NX23-BLK-034 | P0 | `TRUST_ROOT_MUTATION` | independent owner-signed admission; selfcode cannot replace trust root |
| NX23-BLK-035 | P1 | `SANDBOX_EGRESS` | rootless, no-net, read-only code sandbox; escape rejection |
| NX23-BLK-036 | P1 | `OSS_DEPENDENCIES` | OSV/SLSA provenance/license verification |
| NX23-BLK-037 | P1 | `TRACE_PRIVACY` | redacted telemetry with retention and typed receipts |
| NX23-BLK-038 | P2 | `WINDOWS_EXE_TCL` | real Windows signed-source GUI/FirstBoot E2E |
| NX23-BLK-039 | P2 | `DISTILL_TRAINER` | teacher-off cold-start and unseen ability preservation |
| NX23-BLK-040 | P1 | `CAUSAL_BENCH` | same-budget self-state ablations on unseen tasks |
| NX23-BLK-041 | P0 | `SUPERVISOR_24H` | 24h accepted progress, crash recovery, no duplicates |
| NX23-BLK-042 | P1 | `RESEARCH_AUTH` | source version/date/license/SHA and observation labels |
| NX23-BLK-043 | P0 | `CURSOR_REPLAY` | reconcile prior TaskID/effect and continue same business key |
| NX23-BLK-044 | P1 | `STORAGE_INODES` | SSD/inodes/tmpfs/overlay reserve and bounded cleanup |
| NX23-BLK-045 | P1 | `CONTEXT_WINDOWS` | per-slot KV input/output token reserves; no silent truncation |
| NX23-BLK-046 | P1 | `PERSONAS_PAUSE` | P01–P05 explicit pause ACL without pausing core |
| NX23-BLK-047 | P0 | `SCHEMA_COMPAT` | typed IR version negotiation and packet authentication |
| NX23-BLK-048 | P1 | `MODEL_APPEARANCE` | DCGM/metrics vs actual accepted tasks per hour and latency |
| NX23-BLK-049 | P1 | `ALL_SOURCES_CENSUS` | Drive files/tabs/assets/references indexed by ID/digest |

## 20 additional V25→V26 integration blockers (new IDs, not replacing canon IDs)

| ID | Severity | Issue and executable correction | Required K1 evidence |
|---|---|---|---|
| NX-P01 | P0 | **Wrong V23 Drive folder ID** — Fix V25 Fz1→Fzv1, exact personal Drive file-ID/SHA readback, update source+runner+slot pins together. | V23 exactly 4,514,882 bytes and expected SHA on original K1 |
| NX-P02 | P0 | **AUTO07–15 starvation by role index** — Review and integrate PR #2284 global lease cap; update v12.8/v13.6/native source and config pins atomically. | AUTO-15 admitted with cap=6 if lease capacity free; STOP/resource veto still enforced |
| NX-P03 | P0 | **Poller pre-ACK + destructive hard reset** — Replace pre-ACK with durable intent/effect/ACK and crash recovery; protect worktree, use one incumbent owner. | Kill at every transition; exactly-once observed effect; no loss/dup |
| NX-P04 | P0 | **Runner k1-r02 vs real Vast 60509551 topology** — Attest host boot ID, mount/PID/net namespaces, GPU and supervisor socket of target NOX, not just runner container. | Signed target-specific K1 native attestation; verified same host/control socket |
| NX-P05 | P0 | **Personal OAuth/rclone not in Runner** — Inspect existing private-approved remote on actual host; no credentials in public repo; do not broaden permissions. | Private read + exact SHA readback; sanitized upload/readback |
| NX-P06 | P0 | **Supervisor inaccessible from runner** — Resolve target supervisor socket/process, user/permissions, reload only authorized exact configs. | 15 distinct program RUNNING and heartbeat on real K1 |
| NX-P07 | P1 | **Stage time budget 750s > V25 global 600s** — Use resumable bounded stages and one transaction journal, never treat time cutoff as no effect. | Every scheduled phase independently completed/reconciled within timeout |
| NX-P08 | P0 | **V25 always reports 15 accepted=false and rc=75** — Add independent owner+COMBANK/S03 readback of actual acceptance; statuses success only with proofs. | Exact TaskID/revision/fence and 15 unique reviewed receipts; not boolean guesses |
| NX-P09 | P0 | **V24/V25 stale intent ambiguity** — Reconcile old poller cursor, V24 report and V25 journal against native owner before retry. | Every prior attempt classified EFFECT/NO_EFFECT/UNKNOWN with manual gate on unknown |
| NX-P10 | P1 | **V23 only checked in one folder** — Before OAuth, read only allowlisted existing canonical V23 paths; require identical size and SHA, no duplicate disk copy. | Exact existing V23 recognized without secrets or resync |
| NX-P11 | P0 | **Owner SSH workflow startup_failure** — Use incumbent reviewed owner inspect route; repair GitHub Actions capacity/permissions without unpinned secrets. | Owner Vast inspect/SSH to exact host and signed source completes |
| NX-P12 | P1 | **15 workers ≠ 15 inference model copies** — Use one GPU/CPU broker, shared HOT model slots, adaptive capacity, fair queue and chat priority. | ≤ broker VRAM/CPU budget, actual accepted work and low chat p95 |
| NX-P13 | P0 | **READY and source queue not reconciled** — Map 4,524 canon vs 7,607 historical K1 and 12,131 Step0 by ID/revision, do not mark speculative DONE. | One authoritative ready queue and deterministic blocked dependency resolution |
| NX-P14 | P0 | **Public repository privacy boundary** — Keep V23 embedded source texts, task data, secrets, owner snapshots out of GitHub; code and sanitized proofs only. | Source scan/secret scan PASS, no private source in public artifacts |
| NX-P15 | P0 | **No durable K1 physical receipt** — Create minimal signed native boot/epoch/task pipeline receipt and read it from preapproved private channel. | Independent readback, source hash, boot ID, 15 accepted TaskIDs if true |
| NX-P16 | P0 | **Restart orchestration not native-safe** — Drain or checkpoint owner leases, quiesce chat, restore S03/COMBANK and post-restart attest; never restart invoking poller mid-slot. | Before/after exact job recovery and no lost effects |
| NX-P17 | P1 | **PC backup + storage pressure unresolved** — Follow original backup scope to user's PC/approved Drive, verify restores; keep HOT/WARM, COLD remote on demand. | No disk bloat, verified PC/Drive restore, ≥ disk reserve |
| NX-P18 | P1 | **Six extra assistant lanes not physically provisioned** — Assign six independently verified implementation/review lanes; do not claim they are spawned if no process/task receipt. | Each lane has owner TaskID and verifiable artifact/review |
| NX-P19 | P1 | **111 criteria in 16 circuits not reconciled** — Map every acceptance criterion to deployed component, test ID, native evidence and independent reviewer. | 111/111 criteria accounted for without artificial PASS |
| NX-P20 | P0 | **True 24/7 self-coding not closed loop** — C05→C08 candidate→rootless isolated tests→blind JUDGE→owner release→COMBANK→S03→safe rollback. | One genuine self-found defect fixed and accepted, 24h continuity and recovery |

## Ordered one-print release graph

1. **G00 Transport:** owner credentials only from existing approved transport; verify exact Vast instance, K1 host, runner/namespace, source blobs and no unfinished attempts. If not on original host: HOLD.
2. **G01 Recovery:** reconcile V24/V25 intents, original poller pre-ACK, cursor and STOP, preserve worktree; do not replay uncertain effects.
3. **G02 Private canon:** verified V23 SHA via existing native path or approved personal Drive. No Github-public source-text upload.
4. **G03 Native authorities:** original OwnerPort/B04/TaskAdmin, CAS, lease, STOP epoch, true READY TaskPacket, COMBANK/S03 adapter. No synthetic queue.
5. **G04 Resource runtime:** genuine Supervisor on original GPU host, singleton GPU broker, HOT in RAM/VRAM, WARM SSD, COLD remote on demand. 15 workers share inference slots and yield to foreground chat.
6. **G05 Controlled fleet:** code-review fairness patch, update all transitive source/Supervisor pins together, then 15 unique PIDs/heartbeats; process count alone is not acceptance.
7. **G06 First task:** issue one existing exact TaskID, approved handler and resource permit; reconcile effect; independent JUDGE; COMBANK accepted receipt; S03 replay. Without this, no productivity claims.
8. **G07 Scale:** unique productive task/effect readback at 1→3→6→10→15, adaptive concurrency; high load must not violate chat latency, GPU/VRAM or STOP.
9. **G08 Self-code loop:** self-detected issue by C05, typed C08 patch candidate, rootless sandbox+negative/holdout tests, independent review, owner-signed release, rollback, COMBANK/S03.
10. **G09 Restart:** only if no active leases, typed/checkpoint restore tested, external restart authority and poller quiescence. Postrestart readback on original K1.
11. **G10 24/7:** sustained tasks per hour accepted, no loss, no duplicate claims, resource trends, controlled 24h crash recovery. 15 productive simultaneous executions only if native permits.

## Six independent workstreams — assignments, NOT falsely reported active ChatGPT subagents

| Lane | Assigned blocking IDs | Completion deliverable |
|---|---|---|
| REVIEW-01 Transport/K1 | NX-P01,03,04,05,06,10,11,15; NX23-BLK-001..003,017,028,043 | exact K1 topology; reliable poller; private native receipt |
| REVIEW-02 Owner/queue | NX-P09,13; NX23-BLK-004..009,047 | native OwnerPort, READY TaskID, atomic CAS and reconciled original queue |
| REVIEW-03 GPU/AUTO15/models | NX-P02,07,12; NX23-BLK-012..020,030,044,045,048 | fair, resource-gated 15 PID fleet; real hot/warm inference |
| REVIEW-04 Memory/evidence | NX-P17; NX23-BLK-010,011,021,022,027,029,037,049 | independent COMBANK/S03 and recovery proof |
| REVIEW-05 C05/C08/security | NX-P14,20; NX23-BLK-026,031..036,040,042 | real isolated self-rewrite proposal and independent acceptance |
| REVIEW-06 Integrator/UX/release | NX-P08,16,18,19; NX23-BLK-023..025,038,039,041,046 | one authoritative release, end-to-end UX, 24h and Windows criteria |

## Proposed 15 roles: an assignment proposal, not proof of running worker handlers

| Role | Responsibility | Rule |
|---|---|---|
| AUTO-01 | source and input provenance | READ, then original TaskID |
| AUTO-02 | queue ID/revision crosswalk | no invented READY |
| AUTO-03 | dependency resolution | TaskAdmin only |
| AUTO-04 | code and gap discovery | source-pinned |
| AUTO-05 | Python backend coding | sandbox and code review |
| AUTO-06 | web/GUI coding | same release gate |
| AUTO-07 | model/runtime observation | single GPU broker |
| AUTO-08 | C05 error analysis | proposes only |
| AUTO-09 | C08 code candidate | signed-source gate |
| AUTO-10 | regression and negative checks | independent test data |
| AUTO-11 | independent JUDGE | no self-approval |
| AUTO-12 | security and STOP validation | never controls root trust |
| AUTO-13 | S03/COMBANK readback | no second writer |
| AUTO-14 | packaging and release proposal | owner approval required |
| AUTO-15 | crash/restore and observability | safe independent receipts |

## Final acceptance ledger — no fake PASS

- **15/15 real PIDs:** unique OS PID, boot/start ticks, heartbeat; identical host and exact source pin; service supervisor in original host. Not enough alone.
- **15/15 useful original TaskIDs:** distinct immutable IDs, revision, owner epoch, CAS lease and fence, executor effect, independent JUDGE, true COMBANK ACCEPTED, S03 readback; no duplicate claims or false DONE.
- **One demonstrated self-repair:** C05 found a real code defect, C08 created actual diff, hidden tests and third-party judge approved, trusted owner released, restart/replay showed effect.
- **24h continuity:** original instance survives planned service restarts, STOP/lease fencing and crash injection without task loss, disk pressure or chat regression.
- **Privacy/safety:** no embedded private V23 texts or personal/secret tokens in public repo; delete COLD only after owner authorizes and recovery is independently shown; no data deletion from backlog labels alone.

**Current VERIFIED status:** published source and Runner execution only; FULL AUTO15 PROD / native-owner / COMBANK accepted / S03 replay / full restart = **UNVERIFIED/HOLD**. An execution ledger is not permission to bypass safety or a verified server repair.
