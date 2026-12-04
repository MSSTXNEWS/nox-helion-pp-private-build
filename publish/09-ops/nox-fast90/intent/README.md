# NOX verified-only intent projection (staging)

`project_plan` accepts an already-issued `nox.task_packet.v1` from the existing
NOX taskpacket contract, plus two independent pins from the authorized caller:
the approved active packet SHA-256 and exact full base revision. It uses the
actual `validate_packet` / `packet_hash` functions. An approved verifier-profile
registry entry must pin its revision and repository, literal allowed roots and
tool roles, and the trusted text for each acceptance criterion ID. Abbreviated
SHAs, profile names without approved pinned records, out-of-scope paths and
unapproved criteria stop. The stable plan ID is bound to the taskpacket digest,
profile and selected criteria. This library never grants permissions, writes
to a queue, changes source or starts an executor.

Separately call `project_advice` with existing `combank.retrieve(...)` results,
trusted context tags and a callback verifying the complete record against its
independent receipt and evidence. Only reviewed passing references in scope
are returned; no historical cause, patch contents, instructions, or action
text enters the plan. Do not fetch/apply patches or treat advisory IDs as active
instructions. A read-only operator preview may display these separately.

Set `NOX_TASKPACKET_DIR` to the checkout directory containing the existing
`taskpacket.py` and `v4common.py`; set `NOX_COMBANK_PATH` to the existing Wave 3
`combank.py`. Run `python3 -B -m unittest -v test_planning_projection`. Fixtures
use the real taskpacket build/hash and COMBANK ingest/retrieve contracts.
No server, shell runner, GitHub action, dispatch, or rollout integration.
