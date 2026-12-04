# COMBANK wiring, staging only

Pin: `cec906f3ceac5225f7d7c2390b5b979a4eca2ecd`. The unified patch replaces both real COMBANK writers with a
shared lock and atomic whole-document update. Reflection keeps its existing 50-row
projection and timestamp. The capability loader projects from its evidence
inside the same lock. Staged verified ingest uses the very same lock but remains
disconnected from any production reviewer, with no default activation.

Apply the whole patch in a clean pinned checkout, then run
`python3 -B test_combank_wire.py /path/to/checkout`. Do not deploy only part of
the patch. It neither changes the reflection action catalog nor starts it.
Deploy source paths: keep `deploy/razum/nox_combank_state.py` alongside reflection
and accessible as a sibling of the deployed capability tree. Local experiments
use a stub evidence loader and synthetic records, not real K1 episodes. The
existing running writers, rollout and linked real model/tool/time benefit have
not been validated. If any out-of-repository writer still exists, port it first.

The pinned source scan covered 364 executable deploy/control files. The only
COMBANK mutation sites found were these two functions. `smart_chat` reads only.
