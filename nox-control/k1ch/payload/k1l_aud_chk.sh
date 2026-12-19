#!/bin/bash
A=/workspace/nox/state/audit_live
ls $A; echo "files:"; cat $A/files.txt | sed 's#/workspace/nox/models/##'; echo "cache:"; cut -c1-200 $A/sha_cache.tsv | sed 's#/workspace/nox/models/##'; ls $A/sha_done 2>&1
pgrep -af "sha256sum|audit_live" | cut -c1-120 | head -6
wc -l $A/L.tsv 2>/dev/null
