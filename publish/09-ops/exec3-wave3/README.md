# NOX Exec3 server-side Wave 3

Five isolated candidates: engine memory budget, COMBANK lessons, verifier
isolation boundary, stream acceptance, and trustworthy receipt timestamps.
None of these files replaces a running daemon automatically. The staging
check uses synthetic inputs and does not request live inference.

`progress-107.json` keeps exactly the 107 original IDs and their Wave 1 source
statuses. New candidate evidence is separately attributed; no task is marked
as accepted in production merely because a local or staging test passed.

The receipt pair is a rollout candidate: the router does not treat old,
unmarked slot records as fresh and does not publish private output. Stage this
before considering any coupled poller/router upgrade.
