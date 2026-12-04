# NOX EXEC 3 · Backend staging candidate

- SRV-BACKEND-013: scope enforcement, token keyring rotation and per-principal request limits; **tested locally**, still requires service/client integration and K1 acceptance.
- SRV-BACKEND-003: authenticated versioned owner world board; **tested locally**, still needs frontend, private database provisioning and K1 smoke.
- Remaining original backend IDs: SRV-BACKEND-001/002/004/005/006/007/008/009/011.
- Remaining original feature IDs: SRV-FEAT-012/014/015/040/042/043.
- Companion cross-sheet OpenAPI and UI acceptance remain pending.

The .patch file applies to deploy/razum/razum_service.py, then copy both nox_*.py modules into the same directory in a staging checkout. Run `git apply --check` first. Do not copy fixture credentials into an environment. Set NOX_BACKEND_013=1 only on a canary with private owner clients, TLS/loopback upstream, and a valid NOX_OWNER_KEYRING from secret storage. Each keyring record has sha256, principal and scope (read/write/admin); generate 32+ random bytes per opaque credential. Multiple hashes for one principal support rollout/rotation; revoke by removing the old hash and restarting the canary. Quotas are per process; no proxy headers are trusted. Roll back by reverting the canary release while keeping the board data and never exposing the unprotected upstream directly.

Provide NOX_WORLD_BOARD_DB inside an owner-only directory (0700). GET returns revision/items; POST accepts current revision/items, atomically returns the next revision or 409. It returns 503 HOLD while auth or storage is not configured. This is a staged candidate, not an activation script.

Run in this directory: `python3 -B -m unittest -v test_backend_exec3`.
