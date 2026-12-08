# NOX HELION — OneMind555 · complete remaining map + one-print v4

Date: 2026-12-08. Truth status: SOURCE_COMMITTED; K1_NATIVE_NOT_ATTESTED. This document and source CI cannot prove physical K1 deployment.

## Single source and identity
- Canonical [MegaCanon OneMind555](https://docs.google.com/document/d/1X5JnXssGZxFscYlewDsbVYYZoCZwnjUYvEBzWhy5_W0/edit), EXEC-001…036.
- [Private AUTO15 physical gaps (50)](https://gitlab.com/s-grouptwet/nox-helion-pp-private-build/-/blob/codex/nox-core-life-247-20261207/nox-control/k1_megapatch_20261207/nox_auto15_physical_work_gaps_v1.json), AV-001…050.
- [Private K1 24/7 requirements (71)](https://gitlab.com/s-grouptwet/nox-helion-pp-private-build/-/blob/codex/nox-core-life-247-20261207/nox-control/k1_megapatch_20261207/nox_k1_physical_life_247_v1.json), AU-001…071.
- Source: deploy/nox_onemind_remaining_v4.json (36+50+71 exact IDs, 555 candidate IDs, 30 roles, 18 SVC, 13 AUX, 11 CH, 9 CPU, 15 AUTO, 24 DEP). No new original TaskID.
- Native script: deploy/nox_onemind_executor_v4.py; single existing poller slot: control/slot97680.cmd; previous slot97679 replaced by no-op.

## Complete causal phases (native proof, not prose)
| ID | Stage | Concrete resolution and native gate |
|---|---|---|
| P00 | Original source/host | SHA-pinned source, boot_id, PID1, Supervisor, 91 model source bijection; not a host reboot proof |
| P01 | Poller and publisher | Native poller v4 read-only audit; actual cutover requires root approval, single poller.lock, old cursor/command reconciliation and NO hard reset |
| P02 | Single OwnerPort | Read-only native exact lease/epoch/fence, original TaskID and owner health; never mint a grant |
| P03 | COLD35 weights | v13.8 SHA-verified, not mapped/open/leased, no COLD copies; actual post-delete census must show all 35 mapped model directories clear |
| P04 | HOT39 / WARM17 | 56 selected models via incumbent load_all_models.py --only, no DL100 all-91; pinned manifest and available RAM/SSD headroom |
| P05 | G0–G2 native | Existing 10 foundation Supervisor services, true process identity and start/readback |
| P06 | Protected G3–G4 and CPU | Existing native Owner approval, no restart of running foreground, 7 protected services and nine semantic CPU routes |
| P07 | AUTO15 fleet | Native installed PID/heartbeat; capacity grows 1→3→6→10→15 only if task quality/chat TTFT and GPU admission hold |
| P08 | Original work | READY original TaskPacket revision/handler, ToolGrant, actual effect SHA; no synthetic accepted TaskID |
| P09 | Independent judge & COMBANK | Different reviewer than author, negative tests, one owner-fenced COMBANK ACCEPTED readback |
| P10 | S03 memory | Only verified accepted lessons; ACL, tombstones, retrieval accuracy, restart replay |
| P11 | Unique state backup | Existing owner PC receiver plus K1 encrypted current state, 2 SHA readbacks; weights excluded; decrypted sandbox restore separately required |
| P12 | Reboot / 24-hour soak | Provider reboot, fresh boot/PID, persistent S03 and COMBANK, no duplicate effect, continuous 24-hour measurements |
| P13 | 30 professional roles | Native role router plus real internet/code/browser/translation/document/vision E2E; router-only proposals are not effects |
| P14 | 555 research modules | COG120/FIC35/LIVE100/CAP300, typed numeric IR, frozen eval and owner-approved releases; no invented production handlers |

## One server command
Run from the verified K1 shell, or allow the existing poller to read the new source-pinned slot:

    bash /workspace/nox/control_repo/control/slot97680.cmd

Reports:
- /workspace/nox/control_reports/NOX_ONEMIND_COVERAGE_AUDIT_V4.json (read-only audit, source+runtime observation)
- /workspace/nox/control_reports/NOX_ONEMIND_NATIVE_COVERAGE_V4.json (one-shot executive transaction if actually executed)
- /workspace/nox/control_reports/NOX_ONEMIND_FULL_RECONCILE_V31.json (existing native G0–G4, COLD/HOT/WARM/AUTO15 effects)
- /workspace/nox/control_reports/NOX_V138_COLD_WEIGHTS.json and NOX_V138_UNIQUE_PC_DISK_BACKUP.json (actual file and backup receipts)

The v4 launcher does NOT retry a previous unconfirmed v4 or v3.1 effect. It observes v3.1 and only calls its approved one-time launch when no earlier v3.1 intent or unknown report exists. Unique-state backup executes only after final native v3.1 report, STOP clear, owner PC config and no prior v4 backup attempt. No action may override an intentional STOP, owner/lease/fence, missing model SHA, data loss protection or resource limits.

The private poller v4 is a candidate requiring an authenticated, source-pinned, root-owned approval manifest and a safe cutover of the incumbent supervisor program. The new one-print audits this and does not silently switch poller binaries. Do not equate 15 PIDs, 2 backups, or 555 registry entries with 15 independent accepted TaskIDs. If no server-native receipt is accessible, the actual state is UNKNOWN, even when the source CI is green.
