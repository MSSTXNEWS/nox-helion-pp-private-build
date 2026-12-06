#!/bin/bash
set -eu
umask 077

# One-time read-only NOX inventory requested by the owner.
# This file is executed by the existing ops-activate control poller.
case "$(hostname | tr '[:upper:]' '[:lower:]')" in
  c.62038702) ;;
  *) echo "NOX_SLOT503_HOLD wrong_host"; exit 64 ;;
esac
test "$(date -u +%s)" -lt 1796774400 || { echo "NOX_SLOT503_HOLD expired"; exit 75; }

R=/workspace/nox
test -d "$R" && test ! -L "$R" || { echo "NOX_SLOT503_HOLD no_workspace"; exit 78; }
test -d "$R/control_reports" && test ! -L "$R/control_reports" || { echo "NOX_SLOT503_HOLD no_report_dir"; exit 78; }

python3 -I -B - <<'PY'
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

R = Path("/workspace/nox")
print("NOX_SERVER_INVENTORY_SLOT503")
print("generated_utc=" + datetime.now(timezone.utc).isoformat())
print("hostname=" + os.uname().nodename)
print("scope=read_only_inventory")
print("downloads=none; training=none; source_changes=none; secrets=not_read")

def run(label, *args, timeout=8):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        body = (p.stdout + p.stderr).strip()
        print("\n[" + label + "] rc=" + str(p.returncode))
        print(body[:3500] if body else "(empty)")
    except FileNotFoundError:
        print("\n[" + label + "] unavailable")
    except subprocess.TimeoutExpired:
        print("\n[" + label + "] timeout")
    except OSError as e:
        print("\n[" + label + "] unavailable: " + type(e).__name__)

run("control_repo_branch", "git", "-C", str(R / "control_repo"), "branch", "--show-current")
run("control_repo_commit", "git", "-C", str(R / "control_repo"), "rev-parse", "--short=12", "HEAD")
run("control_repo_tracked_changes", "git", "-C", str(R / "control_repo"), "status", "--short", "--untracked-files=no")
run("supervisor", "supervisorctl", "status")
run("disk", "df", "-h", "/workspace")
run("memory", "free", "-h")
run("nvidia", "nvidia-smi", "--query-gpu=name,memory.total,memory.used,driver_version", "--format=csv,noheader")
run("listeners", "bash", "-lc", "ss -ltn 2>/dev/null | awk 'NR==1 || /:(8080|8104|8790|8793)([[:space:]]|$)/'")

print("\n[workspace_directories]")
try:
    for p in sorted(R.iterdir(), key=lambda p: p.name.lower()):
        if p.is_dir() and not p.is_symlink() and not p.name.startswith("."):
            print(p.name + "/")
except OSError as e:
    print("unavailable: " + type(e).__name__)

roots = [R / name for name in ("candidates", "models", "DONORS", "downloads", "weights", "outputs")]
pattern = re.compile(r"(NOX.*(brain|candidate|master|manifest|checkpoint)|\.(gguf|safetensors|zip)|\.part\d+$)", re.I)
skip = {".git", ".cache", "__pycache__", "venv", "node_modules", "control_repo", "logs", "state"}
hits = []
for base in roots:
    if not base.is_dir() or base.is_symlink():
        continue
    for current, dirs, files in os.walk(base, followlinks=False):
        here = Path(current)
        try:
            depth = len(here.relative_to(base).parts)
        except ValueError:
            dirs[:] = []
            continue
        dirs[:] = sorted(
            d for d in dirs
            if d not in skip and not d.startswith(".") and not (here / d).is_symlink()
        ) if depth < 5 else []
        for name in files:
            if not pattern.search(name):
                continue
            p = here / name
            try:
                st = p.stat(follow_symlinks=False)
                if p.is_symlink() or not p.is_file():
                    continue
                hits.append((str(p), st.st_size, int(st.st_mtime)))
            except OSError:
                continue
hits.sort(key=lambda x: x[0].lower())
print("\n[candidate_and_model_files] max_depth=5 names_and_sizes_only count=" + str(len(hits)))
for path, size, mtime in hits[:120]:
    print(f"{size}\t{mtime}\t{path}")
if len(hits) > 120:
    print("truncated=1 omitted=" + str(len(hits) - 120))

reports = R / "control_reports"
recent = []
try:
    for p in reports.glob("slot*.txt"):
        if p.is_file() and not p.is_symlink():
            st = p.stat()
            recent.append((st.st_mtime, p.name, st.st_size))
except OSError:
    pass
print("\n[recent_slot_reports] names_sizes_times_only")
for mtime, name, size in sorted(recent, reverse=True)[:12]:
    print(f"{mtime:.0f}\t{size}\t{name}")
PY
