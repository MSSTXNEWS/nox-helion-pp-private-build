# Canonical logical selfwork team

Existing selfwork keeps its shared admission and safe defaults. A staged
team uses three roles by default (plan, implementation, review); 4–6 add
test design, risk review and handoff. Roles reuse one measured resident model
sequentially and have separate child IDs, model identity, duration and artifact
hashes. These are not six live processes, and review is not an independent
PASS. Only independently verified candidates can reach the earlier staging
acceptance gate. The production flag remains disabled by default.

The patch is applied on top of the exact Fast90 patch over existing selfwork.
The integration tests exercise the real worker and existing artifact layout;
the inference and leases in the local fixture are synthetic. The stage script
does not start a service, load a model or re-enqueue the backlog. Slot428 is
the separate private 107-card import.
