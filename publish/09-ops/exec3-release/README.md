# NOX Exec3 release checks

This package is read-only. Adding it to GitHub does not start a service, put it
on the production poller's incoming queue, switch browser traffic, or authorize
a release. Run its tests locally with:

```sh
python3 -B -m unittest discover -v
```

## Acceptance order

1. Reproduce the pinned K1 stage build and verify the checked files on K1.
   The acceptance marker alone is not evidence that the files remain intact.
2. Confirm a real owner session at the intended HTTPS entry. The current legacy
   adapter's hardcoded `source=owner` is a label, not authentication.
3. Run browser acceptance with the real user flow. Require two fresh assistant
   replies and a server-generated release identifier matching the intended build.
   An HTTP 200 on the landing page is not a successful chat test.
4. Verify timestamps, the release identity and the independent rollback evidence
   before evaluating the cutover gate. A historical receipt is not a health probe.
5. Review the intended switch separately. Keep the existing public endpoint
   unchanged until the real browser flow passes. Do not copy the loopback token
   into frontend assets, a public URL, GitHub, or example browser storage.

K1 tested an isolated integrated stage (`slot396`) and a separate protected
loopback path to the live model (`slot421`). Neither test covered the public
browser sending a message through a signed-in owner session on the new build.
Synthetic and unit tests in this directory prove the validators' behavior,
not deployment status and not acceptance of all 107 Sheet 3 tasks.
