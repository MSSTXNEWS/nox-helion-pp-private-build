# Authenticated web bridge candidate

This candidate does not change the live browser or backend. It forwards only the **caller's** bearer to the exact loopback Razum endpoint. There is no shared/default credential and no redirect forwarding. Slot 397 checks two ephemeral loopback listeners (the bridge and an upstream fixture with the actual staged OwnerGuard). It does not activate the port, restart NOX, or exercise a live user session. Production still requires authenticated session establishment, token rotation, and an end-to-end canary from the actual NOX browser before any traffic switch.
