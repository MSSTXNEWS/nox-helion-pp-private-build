# NOX publishing lanes

Ten parallel authoring lanes share one Git transport and the existing poll cycle. Code committed to a lane on ops-activate is staged under the corresponding server checkout directory /workspace/nox/control_repo/publish/. A lane does not install code, run files or restart services. Production activation is a separate reviewed release. Do not commit credentials or private content to this public repository.

- 01-backend: receipt slot92
- 02-models: receipt slot93
- 03-memory: receipt slot94
- 04-cascade: receipt slot95
- 05-web: receipt slot96
- 06-design: receipt slot97
- 07-data: receipt slot98
- 08-tests: receipt slot99
- 09-ops: receipt slot100
- 10-docs: receipt slot101

Slots 92–101 perform initial staging checks only. The final slot succeeds only after matching receipts from all nine preceding checks.
