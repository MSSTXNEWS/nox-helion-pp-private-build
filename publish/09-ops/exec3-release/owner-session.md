# Owner browser session and cutover

**Current verdict: NOT_RUN / no proven owner-browser contract.** Reviewed the `ops-activate` ingress and candidates:

- `deploy/serve_web_8080.sh`: the normal chat adapter builds a payload with `source="owner"` but does not authenticate that owner. Its stream request sends only Content-Type to Razum. The owner label, conversation ID and request ID are not proof of identity.
- `deploy/serve_web_public.sh`: generic forwarding of request headers does not establish a browser session.
- `publish/01-backend/web-auth-canary/web_bridge_guarded.py`: forwards only the caller's bearer. The fixture in slot397 does not prove browser authorization.
- `slot421`: live server-to-server smoke test for a new loopback-only bearer. The browser does not have that bearer and must never be given the shared service key.

Keep the browser entry unchanged until the owner is authenticated at an approved HTTPS ingress. Validate that session server-side, deny anonymous access without calling Razum, and maintain isolation between public traffic and the upstream service. On browser POSTs enforce same-origin/CSRF checks when using cookies. Keep service credentials server-side, out of browser storage, logs and GitHub. Set `X-NOX-Release` from the process serving the candidate, not from caller headers or from a static page divorced from the chat backend. Ensure the old entry stays recoverable.

If the actual identity provider already offers an approved, read-only owner identity URL, run `python3 owner_session_preflight.py --owner-session-url <approved-https-url> --expected-release <commit-sha>`. This does one anonymous GET without a credential, disallows redirects and checks a denial from the pinned release. It is intentionally **not** a release gate: even the expected denial exits 65 (authenticated browser not run). Missing contract also exits 65; an unexpected response exits nonzero. No route is fabricated or probed by default. Only a separate, authenticated real-browser test at the normal chat address with the pinned release identity and real replies can authorize cutover.
