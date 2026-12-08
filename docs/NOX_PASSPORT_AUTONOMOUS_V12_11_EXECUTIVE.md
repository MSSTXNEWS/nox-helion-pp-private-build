# NOX HELION — Master Passport v12.11, autonomous K1 guardian v5

Date 2026-12-08. Truth status: SOURCE_RELEASED; K1_NATIVE_NOT_ATTESTED until exact native report.

Canonical master Google Doc (same original, appended, not replaced):
https://docs.google.com/document/d/1mPvQXfNp7Wvq8orXH8HD4hcpWLZZ62LKiUfdIdX6ByI/edit
MegaCanon: https://docs.google.com/document/d/1X5JnXssGZxFscYlewDsbVYYZoCZwnjUYvEBzWhy5_W0/edit

Source and identity:
- deploy/nox_passport_autonomous_v12_11.json (91 model IDs, 36 EXEC, 50 AV, 71 AU, 18 SVC, 15 AUTO, 30 roles, 555 candidates)
- deploy/nox_passport_guardian_v5.py (one bounded G2 observer, Supervisor managed, AUX-014)
- deploy/model_map.json and deploy/nox_v138_weight_tiers.json (HOT39/WARM17/COLD35)
- existing deploy/nox_v136_auto15_native_24x7.py and deploy/nox_auto15_native_megafleet_v12_8.py
- control/slot97681.cmd in existing ops-activate K1 poller; old slot97680 becomes no-op
- private GitLab K1 full-boot and exact OwnerPort source pinned at 6e7522ea306aa64b1eacf71adec3e8ae4d179c2c.

Single K1 entry:
    bash /workspace/nox/control_repo/control/slot97681.cmd

Expected native result:
    /workspace/nox/control_reports/NOX_PASSPORT_V5_NATIVE.json

Install one NON-TaskAdmin watch program:
    /etc/supervisor/conf.d/nox_passport_guardian_v5.conf

Native verification:
    supervisorctl status nox_passport_guardian_v5
    python3 -I -B /workspace/nox/control_repo/deploy/nox_passport_guardian_v5.py --status

Critical sequence: exact K1 source and resource/STOP/Owner checks; restore incumbent G0/G1/G2 only as allowed; start 15 distinct AUTO OS worker PIDs via existing v13.6 installer BEFORE COLD35 purge and HOT/WARM56 downloads; independent OwnerPort exact outcome readback; protected G3/G4 Cascade (only approved); remove unused COLD by v13.8 SHA/open-FD checks NO COPIES; download at most one HOT/WARM per 30-minute cycle with 12GiB disk reserve; native unique PC+K1 backup when configured. The watcher never creates a new task/queue/owner or writes COMBANK/S03 directly.

Three separate acceptance levels:
A FLEET15_PHYSICAL = 15 distinct PID + Supervisor matching config + fresh independent heartbeat (not 15 tasks).
B FIRST_TASK_ACCEPTED = original READY TaskID+ToolGrant+effect+independent JUDGE+authoritative COMBANK_ACCEPTED+S03 readback.
C FLEET_PRODUCTIVE = 1 to 3 to 6 to 10 to 15 accepted original TaskIDs with chat and GPU guard. D FULL additionally requires sandbox restore-tested dual encrypted unique-state backups and 24h soak.

HOLD/STOP semantics: never clear owner STOP, fake lease/fence, reset K1 poller cursor, kill healthy services, delete unproven weights, replay unknown action or publish credentials. Poller v2 source remains a blocker for root-approved v4 cutover; guardian is an observer/reconciler, NOT a second poller.

Automatic source updates from GitHub occur only through incumbent poller. New code/passport versions require exact SHA-pinned release and supervised cutover; running guardian does not overwrite itself. Report failures as HOLD rather than claiming 100% zero errors. All 555 mechanisms remain research candidates until runtime E2E proof.
