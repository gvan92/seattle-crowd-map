#!/usr/bin/env bash
# Take readings, then save them: "live" holds only the last hour, "history" keeps everything.
set -euo pipefail
out=$(mktemp -d); mkdir -p "$out/live"
git fetch -q origin live 2>/dev/null && git show FETCH_HEAD:latest.json > "$out/live/latest.json" || rm -f "$out/live/latest.json"
python3 collect.py "$out" "${READINGS:-3}" "${GAP:-75}"
python3 events.py "$out" || true      # the map still works without events

[ -d "$out/history" ] || { echo "nothing new in the feed"; exit 0; }

git worktree prune
new=new-$(date +%s)-$$   # a fresh name each time, so this can run again in the same checkout
live=$(mktemp -d); git worktree add -q --detach "$live"
( cd "$live"; git checkout -q --orphan "live-$new"; git rm -rfq .; cp "$out"/live/*.json .
  git add -A; git commit -qm "Latest readings"; git push -qf origin HEAD:live )

hist=$(mktemp -d); git worktree add -q --detach "$hist"
( cd "$hist"
  if git fetch -q origin history 2>/dev/null; then git checkout -q --detach FETCH_HEAD
  else git checkout -q --orphan "history-$new"; git rm -rfq .; fi
  cp -r "$out/history/." .; git add -A; git commit -qm "Add readings"; git push -q origin HEAD:refs/heads/history )
git worktree remove --force "$live"; git worktree remove --force "$hist"
