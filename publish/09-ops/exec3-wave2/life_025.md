# SRV-LIFE-025 (staging helper only)

Consumes only a verified local classifier's categorical signal (ordinary / isolation /
crisis / unknown), session minutes, an owner-selected threshold and locale. Returns a
neutral RU/ES reaction or explicit HOLD. A manually configured cap triggers a suggestion
rather than trapping the user. Crisis advice is a generic fallback; only independently
verified locale-specific service contacts may be added by the caller. Telemetry contains
no dialog text. If desired, identity disclosure is retained even on HOLD.

Run `python3 -B -m unittest -v test_life_025`. The 100 deterministic policy vectors
are not 100 live dialogue tests or the LIFE-026 red-team. Current production adapter,
classifier/source pin, consent/disable/delete controls, authenticated API integration,
verified localized help, red-team and K1 acceptance are NOT_RUN. Do not mark the
parent card PASS or activate this helper merely because unit tests pass.
