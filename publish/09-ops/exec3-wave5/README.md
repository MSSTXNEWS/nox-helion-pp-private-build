# Exec3 Wave 5: exact runtime and model-protocol fixture

This package loads the pinned assembled server without executing the Razum
bootstrap. It sends a generated challenge to a synthetic loopback SSE model and
checks the candidate revision, runtime digest, authenticated response and
stream result. A fixture result is never a live-model PASS. The separately
provided real-receipt validator needs independently authorized third-party
evidence and a protected key; no key or model credentials are shipped here.

See the isolation checklist before testing a confirmed resident production
model from a separate environment. This package does not switch production or
use a browser.
