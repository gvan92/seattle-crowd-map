#!/usr/bin/env bash
# Save the counts (numbers only) to the "cameras" branch. Run inside a checkout of that branch.
set -euo pipefail
cd "$1"; git add counts.csv; git commit -qm "Add camera counts"
git push -q origin HEAD:refs/heads/cameras || { sleep 5; git push -q origin HEAD:refs/heads/cameras; }
