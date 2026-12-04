# Reused server runtime, isolated verification

The fixture runs the actual assembled Exec3 `razum_service.py` as a child
process with a private temporary NOX_ROOT, local port, temporary SQLite, and
ephemeral owner credentials. It validates authorization, LIFE and world-board
persistence and conflict handling over real HTTP. It does not call a model. The
listed existing Python dependencies are pinned from the repository and reused
without injecting them into production or bundling a second copy into Git.

The reference baseline is db14250f645caf0e5855d66eb4fd538042b1185a.
